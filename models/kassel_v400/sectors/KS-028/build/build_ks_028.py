#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-028 -- Suedstadt Nord / Weinbergstrasse (Tier 2, Suedstadt) Cycle 1 Builder.

Splits bbox [5100, 5760, -6480, -6000] (anchor 5430, -6240) into 4 strictly disjoint
sub-block GLBs (<= 2.20 MiB each):
  - ks028_nw_weinberg      (x < 5430, z < -6240): VCP Bundeszentrale, Sophienstrasse 1
                              high-rise construction site, west hillside apartment towers,
                              Tischbeinstrasse / Emilienstrasse / Schlangenweg curbs, trees, hedges.
  - ks028_ne_schlangenweg  (x >= 5430, z < -6240): Galerie Karin Melchior, NE perimeter block
                              (two wings), Parkhaus Philosophenweg 40, Philosophenweg bus stops
                              (NVV pylons + glass shelters), Terrasse 13 Stolpersteine, street row.
  - ks028_sw_hecker        (x < 5430, z >= -6240): Heckerstrasse / Heinrich-Heine-Strasse /
                              Esmarchstrasse hillside houses, carport, curbs, trees, post box.
  - ks028_se_zentrum       (x >= 5430, z >= -6240): St. Michaelis church + corner tower,
                              LDS Kirche (two gabled halls + slender spire tower), Netto
                              Marken-Discount, Dialog-Institut, Pruefungsamt, Ruemenapp,
                              east office block (way/186496856), Tischbeinstrasse sidewalks.

Uses lean custom 3D proud-framed windows (THA7WindowAtlasDE), shopfronts, balconies,
grounded curbs/sidewalks (off GM_ASPHALT), RM_* zebra crossings, native tree_*_lod1.glb
tree entries (0 baked trees), alpha-MASK organic hedges, StVO signs, NVV furniture.
Strictly ASCII / English (zero Cyrillic). Run via sector_pipeline.py --run.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import zlib

# Pre-import Blender native numpy & PIL BEFORE ksh modifies sys.path
try:
    import numpy as np
    from PIL import Image, ImageDraw
except Exception as _e:
    print("Preload warn:", _e)

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene, furniture_de
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from baunatal_core_fsb_utils import FSBSurfaceSampler, GM_ASPHALT


def _install_lean_wheels():
    """Cycle 5: 10-segment wheel lofts (vs 16) cut ~40% of parked-car geometry (~0.15 MiB/block
    with 6-10 cars) while staying visually round at street distance."""
    try:
        import mapkit.props as _mp
        if getattr(_mp, "_ks028_lean_wheels", False):
            return
        _orig_add_wheel = _mp._add_wheel

        def _lean_add_wheel(scene, wx, wz, base_y, yaw_deg, lx, ly, lz_center, radius, width,
                            tire_mat="CarTireDE", rim_mat="CarRimDE", segs=16):
            return _orig_add_wheel(scene, wx, wz, base_y, yaw_deg, lx, ly, lz_center, radius, width,
                                   tire_mat=tire_mat, rim_mat=rim_mat, segs=min(10, int(segs)))

        _mp._add_wheel = _lean_add_wheel
        _mp._ks028_lean_wheels = True
    except Exception as exc:
        print("  [warn] lean wheels patch:", exc, flush=True)


_install_lean_wheels()

SECTOR_ID = "KS-028"
SDIR = ksh.sector_dir(SECTOR_ID)
OUT_DIR = os.path.join(ksh.ASSETS_DIR, "landmarks")
TILES = [[410, 387], [411, 387]]

# Cycle 6: local optimized procedural texture cache (KS-098/100 precedent). Re-encodes the heavy
# translucent PNGs (StVO atlas 512x256, leaf mask 256, shrub card 256) and furniture signs at
# compact resolutions with crisp binary alpha, symlinks all other cached textures, and leaves
# 512 px plaster walls + 512 px shop-sign atlas untouched. Saves ~85 KiB/GLB.
_TEX_OPT_READY = False
_TEX_OPT_DIR = os.path.join(SDIR, "build", "tex_cache_opt")


def _prepare_opt_tex_cache():
    global _TEX_OPT_READY
    try:
        import mapkit.core as _mkc
        import mapkit.furniture_de as _mkf
    except Exception as _e:
        print("  [warn] opt tex cache import:", _e, flush=True)
        return ""
    base_cache = os.path.join(os.path.dirname(_mkc.__file__), "_tex_cache")
    if not _TEX_OPT_READY:
        os.makedirs(_TEX_OPT_DIR, exist_ok=True)
        opt_png = {
            "mk_stvo_signs_atlas.png": (512, 256),
            "mk_botanical_privet_leaf_mask.png": (256, 256),
            "furnde_v2_planter_shrub_card.png": (256, 256),
            "furnde_h_pylon_sign.png": (160, 160),
            "furnde_nvv_timetable_sign.png": (144, 216),
            "furnde_nvv_sub_sign.png": (192, 54),
            "furnde_nvv_vitrine_sign.png": (144, 192),
            "furnde_v2_post_leerung_plate.png": (192, 77),
            "furnde_v2_post_horn_sign.png": (144, 144),
            "furnde_parkschein_screen_sign.png": (144, 180),
            "furnde_v2_glass_bank_labels.png": (192, 64),
        }
        opt_jpg = {
            "furnde_timber.jpg": (160, 160),
            "furnde_v2_planter_soil.jpg": (144, 144),
            "mk_bordstein_granit_de_diff.jpg": (144, 144),
            "mk_bordstein_granit_de_nor.jpg": (144, 144),
            "mk_bordstein_granit_de_rough.jpg": (144, 144),
        }
        for fname, dims in opt_png.items():
            src_p = os.path.join(base_cache, fname)
            dst_p = os.path.join(_TEX_OPT_DIR, fname)
            if not os.path.exists(src_p) or os.path.exists(dst_p):
                continue
            try:
                im = Image.open(src_p)
                if im.mode == "P":
                    im = im.convert("RGBA")
                if im.size != tuple(dims):
                    im = im.resize(tuple(dims), Image.Resampling.NEAREST)
                im.save(dst_p, format="PNG", optimize=True)
            except Exception as _e:
                print("  [warn] tex opt png", fname, _e, flush=True)
        for fname, dims in opt_jpg.items():
            src_p = os.path.join(base_cache, fname)
            dst_p = os.path.join(_TEX_OPT_DIR, fname)
            if not os.path.exists(src_p) or os.path.exists(dst_p):
                continue
            try:
                im = Image.open(src_p).convert("RGB")
                if im.size != tuple(dims):
                    im = im.resize(tuple(dims), Image.Resampling.LANCZOS)
                im.save(dst_p, format="JPEG", quality=82, optimize=True, progressive=False, subsampling=2)
            except Exception as _e:
                print("  [warn] tex opt jpg", fname, _e, flush=True)
        try:
            for fn in os.listdir(base_cache):
                src_p = os.path.join(base_cache, fn)
                dst_p = os.path.join(_TEX_OPT_DIR, fn)
                if not os.path.exists(dst_p):
                    os.symlink(src_p, dst_p)
        except Exception as _e:
            print("  [warn] tex opt symlink:", _e, flush=True)
        _TEX_OPT_READY = True
    try:
        if getattr(_mkc, "TEX_CACHE_DIR", None) != _TEX_OPT_DIR:
            _mkc.TEX_CACHE_DIR = _TEX_OPT_DIR
        if getattr(_mkf, "TEX_CACHE_DIR", None) != _TEX_OPT_DIR:
            _mkf.TEX_CACHE_DIR = _TEX_OPT_DIR
        if hasattr(_mkf, "_TEX_MAT_DEFS") and isinstance(_mkf._TEX_MAT_DEFS, dict):
            _mkf._TEX_MAT_DEFS.clear()
    except Exception as _e:
        print("  [warn] tex opt patch:", _e, flush=True)
    return _TEX_OPT_DIR


_prepare_opt_tex_cache()
BBOX = (5100.0, 5760.0, -6480.0, -6000.0)
MX, MZ = 5430.0, -6240.0

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_cream_de", "plaster_grey_de",
    "plaster_ochre_de", "brick_sand_de", "plaster_warm_de", "plaster_rose_de",
    "brick_red_de", "plaster_sage_de", "stone_wall_de", "plaster_cream_de",
]
SHOP_SIGNS = [
    ("B\u00c4CKEREI", (46, 30, 22), (246, 236, 214)),
    ("APOTHEKE", (176, 24, 28), (250, 248, 244)),
    ("FRISEUR", (28, 62, 112), (250, 248, 244)),
    ("BLUMEN", (30, 92, 54), (248, 246, 236)),
    ("KONDITOREI", (116, 62, 34), (250, 242, 224)),
    ("TISCHBEIN OPTIK", (24, 32, 44), (244, 244, 246)),
    ("BUCHHANDLUNG", (60, 34, 82), (246, 240, 230)),
    ("CAF\u00c9", (74, 44, 28), (250, 242, 224)),
    ("GETR\u00c4NKE", (116, 34, 28), (250, 242, 224)),
    ("AUGENOPTIK", (24, 32, 44), (244, 244, 246)),
]

EXTRA_SOLIDS = {
    "ConcreteLightDE": ((0.60, 0.60, 0.58), 0.86, 0.0, 0.22),
    "SandstoneTrimDE": ((0.52, 0.43, 0.31), 0.84, 0.0, 0.20),
    "RM_ZebraWhiteDE": ((0.86, 0.86, 0.83), 0.82, 0.0, 0.18),
    "RM_WhiteStripeDE": ((0.84, 0.84, 0.80), 0.82, 0.0, 0.18),
    "AwningGreenDE": ((0.08, 0.26, 0.16), 0.78, 0.0, 0.22),
    "AwningBlueDE": ((0.07, 0.15, 0.33), 0.78, 0.0, 0.22),
    "AwningRedDE": ((0.48, 0.07, 0.06), 0.78, 0.0, 0.22),
    "RecycleWhiteDE": ((0.72, 0.72, 0.70), 0.55, 0.10, 0.32),
    "RecycleGreenDE": ((0.07, 0.28, 0.14), 0.50, 0.10, 0.32),
    "RecycleBrownDE": ((0.26, 0.14, 0.07), 0.50, 0.10, 0.32),
    "RecycleBlueDE": ((0.06, 0.16, 0.36), 0.50, 0.10, 0.32),
    "BrassStolpersteinDE": ((0.62, 0.46, 0.12), 0.34, 0.85, 0.55),
    "ScaffoldSteelDE": ((0.50, 0.52, 0.55), 0.42, 0.78, 0.42),
    "HoardingRedDE": ((0.62, 0.08, 0.06), 0.60, 0.05, 0.30),
    "HoardingWhiteDE": ((0.82, 0.82, 0.80), 0.60, 0.05, 0.30),
    "CraneYellowDE": ((0.78, 0.55, 0.05), 0.52, 0.30, 0.36),
    # Cycle 5: residential wooden window shutter solids
    "ShutterGreenDE": ((0.13, 0.23, 0.15), 0.76, 0.0, 0.20),
    "ShutterDarkDE": ((0.08, 0.10, 0.12), 0.74, 0.0, 0.20),
    "ShutterBrownDE": ((0.26, 0.16, 0.09), 0.78, 0.0, 0.20),
    "ShutterBlueDE": ((0.15, 0.23, 0.33), 0.76, 0.0, 0.20),
    "ShutterCreamDE": ((0.58, 0.56, 0.48), 0.78, 0.0, 0.20),
    # Cycle 11: contrasting shop door leaf solids for deep portal readability
    "ShopDoorTealDE": ((0.10, 0.24, 0.24), 0.55, 0.05, 0.32),
    "ShopDoorWoodDE": ((0.24, 0.15, 0.08), 0.62, 0.0, 0.25),
    "ShopDoorBurgundyDE": ((0.32, 0.07, 0.08), 0.55, 0.05, 0.30),
}

# Cycle 5: shared shop signage PIL atlas (2 cols x 16 rows on 512x512) -> 1 embedded JPEG per GLB.
SIGN_ATLAS_MAT = "ShopSign_AtlasKS028"
SIGN_ATLAS_CELLS = [
    "B\u00c4CKEREI", "APOTHEKE", "TISCHBEIN OPTIK", "AUGENOPTIK",
    "CAF\u00c9", "FRISEUR", "BUCHHANDLUNG", "BLUMEN",
    "GETR\u00c4NKE", "KONDITOREI", "LADEN", "STUDIO",
    "R\u00dcMENAPP", "GALERIE MELCHIOR", "VCP", "PR\u00dcFUNGSAMT",
    "DIALOG-INSTITUT", "ZU VERMIETEN", "NETTO MARKEN-DISCOUNT", "NETTO",
    "KIRCHE JESU CHRISTI", "BAUSTELLE SOPHIE 1", "EINKAUFSWAGEN", "KUNDENPARKPLATZ",
    "PARKHAUS", "P",
]
SIGN_ATLAS_STYLE = {
    "B\u00c4CKEREI": ((46, 30, 22), (246, 236, 214)),
    "APOTHEKE": ((176, 24, 28), (250, 248, 244)),
    "TISCHBEIN OPTIK": ((24, 32, 44), (244, 244, 246)),
    "AUGENOPTIK": ((24, 32, 44), (244, 244, 246)),
    "CAF\u00c9": ((74, 44, 28), (250, 242, 224)),
    "FRISEUR": ((28, 62, 112), (250, 248, 244)),
    "BUCHHANDLUNG": ((60, 34, 82), (246, 240, 230)),
    "BLUMEN": ((30, 92, 54), (248, 246, 236)),
    "GETR\u00c4NKE": ((116, 34, 28), (250, 242, 224)),
    "KONDITOREI": ((116, 62, 34), (250, 242, 224)),
    "LADEN": ((30, 40, 52), (246, 244, 238)),
    "STUDIO": ((34, 34, 40), (246, 244, 238)),
    "R\u00dcMENAPP": ((26, 56, 96), (246, 244, 238)),
    "GALERIE MELCHIOR": ((24, 26, 30), (244, 240, 230)),
    "VCP": ((28, 56, 42), (246, 244, 236)),
    "PR\u00dcFUNGSAMT": ((26, 32, 44), (246, 244, 238)),
    "DIALOG-INSTITUT": ((22, 44, 74), (246, 244, 238)),
    "ZU VERMIETEN": ((210, 196, 60), (24, 24, 24)),
    "NETTO MARKEN-DISCOUNT": ((198, 28, 34), (252, 226, 60)),
    "NETTO": ((198, 28, 34), (252, 226, 60)),
    "KIRCHE JESU CHRISTI": ((64, 66, 72), (246, 244, 236)),
    "BAUSTELLE SOPHIE 1": ((196, 132, 20), (24, 24, 24)),
    "EINKAUFSWAGEN": ((196, 152, 18), (24, 24, 24)),
    "KUNDENPARKPLATZ": ((24, 72, 152), (250, 250, 248)),
    "PARKHAUS": ((20, 66, 152), (248, 248, 248)),
    "P": ((20, 66, 152), (248, 248, 248)),
}


def _canonical_sign(text):
    """Normalize a shop sign text key to one of SIGN_ATLAS_STYLE keys."""
    t = str(text or "LADEN").strip()
    alias = {
        "PRUEFUNGSAMT": "PR\u00dcFUNGSAMT",
        "RUEMENAPP": "R\u00dcMENAPP",
        "BAUSTELLE SOPHIENSTRASSE 1": "BAUSTELLE SOPHIE 1",
        "BAUSTELLE SOPHIE 1": "BAUSTELLE SOPHIE 1",
        "NETTO Marken-Discount": "NETTO MARKEN-DISCOUNT",
        "NETTO MARKEN-DISCOUNT": "NETTO MARKEN-DISCOUNT",
        "NETTO": "NETTO",
        "BACKEREI": "B\u00c4CKEREI",
        "BLUMENHAUS": "BLUMEN",
        "OPTIK": "TISCHBEIN OPTIK",
        "CAFE SUEDSTADT": "CAF\u00c9",
        "KIRCHE JESU CHRISTI": "KIRCHE JESU CHRISTI",
    }
    if t in SIGN_ATLAS_STYLE:
        return t
    if t in alias and alias[t] in SIGN_ATLAS_STYLE:
        return alias[t]
    tl = t.lower()
    for cand in SIGN_ATLAS_CELLS:
        if cand.lower() == tl:
            return cand
    for cand in SIGN_ATLAS_CELLS:
        if len(t) >= 3 and (cand.lower().startswith(tl[:3]) or tl.startswith(cand.lower()[:3])):
            return cand
    return "LADEN"


def _sign_uv(text):
    """Return UV rect (u0,v0,u1,v1) on the shared 2x16 sign atlas for `text`."""
    t = _canonical_sign(text)
    idx = SIGN_ATLAS_CELLS.index(t)
    col, row = idx % 2, idx // 2
    u0, u1 = col * 0.5, (col + 1) * 0.5
    # PIL rows top-down -> OpenGL/glTF V bottom-up
    v_top = 1.0 - row / 16.0
    v_bot = 1.0 - (row + 1) / 16.0
    return (u0, v_bot, u1, v_top)


def _ensure_sign_atlas(sc):
    """Generate shared 512x512 baseline SOF0 JPEG shopt sign atlas into mat_bank cache."""
    from PIL import ImageFont
    mb = sc.mat_bank
    cache = getattr(mb, "cache_dir", None) or "/tmp"
    os.makedirs(cache, exist_ok=True)
    path = os.path.join(cache, "ks028_sign_atlas_512_v2.jpg")
    if not os.path.exists(path):
        font_paths = (
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        )
        font_path = next((p for p in font_paths if os.path.exists(p)), None)
        CW, CH = 256, 32
        atlas = Image.new("RGB", (512, 512), (20, 22, 26))
        dr = ImageDraw.Draw(atlas)
        for k, txt in enumerate(SIGN_ATLAS_CELLS):
            bg, fg = SIGN_ATLAS_STYLE.get(txt, ((30, 40, 52), (246, 244, 238)))
            col, row = k % 2, k // 2
            x0, y0 = col * CW, row * CH
            dr.rectangle([x0 + 1, y0 + 1, x0 + CW - 2, y0 + CH - 2], fill=bg)
            dr.rectangle([x0 + 2, y0 + 2, x0 + CW - 3, y0 + CH - 3], outline=fg, width=1)
            fsize = 20
            font = None
            while fsize >= 9:
                font = ImageFont.truetype(font_path, fsize) if font_path else ImageFont.load_default()
                bb = dr.textbbox((0, 0), txt, font=font)
                if (bb[2] - bb[0]) <= CW - 14 and (bb[3] - bb[1]) <= CH - 8:
                    break
                fsize -= 1
            bb = dr.textbbox((0, 0), txt, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            dr.text((x0 + (CW - tw) // 2 - bb[0], y0 + (CH - th) // 2 - bb[1]), txt, font=font, fill=fg)
        atlas.save(path, format="JPEG", quality=78, optimize=True, progressive=False, subsampling=2)
        with open(path, "rb") as f:
            assert b"\xff\xc2" not in f.read()
    mb._proc_files[SIGN_ATLAS_MAT] = path
    # Route make_shop_sign_tex -> canonical text key (resolved via shared atlas at emit time, 0 extra images!)
    def _sign_key_only(text, bg_rgb=(32, 96, 58), fg_rgb=(248, 246, 238)):
        return _canonical_sign(text)
    mb.make_shop_sign_tex = _sign_key_only
    return path


# Cycle 5: shared tinted PBR base diff maps + baseColorFactor multiply (reclaims ~300-450 KiB per
# block by collapsing 7 plaster / 4 clay / 3 slate / 2 metal embedded diff textures into one each).
def _ensure_shared_base(mb, fname, tint, tag, max_dim=512, quality=84):
    from mapkit.core import PBR_LIB_DIR
    src = os.path.join(PBR_LIB_DIR, fname)
    cache = getattr(mb, "cache_dir", None) or "/tmp"
    os.makedirs(cache, exist_ok=True)
    out_path = os.path.join(cache, f"ks028_shared_{tag}_{int(max_dim)}.jpg")
    if not os.path.exists(out_path):
        im = Image.open(src).convert("RGB")
        if max(im.size) > max_dim:
            im = im.resize((max_dim, max_dim), Image.Resampling.LANCZOS)
        arr = np.asarray(im, dtype=np.float32)
        for c in range(3):
            arr[:, :, c] = np.clip(arr[:, :, c] * tint[c], 0, 255)
        Image.fromarray(arr.astype(np.uint8), mode="RGB").save(
            out_path, format="JPEG", quality=quality, optimize=True, progressive=False, subsampling=2
        )
        with open(out_path, "rb") as f:
            assert b"\xff\xc2" not in f.read()
    return out_path


def _build_shared_diff_mat(mb, name, spec, diff_path, factor_rgb):
    import bpy
    from mapkit.core import PBR_LIB_DIR
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = float(spec.get("metallic", 0.0))
    bsdf.inputs["Roughness"].default_value = float(spec.get("roughness", 0.82))
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    nt.links.new(tc.outputs["UV"], mp.outputs["Vector"] if False else mp.inputs["Vector"])
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = bpy.data.images.load(diff_path, check_existing=True)
    tex_d.image.colorspace_settings.name = "sRGB"
    nt.links.new(mp.outputs["Vector"], tex_d.inputs["Vector"])
    if abs(factor_rgb[0] - 1.0) < 1e-4 and abs(factor_rgb[1] - 1.0) < 1e-4 and abs(factor_rgb[2] - 1.0) < 1e-4:
        nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        rgb_n = nt.nodes.new("ShaderNodeRGB")
        rgb_n.outputs[0].default_value = (float(factor_rgb[0]), float(factor_rgb[1]), float(factor_rgb[2]), 1.0)
        nt.links.new(tex_d.outputs["Color"], mix.inputs[6])
        nt.links.new(rgb_n.outputs[0], mix.inputs[7])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    if spec.get("nor") and os.path.exists(os.path.join(PBR_LIB_DIR, spec["nor"])):
        n_path = mb._cached_polyhaven(spec["nor"], max_dim=int(spec.get("nor_dim", 384)), quality=86)
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(n_path, check_existing=True)
        tex_n.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(spec.get("nor_strength", 0.75))
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    if spec.get("rough") and os.path.exists(os.path.join(PBR_LIB_DIR, spec["rough"])):
        r_path = mb._cached_polyhaven(spec["rough"], max_dim=int(spec.get("rough_dim", 256)), quality=82)
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = bpy.data.images.load(r_path, check_existing=True)
        tex_r.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def _register_variant_mats(sc):
    """Cycle 5: set up consolidated shared-diff PBR materials + global 384px base PBR limits."""
    mb = sc.mat_bank
    # Reduce default Poly Haven base resolution (384px) on every non-shared base material to
    # reclaim normal-map bytes across all blocks without changing PBR lighting.
    # Cycle 5: balanced texture budget - walls & hero shared roof maps at 384 px, secondary
    # paving/concrete/brick/stone maps at 256 px (visually indistinguishable at street distance,
    # reclaims 150-220 KiB per block so tight blocks stay <= 2.12 MiB with new details).
    _SECONDARY = {
        "granite_de", "concrete_block_de", "cobble_cool_de", "cobble_blue_de", "block_warm_de",
        "basalt_cobble", "grass", "gully", "brick_red_de", "brick_sand_de", "concrete_conc",
        "stone_wall_de",
    }
    for nm in list(mb._tex_specs.keys()):
        mb._tex_specs[nm] = dict(mb._tex_specs[nm], max_dim=(256 if nm in _SECONDARY else 384))

    # Cycle 9: trim shared map sizes to free ~0.06 MiB/block headroom (zentrum_west / sw_hecker_w)
    # Cycle 12: trim shared maps further (plaster 384, brick 192 q80, clay/slate 288 q80, plaster nor 256)
    sh_plaster = _ensure_shared_base(mb, "painted_plaster_wall_diff.jpg", (1.32, 1.29, 1.24), "plaster", max_dim=384, quality=82)
    sh_clay = _ensure_shared_base(mb, "clay_roof_tiles_02_diff.jpg", (1.08, 0.88, 0.92), "clay", max_dim=288, quality=80)
    sh_slate = _ensure_shared_base(mb, "roof_slates_02_diff.jpg", (1.02, 1.02, 1.05), "slate", max_dim=288, quality=80)
    sh_metal = _ensure_shared_base(mb, "corrugated_iron_diff.jpg", (0.66, 0.78, 0.72), "metal", max_dim=256)
    # Cycle 6: consolidated brick / concrete / paving families (one shared diff+nor+rough each).
    sh_brick = _ensure_shared_base(mb, "brick_wall_001_diff.jpg", (0.98, 0.93, 0.86), "brick", max_dim=192, quality=80)
    sh_conc = _ensure_shared_base(mb, "concrete_wall_006_diff.jpg", (1.10, 1.04, 1.00), "conc", max_dim=256)
    pave_diff = mb._cached_polyhaven("rectangular_paving_diff.jpg", max_dim=256, quality=84)

    plaster_spec = dict(mb._tex_specs["plaster_cream_de"], tint=None, nor_dim=256, rough_dim=256)
    clay_spec = dict(mb._tex_specs["roof_clay_de"], tint=None, nor_dim=192, rough_dim=256)
    slate_spec = dict(mb._tex_specs["roof_slate_de"], tint=None, nor_dim=192, rough_dim=192)
    metal_spec = dict(mb._tex_specs["roof_metal_de"], tint=None, nor_dim=256, rough_dim=256)
    brick_spec = dict(mb._tex_specs["brick_sand_de"], tint=None, nor_dim=192, rough_dim=256)
    brick_spec["nor"] = "brick_wall_001_nor.jpg"
    brick_spec["rough"] = "brick_wall_001_rough.jpg"
    conc_spec = dict(mb._tex_specs["concrete_conc"], tint=None, nor_dim=256, rough_dim=256)
    conc_spec["nor"] = "concrete_wall_006_nor.jpg"
    conc_spec["rough"] = "concrete_wall_006_rough.jpg"
    pave_spec = dict(mb._tex_specs["concrete_block_de"], tint=None, nor_dim=256, rough_dim=256)
    pave_spec["nor"] = "rectangular_paving_nor.jpg"
    pave_spec["rough"] = "rectangular_paving_rough.jpg"

    shared_specs = {
        # Plaster family (relative to sh_plaster base tint 1.32,1.29,1.24)
        "plaster_cream_de": (plaster_spec, sh_plaster, (0.924, 0.891, 0.798)),
        "plaster_warm_de": (plaster_spec, sh_plaster, (0.848, 0.760, 0.694)),
        "plaster_grey_de": (plaster_spec, sh_plaster, (0.636, 0.667, 0.710)),
        "plaster_ochre_de": (plaster_spec, sh_plaster, (0.955, 0.791, 0.581)),
        "plaster_rose_de": (plaster_spec, sh_plaster, (0.894, 0.713, 0.710)),
        "plaster_sage_de": (plaster_spec, sh_plaster, (0.697, 0.775, 0.710)),
        "plaster_white_de": (plaster_spec, sh_plaster, (1.000, 1.000, 1.000)),
        # Clay roof family (relative to sh_clay base tint 1.08,0.88,0.92)
        "roof_clay_de": (clay_spec, sh_clay, (0.796, 0.795, 0.674)),
        "roof_clay_red_de": (clay_spec, sh_clay, (1.000, 0.818, 0.630)),
        "roof_clay_brown_de": (clay_spec, sh_clay, (0.667, 0.750, 0.630)),
        "roof_clay_rose_de": (clay_spec, sh_clay, (0.963, 1.000, 1.000)),
        # Slate roof family (relative to sh_slate base tint 1.02,1.02,1.05)
        "roof_slate_de": (slate_spec, sh_slate, (0.804, 0.824, 0.838)),
        "roof_slate_dark_de": (slate_spec, sh_slate, (0.549, 0.578, 0.629)),
        "roof_slate_light_de": (slate_spec, sh_slate, (1.000, 1.000, 1.000)),
        # Metal roof family (relative to sh_metal base tint 0.66,0.78,0.72)
        "roof_metal_de": (metal_spec, sh_metal, (1.000, 0.872, 1.000)),
        "roof_metal_green_de": (metal_spec, sh_metal, (0.939, 1.000, 0.917)),
        # Cycle 6: brick family consolidated onto brick_wall_001 (256px)
        "brick_sand_de": (brick_spec, sh_brick, (1.000, 1.000, 1.000)),
        "brick_red_de": (brick_spec, sh_brick, (1.000, 0.940, 0.880)),
        # Stone/ashlar wall family reuses crisp shared plaster maps (tinted sandstone)
        "stone_wall_de": (plaster_spec, sh_plaster, (0.640, 0.580, 0.500)),
        # Concrete family shared (concrete_conc light / plinth_dark neutral dark)
        "concrete_conc": (conc_spec, sh_conc, (0.836, 0.884, 0.930)),
        "plinth_dark_de": (conc_spec, sh_conc, (0.721, 0.860, 1.000)),
        # Paving family shared (warm precast tint over rectangular paving)
        "block_warm_de": (pave_spec, pave_diff, (0.848, 0.844, 0.790)),
    }
    for k in list(shared_specs.keys()):
        mb._tex_specs.pop(k, None)
    orig_get = mb.get

    def shared_get(name):
        import bpy
        if name in bpy.data.materials:
            mb._blender_mats[name] = name
            return bpy.data.materials[name]
        if name in shared_specs:
            spec, diff_path, frac = shared_specs[name]
            mat = _build_shared_diff_mat(mb, name, spec, diff_path, frac)
            mb._blender_mats[name] = name
            return mat
        return orig_get(name)

    mb.get = shared_get
    _ensure_sign_atlas(sc)


def _hash_id(s):
    return zlib.crc32(str(s).encode("utf-8")) & 0x7FFFFFFF


# ==============================================================================
# Global FSB sampler + fast 0.5 m asphalt raster (exact fallback everywhere)
# ==============================================================================
print("[KS-028] Loading global FSB sampler for asphalt raster...", flush=True)
FSB = FSBSurfaceSampler(TILES, 5430.0, -6240.0, roi=(5075.0, 5785.0, -6505.0, -5975.0), cell_size=4.0)
RX0, RX1, RZ0, RZ1 = 5080.0, 5780.0, -6500.0, -5980.0
RES = 0.5
_NX = int(round((RX1 - RX0) / RES)) + 1
_NZ = int(round((RZ1 - RZ0) / RES)) + 1
_ASPH = np.zeros((_NX, _NZ), dtype=bool)
_ASPH_Y = np.full((_NX, _NZ), np.nan, dtype=np.float32)


def _build_asphalt_raster():
    tris = FSB.tris[FSB.tri_mats == GM_ASPHALT] if len(FSB.tris) else []
    tx = tris[:, :, 0]
    ty = tris[:, :, 1]
    tz = tris[:, :, 2]
    i0 = np.floor((tx.min(axis=1) - RX0) / RES).astype(int)
    i1 = np.ceil((tx.max(axis=1) - RX0) / RES).astype(int)
    j0 = np.floor((tz.min(axis=1) - RZ0) / RES).astype(int)
    j1 = np.ceil((tz.max(axis=1) - RZ0) / RES).astype(int)
    keep = (i1 >= 0) & (i0 < _NX) & (j1 >= 0) & (j0 < _NZ)
    for k in np.where(keep)[0]:
        ax, ay, az = tx[k, 0], ty[k, 0], tz[k, 0]
        bx, by, bz = tx[k, 1], ty[k, 1], tz[k, 1]
        cx_, cy_, cz_ = tx[k, 2], ty[k, 2], tz[k, 2]
        den = (bz - cz_) * (ax - cx_) + (cx_ - bx) * (az - cz_)
        if abs(den) < 1e-9:
            continue
        a = max(0, int(i0[k]))
        b = min(_NX - 1, int(i1[k]))
        c = max(0, int(j0[k]))
        d = min(_NZ - 1, int(j1[k]))
        if b < a or d < c:
            continue
        px = RX0 + np.arange(a, b + 1)[:, None] * RES
        pz = RZ0 + np.arange(c, d + 1)[None, :] * RES
        w0 = ((bz - cz_) * (px - cx_) + (cx_ - bx) * (pz - cz_)) / den
        w1 = ((cz_ - az) * (px - cx_) + (ax - cx_) * (pz - cz_)) / den
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        _ASPH[a:b + 1, c:d + 1] |= inside
        if np.any(inside):
            yk = ay * w0 + by * w1 + cy_ * w2
            sub = _ASPH_Y[a:b + 1, c:d + 1]
            cur = np.where(inside, yk, -1e9)
            sub[:] = np.where(cur > sub, cur, sub)


def _dilate(m, iters=1):
    for _ in range(iters):
        p = np.pad(m, 1, mode="constant", constant_values=False)
        out = np.zeros_like(m)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                out |= p[1 + di:1 + di + m.shape[0], 1 + dj:1 + dj + m.shape[1]]
        m = out
    return m


_build_asphalt_raster()
_DIL2 = _dilate(_ASPH, 2)   # conservative ~1.0 m margin for fast rejection
_DIL1 = _dilate(_ASPH, 1)   # ~0.5 m
print(f"[KS-028] asphalt raster {_NX}x{_NZ} cells={int(_ASPH.sum())}", flush=True)


def _raster_idx(x, z):
    return int(round((x - RX0) / RES)), int(round((z - RZ0) / RES))


def _fast_clear(x, z, margin=1):
    ii, jj = _raster_idx(x, z)
    if ii < 0 or jj < 0 or ii >= _NX or jj >= _NZ:
        return False
    g = _DIL2 if margin >= 2 else (_DIL1 if margin >= 1 else _ASPH)
    return not bool(g[ii, jj])


def _asph_y_exact(x, z):
    hits = FSB.hits_at(x, z)
    ys = [y for m, y, _ in hits if m == GM_ASPHALT]
    if ys:
        return max(ys)
    return FSB.surface_y(x, z, mode="road")


# ==============================================================================
# Geometry helpers
# ==============================================================================

def poly_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return abs(s) * 0.5


def poly_centroid(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def clip_axis(pts, axis, bound, keep_ge):
    out = []
    n = len(pts)
    for i in range(n):
        p0 = pts[i]
        p1 = pts[(i + 1) % n]
        v0 = p0[axis] - bound
        v1 = p1[axis] - bound
        if not keep_ge:
            v0, v1 = -v0, -v1
        in0, in1 = (v0 >= 0.0), (v1 >= 0.0)
        if in0:
            out.append(p0)
        if in0 != in1:
            t = v0 / (v0 - v1)
            out.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))
    return out


def clip_rect(pts, x0, x1, z0, z1):
    cur = [(float(p[0]), float(p[1])) for p in pts]
    for ax, b, kg in ((0, x0, True), (0, x1, False), (1, z0, True), (1, z1, False)):
        if len(cur) < 3:
            return []
        cur = clip_axis(cur, ax, b, kg)
    return cur


def shrink_pts(pts, f):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * f, cz + (p[1] - cz) * f) for p in pts]


def rect_obb(corners):
    """Basis record for a 4-corner rectangle (cx,cz,ux,uz,hL,hW)."""
    c0, c1, c2, c3 = corners[0], corners[1], corners[2], corners[3]
    ex = (c1[0] - c0[0], c1[1] - c0[1])
    L = math.hypot(*ex) or 1.0
    ux, uz = ex[0] / L, ex[1] / L
    e2 = (c3[0] - c0[0], c3[1] - c0[1])
    W = abs(e2[0] * (-uz) + e2[1] * ux)
    cx = 0.25 * (c0[0] + c1[0] + c2[0] + c3[0])
    cz = 0.25 * (c0[1] + c1[1] + c2[1] + c3[1])
    return {"cx": cx, "cz": cz, "ux": ux, "uz": uz, "hL": 0.5 * L, "hW": 0.5 * W}


def obb_blocked(obbs, x, z, margin=0.0):
    for o in obbs:
        dx, dz = x - o["cx"], z - o["cz"]
        u = dx * o["ux"] + dz * o["uz"]
        v = -dx * o["uz"] + dz * o["ux"]
        if abs(u) <= o["hL"] + margin and abs(v) <= o["hW"] + margin:
            return True
    return False


def _sign_mat_uv(sign_key):
    """Resolve sign_key (either raw text or legacy ShopSign hash) to (atlas_mat, uv_rect)."""
    return SIGN_ATLAS_MAT, _sign_uv(sign_key)


def _emit_sign_quad(sc, p0, p1, p2, p3, text, n_world=None):
    smat, suv = _sign_mat_uv(text)
    _add_quad_w(sc, p0, p1, p2, p3, smat, n_world=n_world, uv_rect=suv)


def _add_quad_w(sc, p0, p1, p2, p3, mat, n_world=None, uv_rect=None, uv_scale=None, force_uv=None):
    """World-coord quad with outward winding forced by n_world (world vector)."""
    if isinstance(mat, str):
        if mat in SIGN_ATLAS_STYLE:
            uv_rect = _sign_uv(mat)
            mat = SIGN_ATLAS_MAT
        elif mat == SIGN_ATLAS_MAT:
            if uv_rect is None:
                uv_rect = _sign_uv("LADEN")
        elif mat.startswith("ShopSign_"):
            uv_rect = _sign_uv("LADEN")
            mat = SIGN_ATLAS_MAT
    pts = [tuple(map(float, p)) for p in (p0, p1, p2, p3)]
    loc = [sc.to_local(*p) for p in pts]
    order = [0, 1, 2, 3]
    if n_world is not None:
        tl = (n_world[0], -n_world[2], n_world[1])
        a, b, c = loc[0], loc[1], loc[2]
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * tl[0] + ny * tl[1] + nz * tl[2] < 0.0:
            order = [1, 0, 3, 2]
    lp = [loc[k] for k in order]
    if force_uv is not None:
        uvs = [force_uv[k] for k in order]
    elif uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        base = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        uvs = [base[k] for k in order]
    else:
        s = float(uv_scale) if uv_scale else (1.0 / 2.0)
        a, b, d = lp[0], lp[1], lp[3]
        eu = math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + (b[2] - a[2]) ** 2) * s
        ev = math.sqrt((d[0] - a[0]) ** 2 + (d[1] - a[1]) ** 2 + (d[2] - a[2]) ** 2) * s
        uvs = [(0.0, 0.0), (eu, 0.0), (eu, ev), (0.0, ev)]
    idxs = [sc.mesh.add_vert(*p) for p in lp]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def add_box_w(sc, x0, x1, y0, y1, z0, z1, mat, skip_bottom=True):
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    if z1 < z0:
        z0, z1 = z1, z0
    _add_quad_w(sc, (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1), mat, (0, 1, 0))
    _add_quad_w(sc, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), mat, (0, 0, 1))
    _add_quad_w(sc, (x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0), mat, (0, 0, -1))
    _add_quad_w(sc, (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), mat, (-1, 0, 0))
    _add_quad_w(sc, (x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), mat, (1, 0, 0))
    if not skip_bottom:
        _add_quad_w(sc, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), mat, (0, -1, 0))


def add_obox_w(sc, cx, cy, cz, sx, sz, sy, yaw, mat, skip_bottom=False):
    """Oriented box: local x->(cos,sin) in world XZ, local z->(-sin,cos)."""
    c, s = math.cos(yaw), math.sin(yaw)
    hx, hz = sx * 0.5, sz * 0.5
    y0, y1 = cy - sy * 0.5, cy + sy * 0.5

    def P(lx, y, lz):
        return (cx + lx * c - lz * s, y, cz + lx * s + lz * c)

    b00, b10, b11, b01 = P(-hx, y0, -hz), P(hx, y0, -hz), P(hx, y0, hz), P(-hx, y0, hz)
    t00, t10, t11, t01 = P(-hx, y1, -hz), P(hx, y1, -hz), P(hx, y1, hz), P(-hx, y1, hz)
    nx, nz = c, s
    ex, ez = -s, c
    _add_quad_w(sc, t00, t10, t11, t01, mat, (0, 1, 0))
    if not skip_bottom:
        _add_quad_w(sc, b01, b11, b10, b00, mat, (0, -1, 0))
    _add_quad_w(sc, b10, b11, t11, t10, mat, (nx, 0, nz))
    _add_quad_w(sc, b01, b00, t00, t01, mat, (-nx, 0, -nz))
    _add_quad_w(sc, b11, b01, t01, t11, mat, (ex, 0, ez))
    _add_quad_w(sc, b00, b10, t10, t00, mat, (-ex, 0, -ez))


def add_pyramid_w(sc, cx, cz, y0, y1, sx, sz, yaw, mat):
    c, s = math.cos(yaw), math.sin(yaw)
    hx, hz = sx * 0.5, sz * 0.5

    def P(lx, y, lz):
        return (cx + lx * c - lz * s, y, cz + lx * s + lz * c)

    base = [P(-hx, y0, -hz), P(hx, y0, -hz), P(hx, y0, hz), P(-hx, y0, hz)]
    apex = (cx, y1, cz)
    for i in range(4):
        a, b = base[i], base[(i + 1) % 4]
        # outward normal
        mx, mz = (a[0] + b[0]) * 0.5 - cx, (a[2] + b[2]) * 0.5 - cz
        _add_tri_w(sc, a, b, apex, mat, (mx, 0.2, mz))


def _add_tri_w(sc, p0, p1, p2, mat, n_world=None, uv_rect=None, force_uv=None):
    pts = [tuple(map(float, p)) for p in (p0, p1, p2)]
    loc = [sc.to_local(*p) for p in pts]
    order = [0, 1, 2]
    if n_world is not None:
        tl = (n_world[0], -n_world[2], n_world[1])
        a, b, c = loc
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * tl[0] + ny * tl[1] + nz * tl[2] < 0.0:
            order = [0, 2, 1]
    lp = [loc[k] for k in order]
    if force_uv is not None:
        uvs = [force_uv[k] for k in order]
    elif uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        base = [(u0, v0), (u1, v0), (0.5 * (u0 + u1), v1)]
        uvs = [base[k] for k in order]
    else:
        a, b, d = lp[0], lp[1], lp[2]
        eu = math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + (b[2] - a[2]) ** 2) * 0.5
        ev = math.sqrt((d[0] - a[0]) ** 2 + (d[1] - a[1]) ** 2 + (d[2] - a[2]) ** 2) * 0.5
        uvs = [(0.0, 0.0), (eu, 0.0), (0.5 * eu, ev)]
    idxs = [sc.mesh.add_vert(*p) for p in lp]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def add_cyl_w(sc, wx, wz, y0, y1, r, mat, segs=8, cap_top=True):
    lx, ly, _ = sc.to_local(wx, y0, wz)
    sc.mesh.add_cylinder_world(lx, ly, y0 - sc.anchor_y, y1 - sc.anchor_y, r, mat, segs=segs, cap_top=cap_top)


def add_disc_wall(sc, fr, uc, yc, r, mat, segs=8, d=0.045, uv_rect=None):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def P(u, y, dd=d):
        return (p0x + ux * u + nx * dd, y, p0z + uz * u + nz * dd)

    c = P(uc, yc)
    nw = (nx, 0.0, nz)
    ring = [P(uc + math.cos(2 * math.pi * k / segs) * r, yc + math.sin(2 * math.pi * k / segs) * r) for k in range(segs)]
    ur = uv_rect if uv_rect is not None else (0.05, 0.05, 0.45, 0.95)
    for k in range(segs):
        _add_tri_w(sc, c, ring[k], ring[(k + 1) % segs], mat, nw, uv_rect=ur)


def _lancet_window(sc, fr, uc, y0, w, h, trim_mat="SandstoneTrimDE", glass_mat="THA7WindowAtlasDE",
                   frame_mat="WhiteFrameDE", mullion=True, trim=True):
    """Tall Gothic/Romanesque lancet window with stone surround and pointed arch head."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    nw = (nx, 0.0, nz)

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    u0, u1 = uc - w * 0.5, uc + w * 0.5
    ah = w * 0.58
    ys = y0 + max(0.4, h - ah)
    if trim:
        t = 0.16
        _add_quad_w(sc, P(u0 - t, y0 - 0.14, 0.024), P(u1 + t, y0 - 0.14, 0.024),
                    P(u1 + t, ys, 0.024), P(u0 - t, ys, 0.024), trim_mat, nw)
        _add_tri_w(sc, P(u0 - t, ys, 0.024), P(u1 + t, ys, 0.024), P(uc, ys + ah + 0.28, 0.024), trim_mat, nw)
        _add_quad_w(sc, P(u0 - 0.22, y0 - 0.14, 0.024), P(u1 + 0.22, y0 - 0.14, 0.024),
                    P(u1 + 0.22, y0 - 0.14, 0.15), P(u0 - 0.22, y0 - 0.14, 0.15), trim_mat, (0, 1, 0))
    _add_quad_w(sc, P(u0, y0, 0.044), P(u1, y0, 0.044), P(u1, ys, 0.044), P(u0, ys, 0.044),
                glass_mat, nw, uv_rect=(0.05, 0.05, 0.95, 0.55))
    _add_tri_w(sc, P(u0, ys, 0.044), P(u1, ys, 0.044), P(uc, ys + ah, 0.044), glass_mat, nw,
               uv_rect=(0.05, 0.50, 0.95, 0.95))
    if mullion:
        um = uc
        _add_quad_w(sc, P(um - 0.035, y0, 0.054), P(um + 0.035, y0, 0.054),
                    P(um + 0.035, ys + ah * 0.72, 0.054), P(um - 0.035, ys + ah * 0.72, 0.054),
                    frame_mat, nw)
        yt = y0 + (ys - y0) * 0.62
        _add_quad_w(sc, P(u0, yt - 0.04, 0.052), P(u1, yt - 0.04, 0.052),
                    P(u1, yt + 0.04, 0.052), P(u0, yt + 0.04, 0.052), frame_mat, nw)


def _rose_window(sc, fr, uc, yc, r, trim_mat="SandstoneTrimDE", segs=12):
    """Circular stone-trimmed rose window with radial tracery spokes."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    nw = (nx, 0.0, nz)
    add_disc_wall(sc, fr, uc, yc, r * 1.28, trim_mat, segs=segs, d=0.036)
    add_disc_wall(sc, fr, uc, yc, r, "THA7WindowAtlasDE", segs=segs, d=0.046)

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    for k in range(8):
        a = math.pi * k / 4.0
        ca, sa = math.cos(a), math.sin(a)
        wa = 0.06
        _add_quad_w(sc, P(uc - sa * wa, yc + ca * wa, 0.054), P(uc + sa * wa, yc - ca * wa, 0.054),
                    P(uc + ca * r + sa * wa, yc + sa * r - ca * wa, 0.054),
                    P(uc + ca * r - sa * wa, yc + sa * r + ca * wa, 0.054), trim_mat, nw)
    add_disc_wall(sc, fr, uc, yc, r * 0.24, trim_mat, segs=8, d=0.058)


def _grid_clear_world(pts, extra_obbs=None, margin=0.15, pad=0.10):
    for x, z in pts:
        if not _fast_clear(x, z, 1) or FSB.has_asphalt_pad(x, z, pad=pad):
            return False
        if extra_obbs and obb_blocked(extra_obbs, x, z, margin=margin):
            return False
    return True


def _paved_apron(sc, cx, cz, sx, sz, yaw, mat="cobble_cool_de", lift=0.035, obbs=None, avoid=True):
    """Grounded courtyard/forecourt paving apron with buried skirts, following terrain."""
    c, s = math.cos(yaw), math.sin(yaw)
    hx, hz = sx * 0.5, sz * 0.5

    def W(lx, lz):
        return (cx + lx * c - lz * s, cz + lx * s + lz * c)

    nx_g, nz_g = 3, 3
    grid = [[W(-hx + sx * i / (nx_g - 1), -hz + sz * j / (nz_g - 1)) for i in range(nx_g)] for j in range(nz_g)]
    flat = [p for row in grid for p in row]
    if avoid and not _grid_clear_world(flat, extra_obbs=obbs, margin=0.25, pad=0.12):
        return False
    ys = [[float(FSB.hgt_at(p[0], p[1])) + lift for p in row] for row in grid]
    for j in range(nz_g - 1):
        for i in range(nx_g - 1):
            p00 = (grid[j][i][0], ys[j][i], grid[j][i][1])
            p10 = (grid[j][i + 1][0], ys[j][i + 1], grid[j][i + 1][1])
            p11 = (grid[j + 1][i + 1][0], ys[j + 1][i + 1], grid[j + 1][i + 1][1])
            p01 = (grid[j + 1][i][0], ys[j + 1][i], grid[j + 1][i][1])
            _add_quad_w(sc, p00, p10, p11, p01, mat, (0, 1, 0), uv_scale=0.5)
    ring = [grid[0][i] for i in range(nx_g)] + [grid[j][nx_g - 1] for j in range(1, nz_g)] + \
           [grid[nz_g - 1][i] for i in range(nx_g - 2, -1, -1)] + [grid[j][0] for j in range(nz_g - 2, 0, -1)]
    yring = [ys[0][i] for i in range(nx_g)] + [ys[j][nx_g - 1] for j in range(1, nz_g)] + \
            [ys[nz_g - 1][i] for i in range(nx_g - 2, -1, -1)] + [ys[j][0] for j in range(nz_g - 2, 0, -1)]
    m = len(ring)
    for k in range(m):
        a, b = ring[k], ring[(k + 1) % m]
        ya, yb = yring[k], yring[(k + 1) % m]
        mx, mz = 0.5 * (a[0] + b[0]) - cx, 0.5 * (a[1] + b[1]) - cz
        _add_quad_w(sc, (a[0], ya - 0.38, a[1]), (b[0], yb - 0.38, b[1]), (b[0], yb, b[1]), (a[0], ya, a[1]),
                    "granite_de", (mx, 0, mz))
    return True


def _stone_steps(sc, ox, oz, y_top, y_bot, width, n_steps, yaw, mat="granite_de"):
    """N stacked stone steps descending along local +x direction from (ox,oz)."""
    c, s = math.cos(yaw), math.sin(yaw)
    depth = 0.34
    for k in range(n_steps):
        yk = y_bot + (y_top - y_bot) * (k + 1) / (n_steps + 0.5)
        d0 = k * depth
        d1 = d0 + depth
        hw = width * 0.5
        p0 = (ox + d0 * c - (-hw) * s, yk, oz + d0 * s + (-hw) * c)
        p1 = (ox + d0 * c - (hw) * s, yk, oz + d0 * s + (hw) * c)
        p2 = (ox + d1 * c - (hw) * s, yk, oz + d1 * s + (hw) * c)
        p3 = (ox + d1 * c - (-hw) * s, yk, oz + d1 * s + (-hw) * c)
        _add_quad_w(sc, p0, p1, p2, p3, mat, (0, 1, 0))
        _add_quad_w(sc, (p3[0], yk - 0.16, p3[2]), (p2[0], yk - 0.16, p2[2]), p2, p3, mat, (c, 0, s))


# ==============================================================================
# Cycle 5: true wall openings (for recessed reveals) + merged multi-wing hip roof
# ==============================================================================

def _emit_wall_face_holes(sc, bh, fr, holes, y_bot=None, y_top=None):
    """Emit one opaque wall face as vertical columns minus rectangular window holes.
    `holes` = list of (u0, u1, y0, y1). Mirrors mapkit's column tiling so recessed
    window reveals (glass behind wall plane) are fully visible with real shadow depth."""
    wall_mat = bh.wall_mat
    if y_bot is None:
        y_bot = bh.plinth_top_y
    if y_top is None:
        y_top = bh.eave_y
    L = float(fr["L"])
    if L < 1.0 or y_top <= y_bot + 0.01:
        return
    nx, nz = fr["nx"], fr["nz"]
    nw = (nx, 0.0, nz)
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]

    def P(u, y):
        return (p0x + ux * u + nx * 0.0, y, p0z + uz * u + nz * 0.0)

    u_edges = [0.0, L]
    clean_holes = []
    for (h0, h1, hy0, hy1) in (holes or []):
        h0 = max(0.05, min(L - 0.05, float(h0)))
        h1 = max(0.05, min(L - 0.05, float(h1)))
        hy0 = max(y_bot + 0.02, float(hy0))
        hy1 = min(y_top - 0.02, float(hy1))
        if h1 - h0 > 0.08 and hy1 - hy0 > 0.08:
            clean_holes.append((h0, h1, hy0, hy1))
            u_edges.append(h0)
            u_edges.append(h1)
    u_edges.sort()
    u_clean = [u_edges[0]]
    for ue in u_edges[1:]:
        if ue - u_clean[-1] > 0.025:
            u_clean.append(ue)
    if L - u_clean[-1] > 0.025:
        u_clean.append(L)
    else:
        u_clean[-1] = L

    def band(ua, ub, ya, yb):
        if ub - ua < 0.02 or yb - ya < 0.02:
            return
        uv = [(ua * 0.5, ya * 0.5), (ub * 0.5, ya * 0.5), (ub * 0.5, yb * 0.5), (ua * 0.5, yb * 0.5)]
        _add_quad_w(sc, P(ua, ya), P(ub, ya), P(ub, yb), P(ua, yb), wall_mat, nw, force_uv=uv)

    for ui in range(len(u_clean) - 1):
        ua, ub = u_clean[ui], u_clean[ui + 1]
        umid = 0.5 * (ua + ub)
        spans = []
        for (h0, h1, hy0, hy1) in clean_holes:
            if h1 > ua + 0.01 and h0 < ub - 0.01 and h0 <= umid <= h1:
                spans.append((hy0, hy1))
        spans.sort()
        merged = []
        for ya, yb in spans:
            if not merged or ya > merged[-1][1] + 0.01:
                merged.append([ya, yb])
            else:
                merged[-1][1] = max(merged[-1][1], yb)
        cur = y_bot
        for ya, yb in merged:
            if ya > cur + 0.005:
                band(ua, ub, cur, ya)
            cur = max(cur, yb)
        if y_top > cur + 0.005:
            band(ua, ub, cur, y_top)


def _ru_poly_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return 0.5 * s


def _ru_clip_le(poly, a, b, c):
    """Clip convex/simple polygon to halfplane a*x + b*y <= c."""
    out = []
    if not poly:
        return out
    n = len(poly)
    for i in range(n):
        p0 = poly[i]
        p1 = poly[(i + 1) % n]
        v0 = a * p0[0] + b * p0[1] - c
        v1 = a * p1[0] + b * p1[1] - c
        in0, in1 = (v0 <= 1e-9), (v1 <= 1e-9)
        if in0:
            out.append(p0)
        if in0 != in1:
            t = v0 / (v0 - v1)
            out.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))
    return out


def _ru_rect_union_loops(rects):
    """Exact union boundary loops of axis-aligned rects [(a0,a1,b0,b1)]."""
    from collections import defaultdict
    xs = sorted(set([round(r[0], 5) for r in rects] + [round(r[1], 5) for r in rects]))
    ys = sorted(set([round(r[2], 5) for r in rects] + [round(r[3], 5) for r in rects]))
    cells = set()
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cx = 0.5 * (xs[i] + xs[i + 1])
            cy = 0.5 * (ys[j] + ys[j + 1])
            if any(r[0] < cx < r[1] and r[2] < cy < r[3] for r in rects):
                cells.add((i, j))
    out = defaultdict(list)
    for (i, j) in cells:
        x0, x1, y0, y1 = xs[i], xs[i + 1], ys[j], ys[j + 1]
        if (i, j - 1) not in cells:
            out[(round(x0, 5), round(y0, 5))].append((round(x1, 5), round(y0, 5)))
        if (i + 1, j) not in cells:
            out[(round(x1, 5), round(y0, 5))].append((round(x1, 5), round(y1, 5)))
        if (i, j + 1) not in cells:
            out[(round(x1, 5), round(y1, 5))].append((round(x0, 5), round(y1, 5)))
        if (i - 1, j) not in cells:
            out[(round(x0, 5), round(y1, 5))].append((round(x0, 5), round(y0, 5)))
    loops = []
    while out:
        start = next(iter(out))
        loop = [start]
        cur = start
        guard = 0
        while guard < 2000:
            guard += 1
            nxts = out.get(cur)
            if not nxts:
                break
            nxt = nxts.pop()
            if not nxts:
                del out[cur]
            if nxt == start:
                break
            loop.append(nxt)
            cur = nxt
        if len(loop) >= 4:
            loops.append(loop)
    return loops


def _ru_simplify_loop(poly, ep=1e-5):
    out = []
    for p in poly:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > ep:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= ep:
        out.pop()
    changed = True
    while changed and len(out) > 3:
        changed = False
        n = len(out)
        for i in range(n):
            a = out[(i - 1) % n]
            b = out[i]
            c = out[(i + 1) % n]
            v1 = (b[0] - a[0], b[1] - a[1])
            v2 = (c[0] - b[0], c[1] - b[1])
            L1 = math.hypot(*v1)
            L2 = math.hypot(*v2)
            if L1 < 1e-9 or L2 < 1e-9:
                out.pop(i)
                changed = True
                break
            cr = v1[0] * v2[1] - v1[1] * v2[0]
            dot = v1[0] * v2[0] + v1[1] * v2[1]
            if abs(cr) / (L1 * L2) < 1e-4 and dot > 0:
                out.pop(i)
                changed = True
                break
    return out


def _ru_hip_facets(loop):
    """Exact 45-degree straight-skeleton hip roof facets on a rectilinear loop.
    Returns [(pieces, (nx, ny, c), area)] where each convex piece has height
    h(p) = nx*x + ny*y - c, and plane normals are unit inward edge normals."""
    loop = _ru_simplify_loop(loop)
    if _ru_poly_area(loop) < 0:
        loop = list(reversed(loop))
    n = len(loop)
    edges = []
    for i in range(n):
        p0 = loop[i]
        p1 = loop[(i + 1) % n]
        dx = p1[0] - p0[0]
        dy = p1[1] - p0[1]
        L = math.hypot(dx, dy)
        if L < 1e-7:
            continue
        nx, ny = -dy / L, dx / L
        c = nx * p0[0] + ny * p0[1]
        edges.append((nx, ny, c))
    uniq = []
    for (nx, ny, c) in edges:
        if not any(abs(nx - ux) < 1e-7 and abs(ny - uy) < 1e-7 and abs(c - uc) < 1e-5 for (ux, uy, uc) in uniq):
            uniq.append((nx, ny, c))
    facets = []
    for i, (nx, ny, c) in enumerate(uniq):
        pieces = [_ru_clip_le(loop, -nx, -ny, -c)]  # h_i >= 0
        pieces = [p for p in pieces if len(p) >= 3 and _ru_poly_area(p) > 1e-7]
        for j, (mx, my, mc) in enumerate(uniq):
            if j == i or not pieces:
                continue
            if abs(nx - mx) < 1e-9 and abs(ny - my) < 1e-9:
                if mc <= c + 1e-9:
                    continue
                pieces = [_ru_clip_le(pp, mx, my, mc) for pp in pieces]
                pieces = [pp for pp in pieces if len(pp) >= 3 and _ru_poly_area(pp) > 1e-7]
                continue
            new_pieces = []
            for pc in pieces:
                # outside H_j (h_j <= 0) keeps j inactive
                le = _ru_clip_le(pc, mx, my, mc)
                ge = _ru_clip_le(pc, -mx, -my, -mc)
                if len(le) >= 3 and _ru_poly_area(le) > 1e-7:
                    new_pieces.append(le)
                if len(ge) >= 3 and _ru_poly_area(ge) > 1e-7:
                    kk = _ru_clip_le(ge, nx - mx, ny - my, c - mc + 1e-9)  # h_i <= h_j
                    if len(kk) >= 3 and _ru_poly_area(kk) > 1e-7:
                        new_pieces.append(kk)
            pieces = new_pieces
        tot = sum(_ru_poly_area(p) for p in pieces if len(p) >= 3)
        if tot > 1e-5:
            facets.append((pieces, (nx, ny, c), tot))
    return facets


def _wing_rects_ab(wing_rects):
    """Convert wing world corner lists to shared OBB frame (a0,a1,b0,b1) + basis."""
    rc0 = wing_rects[0]
    ux = rc0[1][0] - rc0[0][0]
    uz = rc0[1][1] - rc0[0][1]
    L0 = math.hypot(ux, uz)
    if L0 < 0.5:
        ux = rc0[3][0] - rc0[0][0]
        uz = rc0[3][1] - rc0[0][1]
        L0 = math.hypot(ux, uz)
    if L0 < 0.5:
        return None
    ux /= L0
    uz /= L0
    vx, vz = -uz, ux
    rects_ab = []
    max_dev = 0.0
    for rc in wing_rects:
        aa = [p[0] * ux + p[1] * uz for p in rc]
        bb = [p[0] * vx + p[1] * vz for p in rc]
        a0, a1, b0, b1 = min(aa), max(aa), min(bb), max(bb)
        # verify rect is axis-aligned in this frame
        for p, a, b in zip(rc, aa, bb):
            da = min(abs(a - a0), abs(a - a1))
            db = min(abs(b - b0), abs(b - b1))
            max_dev = max(max_dev, min(da, db))
            max_dev = max(max_dev, min(da, db) if False else 0.0)
        # actually require each corner is near bbox corner
        for (a, b) in zip(aa, bb):
            if not ((abs(a - a0) < 0.06 or abs(a - a1) < 0.06) and (abs(b - b0) < 0.06 or abs(b - b1) < 0.06)):
                return None
        rects_ab.append((a0, a1, b0, b1))
    return rects_ab, (ux, uz, vx, vz)


def _equalize_wing_eaves(g_est, floors, floor_h, max_eave_span=0.40):
    """Cycle 9: solve per-wing (floors_i, floor_h_i) so every wing eave lands within
    `max_eave_span` on steep hillside terrain (e.g. ne_schlangenweg_w way/...d3V 5.6 m ground
    span -> 1-storey low wing + 2-storey high wing both eave at same level).
    Returns list of (floors_i, floor_h_i) or None if already aligned / unsolvable."""
    n = len(g_est)
    if n < 2:
        return None
    base = [g + 0.65 + floors * floor_h for g in g_est]
    tgt = sum(base) / float(n)
    # quick check: current floor_h-only clamp
    fhs0 = [max(1.90, min(4.60, (tgt - 0.65 - g) / max(1, floors))) for g in g_est]
    ev0 = [g + 0.65 + floors * f for g, f in zip(g_est, fhs0)]
    if max(ev0) - min(ev0) <= max_eave_span:
        return None
    best = None
    lo_T = min(base) - 2.5
    hi_T = max(base) + 2.5
    steps = int(round((hi_T - lo_T) / 0.10))
    for si in range(steps + 1):
        T = lo_T + si * 0.10
        plan = []
        cost = abs(T - tgt) * 0.25
        ok = True
        for g_w in g_est:
            wi_best = None
            for fl in (floors - 1, floors, floors + 1):
                if fl < 1 or fl > 8:
                    continue
                fh_w = (T - 0.65 - g_w) / float(fl)
                if fh_w < 2.65 or fh_w > 4.50:
                    continue
                c_w = abs(fl - floors) * 0.55 + abs(fh_w - floor_h) * 0.22
                if wi_best is None or c_w < wi_best[0]:
                    wi_best = (c_w, fl, fh_w)
            if wi_best is None:
                ok = False
                break
            cost += wi_best[0]
            plan.append((wi_best[1], wi_best[2]))
        if not ok:
            continue
        if best is None or cost < best[0]:
            best = (cost, plan)
    return best[1] if best else None


def _ru_bridge_gaps(rects_ab, max_gap=4.0, min_overlap=0.4):
    """Cycle 6/7: bridge gaps between abutting wing rectangles (caused by per-wing
    asphalt-clearance shrink) so the union hip roof forms one continuous loop instead of falling
    back to disjoint per-wing pitched roofs (fixes ne_schlangenweg_m way/148251242 and wider
    L-notches / nw_weinberg_ne way/191125783)."""
    rects = [tuple(float(v) for v in r) for r in rects_ab]
    guard = 0
    while guard < 8:
        guard += 1
        added = []
        n = len(rects)
        for i in range(n):
            for j in range(i + 1, n):
                r1, r2 = rects[i], rects[j]
                ob0, ob1 = max(r1[2], r2[2]), min(r1[3], r2[3])
                if ob1 - ob0 >= min_overlap:
                    if r1[1] < r2[0] and r2[0] - r1[1] <= max_gap:
                        added.append((r1[1], r2[0], ob0, ob1))
                    elif r2[1] < r1[0] and r1[0] - r2[1] <= max_gap:
                        added.append((r2[1], r1[0], ob0, ob1))
                oa0, oa1 = max(r1[0], r2[0]), min(r1[1], r2[1])
                if oa1 - oa0 >= min_overlap:
                    if r1[3] < r2[2] and r2[2] - r1[3] <= max_gap:
                        added.append((oa0, oa1, r1[3], r2[2]))
                    elif r2[3] < r1[2] and r1[2] - r2[3] <= max_gap:
                        added.append((oa0, oa1, r2[3], r1[2]))
        if not added:
            break
        before = len(rects)
        for a in added:
            if all(max(abs(a[k] - b[k]) for k in range(4)) > 0.05 for b in rects):
                rects.append(a)
        if len(rects) == before:
            break
    return rects


def _emit_union_hip_roof(sc, wing_rects, eave_ref, roof_h, roof_mat, overhang=0.26,
                         border_mat="plinth_dark_de", chimneys=None):
    """Emit one continuous hip roof across multiple abutting wings (single union loop).
    Returns True on success, None when geometry is unusable (caller falls back)."""
    fr_ab = _wing_rects_ab(wing_rects)
    if fr_ab is None:
        return None
    rects_ab, (ux, uz, vx, vz) = fr_ab
    rects_ab = _ru_bridge_gaps(rects_ab, max_gap=4.0)
    for ov in (overhang, 0.20, 0.14, 0.08, 0.0, 0.32, 0.42):
        exp = [(a0 - ov, a1 + ov, b0 - ov, b1 + ov) for (a0, a1, b0, b1) in rects_ab]
        loops = _ru_rect_union_loops(exp)
        loops = [l for l in loops if abs(_ru_poly_area(l)) > 0.05]
        if len(loops) != 1:
            continue
        loop = loops[0]
        if _ru_poly_area(loop) < 0:
            loop = list(reversed(loop))
        # check no eave overhang vertex intrudes over GM_ASPHALT (road_hits gate)
        bad_road = False
        for (a, b) in loop:
            wx = a * ux + b * vx
            wz = a * uz + b * vz
            if FSB.has_asphalt_pad(wx, wz, pad=0.04):
                bad_road = True
                break
        if bad_road:
            continue
        # also sample loop edges at 1.5 m for asphalt overhang check
        if not bad_road:
            for k in range(len(loop)):
                pa = loop[k]
                pb = loop[(k + 1) % len(loop)]
                Ls = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
                nS = max(1, int(Ls / 1.6))
                for q in range(1, nS):
                    a = pa[0] + (pb[0] - pa[0]) * q / nS
                    b = pa[1] + (pb[1] - pa[1]) * q / nS
                    if FSB.has_asphalt_pad(a * ux + b * vx, a * uz + b * vz, pad=0.03):
                        bad_road = True
                        break
                if bad_road:
                    break
        if bad_road:
            continue
        facets = _ru_hip_facets(loop)
        if not facets:
            continue
        tot_a = sum(f[2] for f in facets)
        if abs(tot_a - abs(_ru_poly_area(loop))) > 0.05 * abs(_ru_poly_area(loop)):
            continue
        max_h = 0.0
        for (pieces, _nrm, _a) in facets:
            for pc in pieces:
                for (a, b) in pc:
                    hh = _nrm[0] * a + _nrm[1] * b - _nrm[2]
                    if hh > max_h:
                        max_h = hh
        if max_h < 0.5:
            continue
        y_eave = eave_ref - 0.06
        y_peak = eave_ref + roof_h
        y_scale = (y_peak - y_eave) / max_h

        def W2(a, b, h_lin):
            wx = a * ux + b * vx
            wz = a * uz + b * vz
            wy = y_eave + max(0.0, h_lin) * y_scale
            return (wx, wy, wz)

        tw = float(sc.mesh.uv_meters) if hasattr(sc.mesh, "uv_meters") else 2.0
        uv_s = 1.0 / max(1.5, tw)
        for (pieces, nrm, _ar) in facets:
            nx, ny, cc = nrm
            for pc in pieces:
                if len(pc) < 3:
                    continue
                # convex piece -> fan triangulation
                p0 = pc[0]
                h0 = nx * p0[0] + ny * p0[1] - cc
                w0 = W2(p0[0], p0[1], h0)
                uv0 = (p0[0] * uv_s, p0[1] * uv_s)
                for k in range(1, len(pc) - 1):
                    pa = pc[k]
                    pb = pc[k + 1]
                    ha = nx * pa[0] + ny * pa[1] - cc
                    hb = nx * pb[0] + ny * pb[1] - cc
                    wa = W2(pa[0], pa[1], ha)
                    wb = W2(pb[0], pb[1], hb)
                    uva = (pa[0] * uv_s, pa[1] * uv_s)
                    uvb = (pb[0] * uv_s, pb[1] * uv_s)
                    _add_tri_w(sc, w0, wa, wb, roof_mat, (0, 1, 0), force_uv=[uv0, uva, uvb])
        # eave fascia / gutter band along expanded loop
        eave_drop = 0.20
        for k in range(len(loop)):
            pa = loop[k]
            pb = loop[(k + 1) % len(loop)]
            # outward horizontal normal: loop is CCW (interior left) -> outward = (ey, -ex)
            ex = pb[0] - pa[0]
            ey = pb[1] - pa[1]
            el = math.hypot(ex, ey) or 1.0
            oa, ob = ey / el, -ex / el
            owx = oa * ux + ob * vx
            owz = oa * uz + ob * vz
            fa = 0.055 * oa
            fb = 0.055 * ob
            wab = W2(pa[0] + fa, pa[1] + fb, 0.0)
            wbb = W2(pb[0] + fa, pb[1] + fb, 0.0)
            _add_quad_w(sc, (wab[0], wab[1] - eave_drop, wab[2]), (wbb[0], wbb[1] - eave_drop, wbb[2]),
                        (wbb[0], wbb[1] + 0.04, wbb[2]), (wab[0], wab[1] + 0.04, wab[2]),
                        border_mat, (owx, 0.0, owz))
        # optional ridge / peak chimneys supplied as list of (a_frac_bounds?) -> emit at highest piece vertices
        if chimneys:
            # pick up to 2 highest facet piece vertices as ridge anchor points
            anchors = []
            for (pieces, nrm, _ar) in facets:
                for pc in pieces:
                    for (a, b) in pc:
                        hh = nrm[0] * a + nrm[1] * b - nrm[2]
                        anchors.append((hh, a, b))
            anchors.sort(reverse=True)
            used = []
            for (hh, a, b) in anchors:
                if len(used) >= len(chimneys):
                    break
                wx = a * ux + b * vx
                wz = a * uz + b * vz
                if any(math.hypot(wx - ux0, wz - uz0) < 3.2 for (ux0, uz0) in used):
                    continue
                used.append((wx, wz))
                wy = y_eave + max(0.0, hh) * y_scale
                mat_ch, sx, sy = chimneys[len(used) - 1]
                add_obox_w(sc, wx, wy + sy * 0.5 - 0.35, wz, sx, sx, sy + 0.70,
                           math.atan2(uz, ux), mat_ch, skip_bottom=True)
                add_obox_w(sc, wx, wy + sy + 0.36, wz, sx + 0.12, sx + 0.12, 0.10,
                           math.atan2(uz, ux), "plinth_dark_de", skip_bottom=False)
        return {"eave_drop": eave_drop, "roof_h": roof_h, "loop_area": abs(_ru_poly_area(loop))}
    return None


def _window_recessed(sc, fr, uc, y0, ww, wh, frame_mat="WhiteFrameDE", style="full",
                     frame_only=False, trim_mat="SandstoneTrimDE", glass_mat="THA7WindowAtlasDE"):
    """Cycle 4 hero facade window: swept 4-face 3D reveal (0.13 m deep) around a
    recessed THA7 glass pane + projecting 3D stone sill + lintel + inner frame bars.
    Cost per window: 7-11 quads (glass 1, reveals 4, sill top/front 2, lintel 1,
    mullion 1-2) - only used on hero street-facing elevations to stay in GLB budget.
    """
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    nw = (nx, 0.0, nz)

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y1 = y0 + wh
    rec = 0.14
    if frame_only:
        # compact 8-quad reveal (used on non-primary faces / upper floors):
        # 4 stone/trim reveal jambs, recessed glass, 2-quad 3D sill, centre mullion.
        _add_quad_w(sc, P(u0, y0, 0.004), P(u0, y0, -rec), P(u0, y1, -rec), P(u0, y1, 0.004), trim_mat, (ux, 0.0, uz))
        _add_quad_w(sc, P(u1, y0, -rec), P(u1, y0, 0.004), P(u1, y1, 0.004), P(u1, y1, -rec), trim_mat, (-ux, 0.0, -uz))
        _add_quad_w(sc, P(u0, y1, 0.004), P(u0, y1, -rec), P(u1, y1, -rec), P(u1, y1, 0.004), trim_mat, (0.0, -1.0, 0.0))
        _add_quad_w(sc, P(u0, y0, -rec), P(u0, y0, 0.004), P(u1, y0, 0.004), P(u1, y0, -rec), trim_mat, (0.0, 1.0, 0.0))
        _add_quad_w(sc, P(u0 + 0.01, y0 + 0.01, -rec + 0.014), P(u1 - 0.01, y0 + 0.01, -rec + 0.014),
                    P(u1 - 0.01, y1 - 0.01, -rec + 0.014), P(u0 + 0.01, y1 - 0.01, -rec + 0.014),
                    glass_mat, nw, uv_rect=(0.05, 0.05, 0.45, 0.95))
        _add_quad_w(sc, P(u0 - 0.10, y0 - 0.07, 0.0), P(u1 + 0.10, y0 - 0.07, 0.0),
                    P(u1 + 0.10, y0 - 0.07, 0.14), P(u0 - 0.10, y0 - 0.07, 0.14), trim_mat, (0, 1, 0))
        _add_quad_w(sc, P(u0 - 0.10, y0 - 0.13, 0.14), P(u1 + 0.10, y0 - 0.13, 0.14),
                    P(u1 + 0.10, y0 - 0.07, 0.14), P(u0 - 0.10, y0 - 0.07, 0.14), trim_mat, nw)
        if style != "min":
            _add_quad_w(sc, P(uc - 0.03, y0 + 0.01, -rec + 0.030), P(uc + 0.03, y0 + 0.01, -rec + 0.030),
                        P(uc + 0.03, y1 - 0.01, -rec + 0.030), P(uc - 0.03, y1 - 0.01, -rec + 0.030), frame_mat, nw)
        return
    # 1) outer stone trim surround (flat 3-quad border, 0.030 proud)
    tr_w = 0.13
    _add_quad_w(sc, P(u0 - tr_w, y0, 0.030), P(u0, y0, 0.030), P(u0, y1 + tr_w, 0.030), P(u0 - tr_w, y1 + tr_w, 0.030), trim_mat, nw)
    _add_quad_w(sc, P(u1, y0, 0.030), P(u1 + tr_w, y0, 0.030), P(u1 + tr_w, y1 + tr_w, 0.030), P(u1, y1 + tr_w, 0.030), trim_mat, nw)
    _add_quad_w(sc, P(u0 - tr_w, y1, 0.030), P(u1 + tr_w, y1, 0.030), P(u1 + tr_w, y1 + tr_w, 0.030), P(u0 - tr_w, y1 + tr_w, 0.030), trim_mat, nw)
    # 2) 4 inward reveal faces (trim/masonry colored) from plane 0.004 to back plane -rec
    _add_quad_w(sc, P(u0, y0, 0.004), P(u0, y0, -rec), P(u0, y1, -rec), P(u0, y1, 0.004), trim_mat, (ux, 0.0, uz))
    _add_quad_w(sc, P(u1, y0, -rec), P(u1, y0, 0.004), P(u1, y1, 0.004), P(u1, y1, -rec), trim_mat, (-ux, 0.0, -uz))
    _add_quad_w(sc, P(u0, y1, 0.004), P(u0, y1, -rec), P(u1, y1, -rec), P(u1, y1, 0.004), trim_mat, (0.0, -1.0, 0.0))
    _add_quad_w(sc, P(u0, y0, -rec), P(u0, y0, 0.004), P(u1, y0, 0.004), P(u1, y0, -rec), trim_mat, (0.0, 1.0, 0.0))
    # 3) recessed glass pane
    _add_quad_w(sc, P(u0 + 0.01, y0 + 0.01, -rec + 0.014), P(u1 - 0.01, y0 + 0.01, -rec + 0.014),
                P(u1 - 0.01, y1 - 0.01, -rec + 0.014), P(u0 + 0.01, y1 - 0.01, -rec + 0.014),
                glass_mat, nw, uv_rect=(0.05, 0.05, 0.45, 0.95))
    # 4) projecting 3D stone sill (top + front)
    _add_quad_w(sc, P(u0 - 0.17, y0 - 0.075, 0.0), P(u1 + 0.17, y0 - 0.075, 0.0),
                P(u1 + 0.17, y0 - 0.145, 0.165), P(u0 - 0.17, y0 - 0.145, 0.165), trim_mat, (0, 1, 0))
    _add_quad_w(sc, P(u0 - 0.17, y0 - 0.145, 0.165), P(u1 + 0.17, y0 - 0.145, 0.165),
                P(u1 + 0.17, y0 - 0.075, 0.165), P(u0 - 0.17, y0 - 0.075, 0.165), trim_mat, nw)
    # 5) inner frame mullion just inside recess plane (full/casement styles)
    if style in ("casement", "full"):
        _add_quad_w(sc, P(uc - 0.035, y0 + 0.01, -rec + 0.050), P(uc + 0.035, y0 + 0.01, -rec + 0.050),
                    P(uc + 0.035, y1 - 0.01, -rec + 0.050), P(uc - 0.035, y1 - 0.01, -rec + 0.050), frame_mat, nw)


def _window(sc, fr, uc, y0, ww, wh, frame_mat="WhiteFrameDE", style="simple"):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    nw = (nx, 0.0, nz)

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y1 = y0 + wh
    _add_quad_w(sc, P(u0 - 0.09, y0 - 0.08, 0.022), P(u1 + 0.09, y0 - 0.08, 0.022),
                P(u1 + 0.09, y1 + 0.09, 0.022), P(u0 - 0.09, y1 + 0.09, 0.022), frame_mat, nw)
    _add_quad_w(sc, P(u0, y0, 0.040), P(u1, y0, 0.040),
                P(u1, y1, 0.040), P(u0, y1, 0.040), "THA7WindowAtlasDE", nw, uv_rect=(0.05, 0.05, 0.45, 0.95))
    if style == "min":
        return
    _add_quad_w(sc, P(u0 - 0.11, y0 - 0.075, 0.022), P(u1 + 0.11, y0 - 0.075, 0.022),
                P(u1 + 0.11, y0 - 0.075, 0.115), P(u0 - 0.11, y0 - 0.075, 0.115), frame_mat, (0, 1, 0))
    if style in ("casement", "full"):
        um = uc
        _add_quad_w(sc, P(um - 0.028, y0, 0.052), P(um + 0.028, y0, 0.052),
                    P(um + 0.028, y1, 0.052), P(um - 0.028, y1, 0.052), frame_mat, nw)


def _door(sc, fr, uc, y_base, w=1.1, h=2.15, trim_mat="SandstoneTrimDE", door_mat="plinth_dark_de", canopy=True):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    nw = (nx, 0.0, nz)

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    u0, u1 = uc - w * 0.5, uc + w * 0.5
    y0, y1 = y_base + 0.03, y_base + h
    _add_quad_w(sc, P(u0 - 0.16, y0 - 0.02, 0.024), P(u1 + 0.16, y0 - 0.02, 0.024),
                P(u1 + 0.16, y1 + 0.20, 0.024), P(u0 - 0.16, y1 + 0.20, 0.024), trim_mat, nw)
    _add_quad_w(sc, P(u0, y0, 0.042), P(u1, y0, 0.042), P(u1, y1, 0.042), P(u0, y1, 0.042), door_mat, nw)
    # glass slit in door
    _add_quad_w(sc, P(uc - 0.22, y0 + 0.95, 0.050), P(uc + 0.22, y0 + 0.95, 0.050),
                P(uc + 0.22, y1 - 0.28, 0.050), P(uc - 0.22, y1 - 0.28, 0.050), "THA7WindowAtlasDE", nw,
                uv_rect=(0.05, 0.05, 0.45, 0.95))
    # step slab + canopy only when 0.55 m outward is clear of GM_ASPHALT
    def _out_clear(dd):
        for uu in (u0 - 0.25, uc, u1 + 0.25):
            q = P(uu, y_base, dd)
            if FSB.has_asphalt_pad(q[0], q[2], pad=0.06):
                return False
        return True
    if _out_clear(0.50):
        _add_quad_w(sc, P(u0 - 0.22, y_base + 0.015, 0.02), P(u1 + 0.22, y_base + 0.015, 0.02),
                    P(u1 + 0.22, y_base + 0.015, 0.48), P(u0 - 0.22, y_base + 0.015, 0.48), "granite_de", (0, 1, 0))
        _add_quad_w(sc, P(u0 - 0.22, y_base - 0.12, 0.48), P(u1 + 0.22, y_base - 0.12, 0.48),
                    P(u1 + 0.22, y_base + 0.015, 0.48), P(u0 - 0.22, y_base + 0.015, 0.48), "granite_de", nw)
        if canopy:
            yc = y1 + 0.16
            _add_quad_w(sc, P(u0 - 0.30, yc, 0.0), P(u1 + 0.30, yc, 0.0),
                        P(u1 + 0.30, yc, 0.44), P(u0 - 0.30, yc, 0.44), "plinth_dark_de", (0, 1, 0))
            _add_quad_w(sc, P(u0 - 0.30, yc - 0.08, 0.44), P(u1 + 0.30, yc - 0.08, 0.44),
                        P(u1 + 0.30, yc, 0.44), P(u0 - 0.30, yc, 0.44), "plinth_dark_de", nw)
            _add_quad_w(sc, P(u0 - 0.30, yc - 0.08, 0.0), P(u1 + 0.30, yc - 0.08, 0.0),
                        P(u1 + 0.30, yc - 0.08, 0.44), P(u0 - 0.30, yc - 0.08, 0.44), "plinth_dark_de", (0, -1, 0))


def _corner_shopfront(sc, fr, sign_key, y_base, gh, aw_mat=None, margin=0.9, frame_mat="DarkMetalFrameDE", deep=False):
    """Cycle 4 shopfront: base shopfront plus a projecting blade sign and deep top fascia
    band so corner commercial buildings read from both approach directions."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr["L"]
    _shopfront(sc, fr, sign_key, y_base, gh, aw_mat=aw_mat, margin=margin, frame_mat=frame_mat, deep=deep)
    u1 = L - margin
    w = u1 - margin
    if w < 2.4:
        return
    # projecting blade sign at the leading corner (perpendicular to facade)
    if sign_key:
        smat, suv = _sign_mat_uv(sign_key)
        cy = y_base + gh - 0.55
        bz = margin + 0.32
        # bracket + double-sided blade
        add_obox_w(sc, p0x + ux * bz + nx * 0.42, cy, p0z + uz * bz + nz * 0.42,
                   0.70, 0.05, 0.42, math.atan2(uz, ux), "DarkMetalFrameDE")
        _add_quad_w(sc, (p0x + ux * bz + nx * 0.72, cy - 0.18, p0z + uz * bz + nz * 0.72),
                    (p0x + ux * bz + nx * 0.12, cy - 0.18, p0z + uz * bz + nz * 0.12),
                    (p0x + ux * bz + nx * 0.12, cy + 0.18, p0z + uz * bz + nz * 0.12),
                    (p0x + ux * bz + nx * 0.72, cy + 0.18, p0z + uz * bz + nz * 0.72),
                    smat, (-uz, 0.0, ux), uv_rect=suv)
        _add_quad_w(sc, (p0x + ux * bz + nx * 0.12, cy - 0.18, p0z + uz * bz + nz * 0.12),
                    (p0x + ux * bz + nx * 0.72, cy - 0.18, p0z + uz * bz + nz * 0.72),
                    (p0x + ux * bz + nx * 0.72, cy + 0.18, p0z + uz * bz + nz * 0.72),
                    (p0x + ux * bz + nx * 0.12, cy + 0.18, p0z + uz * bz + nz * 0.12),
                    smat, (uz, 0.0, -ux), uv_rect=suv)


def _shopfront(sc, fr, sign_key, y_base, gh, aw_mat=None, margin=0.9, frame_mat="DarkMetalFrameDE", deep=False):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    nw = (nx, 0.0, nz)

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    u0, u1 = margin, fr["L"] - margin
    if u1 - u0 < 2.2:
        return
    w = u1 - u0
    glass_b = y_base + 0.55
    glass_h = min(2.30, max(1.15, gh - 1.41))
    glass_t = glass_b + glass_h
    trans_t = glass_t + 0.10
    sign_top = y_base + gh - 0.06
    sign_h = min(0.62, max(0.32, sign_top - trans_t - 0.14))
    sign_bot = sign_top - sign_h
    # dark fascia backing
    _add_quad_w(sc, P(u0 - 0.08, y_base + 0.02, 0.018), P(u1 + 0.08, y_base + 0.02, 0.018),
                P(u1 + 0.08, sign_top + 0.04, 0.018), P(u0 - 0.08, sign_top + 0.04, 0.018), "plinth_dark_de", nw)
    # stall riser
    _add_quad_w(sc, P(u0, y_base + 0.04, 0.034), P(u1, y_base + 0.04, 0.034),
                P(u1, glass_b, 0.034), P(u0, glass_b, 0.034), "plinth_dark_de", nw)
    # glass
    _add_quad_w(sc, P(u0, glass_b, 0.040), P(u1, glass_b, 0.040),
                P(u1, glass_t, 0.040), P(u0, glass_t, 0.040), "THA7WindowAtlasDE", nw,
                uv_rect=(0.05, 0.05, 0.45, 0.95))
    # transom bar
    _add_quad_w(sc, P(u0, glass_t, 0.060), P(u1, glass_t, 0.060),
                P(u1, trans_t, 0.060), P(u0, trans_t, 0.060), frame_mat, nw)
    # mullions
    nm = max(2, min(5, int(round(w / 2.4))))
    for k in range(1, nm):
        um = u0 + w * k / nm
        _add_quad_w(sc, P(um - 0.035, glass_b, 0.058), P(um + 0.035, glass_b, 0.058),
                    P(um + 0.035, glass_t, 0.058), P(um - 0.035, glass_t, 0.058), frame_mat, nw)
    # sign fascia (texture)
    if sign_key:
        smat, suv = _sign_mat_uv(sign_key)
        _add_quad_w(sc, P(u0 + 0.05, sign_bot, 0.060), P(u1 - 0.05, sign_bot, 0.060),
                    P(u1 - 0.05, sign_top, 0.060), P(u0 + 0.05, sign_top, 0.060), smat, nw, uv_rect=suv)
    # Cycle 8: deep recessed entrance portal (stone jambs + lintel + recessed door slab +
    # threshold step) on key / centre-block shopfronts for real ground-floor depth
    if deep and w >= 3.0 and (glass_t - (y_base + 0.05)) >= 1.65:
        # Cycle 9: double-width / twin recessed portals on longer shopfronts (Tischbeinstraße)
        dw = 1.08
        yb = y_base + 0.05
        yt = glass_t - 0.03
        r_d = -0.14
        n_port = 2 if w >= 6.8 else 1
        if n_port == 2:
            u_fracs = (0.28, 0.72)
        else:
            u_fracs = (0.24 if (int(round(w * 10)) % 2 == 0) else 0.76,)
        for uf in u_fracs:
            ud = u0 + w * uf
            du0, du1 = ud - dw * 0.5, ud + dw * 0.5
            # stone portal surround (2 jambs + lintel, 0.085 proud)
            _add_quad_w(sc, P(du0 - 0.15, yb, 0.085), P(du0, yb, 0.085), P(du0, yt + 0.15, 0.085), P(du0 - 0.15, yt + 0.15, 0.085), "SandstoneTrimDE", nw)
            _add_quad_w(sc, P(du1, yb, 0.085), P(du1 + 0.15, yb, 0.085), P(du1 + 0.15, yt + 0.15, 0.085), P(du1, yt + 0.15, 0.085), "SandstoneTrimDE", nw)
            _add_quad_w(sc, P(du0 - 0.15, yt, 0.085), P(du1 + 0.15, yt, 0.085), P(du1 + 0.15, yt + 0.15, 0.085), P(du0 - 0.15, yt + 0.15, 0.085), "SandstoneTrimDE", nw)
            # recessed jambs + soffit + door slab
            _add_quad_w(sc, P(du0, yb, 0.02), P(du0, yb, r_d), P(du0, yt, r_d), P(du0, yt, 0.02), "plinth_dark_de", (ux, 0.0, uz))
            _add_quad_w(sc, P(du1, yb, r_d), P(du1, yb, 0.02), P(du1, yt, 0.02), P(du1, yt, r_d), "plinth_dark_de", (-ux, 0.0, -uz))
            _add_quad_w(sc, P(du0, yt, 0.02), P(du0, yt, r_d), P(du1, yt, r_d), P(du1, yt, 0.02), "plinth_dark_de", (0.0, -1.0, 0.0))
            # Cycle 11: contrasting door leaf + sidelight panes + brass kickplate/handle for readability
            door_pool = ("ShopDoorTealDE", "ShopDoorWoodDE", "ShopDoorBurgundyDE")
            door_mat = door_pool[(int(round(ud * 10.0)) + int(round(w * 7.0))) % 3]
            _add_quad_w(sc, P(du0 + 0.05, yb + 0.02, r_d + 0.01), P(du1 - 0.05, yb + 0.02, r_d + 0.01),
                        P(du1 - 0.05, yt - 0.03, r_d + 0.01), P(du0 + 0.05, yt - 0.03, r_d + 0.01), door_mat, nw)
            # flanking sidelight glazing strips (left & right of door leaf)
            sl_w = 0.16
            if dw >= 1.16:
                _add_quad_w(sc, P(du0 + 0.02, yb + 0.04, r_d + 0.015), P(du0 + 0.02 + sl_w, yb + 0.04, r_d + 0.015),
                            P(du0 + 0.02 + sl_w, yt - 0.04, r_d + 0.015), P(du0 + 0.02, yt - 0.04, r_d + 0.015),
                            "THA7WindowAtlasDE", nw, uv_rect=(0.05, 0.05, 0.45, 0.95))
                _add_quad_w(sc, P(du1 - 0.02 - sl_w, yb + 0.04, r_d + 0.015), P(du1 - 0.02, yb + 0.04, r_d + 0.015),
                            P(du1 - 0.02, yt - 0.04, r_d + 0.015), P(du1 - 0.02 - sl_w, yt - 0.04, r_d + 0.015),
                            "THA7WindowAtlasDE", nw, uv_rect=(0.05, 0.05, 0.45, 0.95))
            # brass kickplate + vertical pull handle
            _add_quad_w(sc, P(du0 + 0.12, yb + 0.05, r_d + 0.03), P(du1 - 0.12, yb + 0.05, r_d + 0.03),
                        P(du1 - 0.12, yb + 0.30, r_d + 0.03), P(du0 + 0.12, yb + 0.30, r_d + 0.03), "BrassStolpersteinDE", nw)
            _add_quad_w(sc, P(ud - 0.03, yb + 0.92, r_d + 0.035), P(ud + 0.03, yb + 0.92, r_d + 0.035),
                        P(ud + 0.03, yb + 1.36, r_d + 0.035), P(ud - 0.03, yb + 1.36, r_d + 0.035), "BrassStolpersteinDE", nw)
            _add_quad_w(sc, P(ud - 0.035, yb + 0.02, r_d + 0.065), P(ud + 0.035, yb + 0.02, r_d + 0.065), P(ud + 0.035, yt - 0.03, r_d + 0.065), P(ud - 0.035, yt - 0.03, r_d + 0.065), "SandstoneTrimDE", nw)
            # threshold step slab (top + front riser)
            _add_quad_w(sc, P(du0 - 0.12, yb + 0.01, 0.02), P(du1 + 0.12, yb + 0.01, 0.02), P(du1 + 0.12, yb + 0.01, 0.26), P(du0 - 0.12, yb + 0.01, 0.26), "ConcreteLightDE", (0.0, 1.0, 0.0))
            _add_quad_w(sc, P(du0 - 0.12, y_base + 0.005, 0.26), P(du1 + 0.12, y_base + 0.005, 0.26), P(du1 + 0.12, yb + 0.01, 0.26), P(du0 - 0.12, yb + 0.01, 0.26), "ConcreteLightDE", nw)
    # awning only if clear of asphalt at front edge (try deep, then shallower projection)
    if aw_mat:
        ad = 0.0
        for cand_d in (0.98, 0.78, 0.62):
            ok = True
            for fr_u in (0.12, 0.5, 0.88):
                q = P(u0 + w * fr_u, glass_t + 0.05, cand_d + 0.02)
                if FSB.has_asphalt_pad(q[0], q[2], pad=0.08):
                    ok = False
                    break
            if ok:
                ad = cand_d
                break
        if ad > 0.0:
            ya = glass_t + 0.06
            yb = ya - 0.30 * (ad / 0.98)
            _add_quad_w(sc, P(u0, ya, 0.05), P(u1, ya, 0.05), P(u1, yb, ad), P(u0, yb, ad), aw_mat, (nx, 0.6, nz))
            _add_quad_w(sc, P(u0, ya - 0.02 - 0.16, ad), P(u1, ya - 0.02 - 0.16, ad),
                        P(u1, yb, ad), P(u0, yb, ad), aw_mat, nw)
            _add_quad_w(sc, P(u0, ya, 0.05), P(u1, ya, 0.05), P(u1, yb, ad), P(u0, yb, ad), aw_mat, (0, -1, 0))


# Cycle 10: landmark junction corner double-oriel (Tischbeinstraße 36 BÄCKEREI corner)
DOUBLE_ORIEL_IDS = {"way/193464608"}

# Cycle 8: bespoke secondary-street corner oriel / projecting bay window accents
ORIEL_IDS = {
    "way/251624810", "way/162154491", "way/160441630", "way/203251504",
    "way/193997786", "way/106736415", "way/106736416", "way/191125663",
    "way/191125662", "way/191125661", "way/160435242", "way/160435837",
    "way/197654247", "way/194225572", "way/139717156", "Building_DEHE06180000xnTE",
    "way/251456480", "way/191141530", "way/191141548", "Building_DEHE06180000xd3n",
    "Building_DEHE06180000xnSa",
    # Cycle 9: oriels on more non-ORIEL blocks & central Tischbein/Philosophenweg houses
    "way/160434550", "Building_DEHE06180000tmWh", "Building_DEHE06180000tmUK",
    "way/193997774", "way/160435836", "way/159592358", "way/197654228", "way/197654246",
    "way/182259183", "way/182259199", "way/250821877", "Building_DEHE06180000xnPL",
    "way/160435592", "way/193997777", "way/193997806", "way/139717362",
    "way/191141535", "way/191141538", "way/160434553", "way/250578145",
    "way/193464611", "way/193464607", "way/1223294950", "way/160475974",
    # Cycle 11: more narrow Tischbeinstraße / Philosophenweg fronts (with depth fallback)
    "way/203251503", "way/160434891", "way/160441619", "way/203251502",
    "way/191125660", "way/191125671", "way/191125664", "way/191125670",
    "way/193464605", "way/193464609", "way/193464617", "way/193464602",
}


# Cycle 12: landmark corner 3-face curved/chamfered stone oriel turrets (heavier stone profile,
# 5 canted segments in plan, 3 glazed front facets + corbel base + stone cornice + slate cap)
TURRET_IDS = {"way/193464608", "way/160441630", "way/160434891", "way/160475974"}
# Cycle 13: stone portico entrance landmarks (2 columns, entablature, pediment, recessed door)
PORTICO_IDS = {"way/193464615", "Building_DEHE06180001aGCw"}


def _oriel_turret(sc, fr, uc, y0, y1, bw, depth, wall_mat, trim_mat="SandstoneTrimDE", roof_mat="roof_slate_de"):
    """Cycle 12: 3-face chamfered/curved stone oriel turret with 5-segment plan, corbel base,
    stone cornice, faceted slate cap and THA7 panes on the 3 front facets. Returns True if placed."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr["L"]

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # 5-segment half-octagon plan (u, d) relative to turret centre (0) & wall (d=0), bw x depth
    base_plan = [
        (-bw * 0.50, 0.04),
        (-bw * 0.44, depth * 0.78),
        (-bw * 0.19, depth + 0.08),
        (bw * 0.19, depth + 0.08),
        (bw * 0.44, depth * 0.78),
        (bw * 0.50, 0.04),
    ]
    placed = False
    for _d_try in (depth, 0.42, 0.30):
        for _u_try in (uc, L * 0.30, L * 0.70, uc - 1.1, uc + 1.1):
            if not (0.95 + bw * 0.5 <= _u_try <= L - 0.95 - bw * 0.5):
                continue
            plan = [(_u_try + pu, pd * (_d_try / depth)) for (pu, pd) in base_plan]
            chk = [P(u, 0.0, d) for (u, d) in plan[1:]] + [P(plan[2][0], 0.0, plan[2][1]), P(plan[3][0], 0.0, plan[3][1])]
            if _grid_clear_world([(q[0], q[2]) for q in chk], margin=0.06, pad=0.06):
                placed = True
                break
        if placed:
            break
    if not placed:
        return False

    def PL(idx, y, shrink=1.0, out=0.0):
        u, d = plan[idx]
        du = u - uc
        return P(uc + du * shrink, y, max(0.0, d * shrink) + out)

    # wall body: 5 canted segments (A-B, B-C, C-D, D-E, E-F)
    for k in range(5):
        a = PL(k, y0); b = PL(k + 1, y0); c = PL(k + 1, y1); d_ = PL(k, y1)
        ua, da = plan[k]; ub, db = plan[k + 1]
        e_u = ub - ua; e_d = db - da
        nrm_w = (ux * (-e_d) + nx * e_u, 0.0, uz * (-e_d) + nz * e_u)
        _add_quad_w(sc, a, b, c, d_, wall_mat, nrm_w)
    # corbel base (sloped underside ring from wall yc to outer y0) + closing bottom fan
    yc = y0 - 0.58
    for k in range(5):
        _add_quad_w(sc, PL(k, yc, shrink=0.55), PL(k, y0), PL(k + 1, y0), PL(k + 1, yc, shrink=0.55), trim_mat, (0.0, -1.0, 0.0))
    # stone cornice ring (top sloped outward + eaves fascia)
    for k in range(5):
        _add_quad_w(sc, PL(k, y1, out=0.02), PL(k + 1, y1, out=0.02), PL(k + 1, y1 + 0.16, out=0.14), PL(k, y1 + 0.16, out=0.14), trim_mat, (0.0, 1.0, 0.0))
        _add_quad_w(sc, PL(k, y1, out=0.02), PL(k + 1, y1, out=0.02), PL(k + 1, y1 - 0.10, out=0.02), PL(k, y1 - 0.10, out=0.02), trim_mat, (0.0, -1.0, 0.0))
        _add_quad_w(sc, PL(k, y1 + 0.16, out=0.14), PL(k + 1, y1 + 0.16, out=0.14), PL(k + 1, y1, out=0.14), PL(k, y1, out=0.14), trim_mat, (0.0, 0.0, 1.0))
    # faceted slate cap (apex above centre) + inner cornice ceiling
    apex = P(uc, y1 + 0.16 + 0.78, min(depth * 0.72, (plan[2][1] + plan[3][1]) * 0.5 * 0.80))
    for k in range(5):
        _add_tri_w(sc, PL(k, y1 + 0.16, out=0.14), PL(k + 1, y1 + 0.16, out=0.14), apex, roof_mat, (0.0, 1.0, 0.0))
    _add_quad_w(sc, PL(0, y1 + 0.16, out=0.14), PL(1, y1 + 0.16, out=0.14), PL(4, y1 + 0.16, out=0.14), PL(5, y1 + 0.16, out=0.14), trim_mat, (0.0, 1.0, 0.0))
    # front facets B-C (idx1-2), C-D (idx2-3), D-E (idx3-4) get framed THA7 panes
    nrow = 2 if (y1 - y0) > 3.5 else 1
    for fac_k in (1, 2, 3):
        ua, da = plan[fac_k]; ub, db = plan[fac_k + 1]
        fu = (ub - ua); fd = (db - da)
        flen = math.hypot(fu, fd)
        if flen < 0.55:
            continue
        tu, td = fu / flen, fd / flen
        # outward normal in wall frame
        nu_f = td; nd_f = -tu
        if nd_f < 0:
            nu_f, nd_f = -nu_f, -nd_f
        for r_i in range(nrow):
            ya = y0 + (y1 - y0) * (r_i + 0.14) / nrow
            yb = y0 + (y1 - y0) * (r_i + 0.86) / nrow
            m0 = 0.10; m1 = flen - 0.10
            p_a = (ua + tu * m0 + nu_f * 0.035, da + td * m0 + nd_f * 0.035)
            p_b = (ua + tu * m1 + nu_f * 0.035, da + td * m1 + nd_f * 0.035)
            _add_quad_w(sc, P(p_a[0], ya, p_a[1]), P(p_b[0], ya, p_b[1]), P(p_b[0], yb, p_b[1]), P(p_a[0], yb, p_a[1]),
                        "THA7WindowAtlasDE", (ux * nu_f + nx * nd_f, 0.0, uz * nu_f + nz * nd_f), uv_rect=(0.05, 0.05, 0.45, 0.95))
            # horizontal white transom bar across pane
            mid_y = (ya + yb) * 0.5
            _add_quad_w(sc, P(p_a[0], mid_y - 0.035, p_a[1] + nd_f * 0.012), P(p_b[0], mid_y - 0.035, p_b[1] + nd_f * 0.012),
                        P(p_b[0], mid_y + 0.035, p_b[1] + nd_f * 0.012), P(p_a[0], mid_y + 0.035, p_a[1] + nd_f * 0.012),
                        "WhiteFrameDE", (ux * nu_f + nx * nd_f, 0.0, uz * nu_f + nz * nd_f))
    return True


def _street_facing_face(sc, faces):
    """Return index of the facade whose outward normal faces the nearest GM_ASPHALT street."""
    cx = sum(f["p0"][0] for f in faces) / max(1, len(faces))
    cz = sum(f["p0"][1] for f in faces) / max(1, len(faces))
    best = None
    for rad in (3.5, 6.0, 9.0, 13.0, 18.0, 24.0, 32.0):
        for k in range(36):
            ang = math.tau * k / 36.0
            px = cx + math.cos(ang) * rad
            pz = cz + math.sin(ang) * rad
            if FSB.has_asphalt_pad(px, pz, pad=0.0):
                if best is None or rad < best[0]:
                    best = (rad, px, pz)
        if best is not None:
            break
    if best is None:
        return 0
    dx, dz = best[1] - cx, best[2] - cz
    dl = math.hypot(dx, dz) or 1.0
    dx /= dl; dz /= dl
    return max(range(len(faces)), key=lambda i: faces[i]["nx"] * dx + faces[i]["nz"] * dz)


def _hero_cornice(sc, bh, faces, overhang=0.26, h=0.36, dentil=True, mat="ConcreteLightDE", dentil_mat="SandstoneTrimDE"):
    """Cycle 14: classical projecting dentil cornice around hero building eave (fascia + soffit
    + top drip + evenly spaced dentil brackets)."""
    yt = bh.eave_y
    for fr in faces:
        L = fr["L"]
        if L < 3.5:
            continue
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]

        def CP(u, y, d):
            return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

        y0 = yt - h
        # fascia front + soffit underside + top drip lip
        _add_quad_w(sc, CP(0.0, y0, overhang), CP(L, y0, overhang), CP(L, yt, overhang), CP(0.0, yt, overhang), mat, (nx, 0.0, nz))
        _add_quad_w(sc, CP(0.0, y0, 0.0), CP(L, y0, 0.0), CP(L, y0, overhang), CP(0.0, y0, overhang), mat, (0.0, -1.0, 0.0))
        _add_quad_w(sc, CP(0.0, yt, overhang), CP(L, yt, overhang), CP(L, yt + 0.10, overhang - 0.03), CP(0.0, yt + 0.10, overhang - 0.03), mat, (0.0, 1.0, 0.0))
        # upper crown band
        _add_quad_w(sc, CP(0.0, yt, overhang + 0.12), CP(L, yt, overhang + 0.12), CP(L, yt + 0.16, overhang + 0.08), CP(0.0, yt + 0.16, overhang + 0.08), mat, (nx, 0.0, nz))
        _add_quad_w(sc, CP(0.0, yt, overhang), CP(L, yt, overhang), CP(L, yt, overhang + 0.12), CP(0.0, yt, overhang + 0.12), mat, (0.0, -1.0, 0.0))
        if dentil:
            n_d = max(2, int(L / 1.15))
            for k in range(n_d):
                uk = (k + 0.5) * L / n_d
                d0, d1 = overhang - 0.02, overhang + 0.10
                yb0, yb1 = y0 + 0.02, y0 + h * 0.52
                for du in (-0.11, 0.11):
                    _add_quad_w(sc, CP(uk + du, yb0, d0), CP(uk + du, yb0, d1), CP(uk + du, yb1, d1), CP(uk + du, yb1, d0), dentil_mat,
                                (-ux * (1 if du > 0 else -1), 0.0, -uz * (1 if du > 0 else -1)))
                _add_quad_w(sc, CP(uk - 0.11, yb0, d1), CP(uk + 0.11, yb0, d1), CP(uk + 0.11, yb1, d1), CP(uk - 0.11, yb1, d1), dentil_mat, (nx, 0.0, nz))
                _add_quad_w(sc, CP(uk - 0.11, yb1, d0), CP(uk + 0.11, yb1, d0), CP(uk + 0.11, yb1, d1), CP(uk - 0.11, yb1, d1), dentil_mat, (0.0, 1.0, 0.0))


def _hero_mansard_cap(sc, bh, faces, inset=1.05, h=1.85, wall_mat="SpandrelPanelDE", roof_mat="roof_slate_de", trim_mat="ConcreteLightDE"):
    """Cycle 14: setback attic/manzard penthouse level + overhanging slate cap on flat-roof heroes."""
    # derive inset rectangle from footprint centroid scaled corners
    pts = []
    for fr in faces:
        pts.append((fr["p0"][0], fr["p0"][1]))
    # unique corners
    corners = []
    for q in pts:
        if not any(math.hypot(q[0] - c[0], q[1] - c[1]) < 0.1 for c in corners):
            corners.append(q)
    if len(corners) != 4:
        return False
    cx = sum(c[0] for c in corners) / 4.0
    cz = sum(c[1] for c in corners) / 4.0
    inner = []
    for (px, pz) in corners:
        vx, vz = px - cx, pz - cz
        l = math.hypot(vx, vz) or 1.0
        sc_f = max(0.35, (l - inset) / l)
        inner.append((cx + vx * sc_f, cz + vz * sc_f))
    y0 = bh.eave_y + 0.16
    y1 = y0 + h
    # walls
    for k in range(4):
        a = inner[k]; b = inner[(k + 1) % 4]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 1.5:
            continue
        nx, nz = dz / L, -dx / L
        # make outward
        mx, mz = (a[0] + b[0]) * 0.5 - cx, (a[1] + b[1]) * 0.5 - cz
        if nx * mx + nz * mz < 0:
            nx, nz = -nx, -nz
        _add_quad_w(sc, (a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1]), wall_mat, (nx, 0.0, nz))
        # overhanging cornice cap
        ov = 0.30
        a2 = (a[0] + nx * ov, a[1] + nz * ov); b2 = (b[0] + nx * ov, b[1] + nz * ov)
        _add_quad_w(sc, (a2[0], y1, a2[1]), (b2[0], y1, b2[1]), (b2[0], y1 + 0.20, b2[1]), (a2[0], y1 + 0.20, a2[1]), trim_mat, (nx, 0.0, nz))
        _add_quad_w(sc, (a[0], y1, a[1]), (b[0], y1, b[1]), (b2[0], y1, b2[1]), (a2[0], y1, a2[1]), trim_mat, (0.0, -1.0, 0.0))
    # flat slate roof cap (quad)
    _add_quad_w(sc, (inner[0][0], y1 + 0.20, inner[0][1]), (inner[1][0], y1 + 0.20, inner[1][1]),
                (inner[2][0], y1 + 0.20, inner[2][1]), (inner[3][0], y1 + 0.20, inner[3][1]), roof_mat, (0.0, 1.0, 0.0))
    return True


def _stone_portico(sc, fr, uc, y_base, gh, trim_mat="SandstoneTrimDE", square_piers=False, lobby_glazing=False):
    """Cycle 13/17: neoclassical stone entrance portico: 2 columns/piers, full entablature,
    triangular pediment, recessed dark doorway and threshold steps. Cycle 17 square_piers uses
    fluted square stone piers with dark flute grooves + pediment medallion; lobby_glazing adds
    a full THA7 glazed entrance lobby behind the piers. Returns True if placed."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr["L"]

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    pw = 2.35
    pd = 1.05
    placed = False
    for _u_try in (uc, L * 0.5, L * 0.30, L * 0.70):
        if _u_try - pw * 0.5 < 0.7 or _u_try + pw * 0.5 > L - 0.7:
            continue
        qs = [P(_u_try - pw * 0.5, 0.0, pd), P(_u_try + pw * 0.5, 0.0, pd), P(_u_try, 0.0, pd)]
        if _grid_clear_world([(q[0], q[2]) for q in qs], margin=0.08, pad=0.08):
            placed = True
            break
    if not placed:
        return False
    uc = _u_try
    u0, u1 = uc - pw * 0.5, uc + pw * 0.5
    yb = y_base + 0.25
    yt = y_base + min(3.35, max(2.85, gh - 0.25))
    # 3-step stylobate (top slabs + front risers)
    for k_s in range(3):
        d_out = pd + 0.30 - k_s * 0.10
        yk = y_base + 0.08 + k_s * 0.085
        ua, ub = u0 - 0.18 + k_s * 0.05, u1 + 0.18 - k_s * 0.05
        _add_quad_w(sc, P(ua, yk, 0.02), P(ub, yk, 0.02), P(ub, yk, d_out), P(ua, yk, d_out), "ConcreteLightDE", (0.0, 1.0, 0.0))
        _add_quad_w(sc, P(ua, yk - 0.09, d_out), P(ub, yk - 0.09, d_out), P(ub, yk, d_out), P(ua, yk, d_out), trim_mat, (nx, 0.0, nz))
    # 2 stone columns/piers + square plinths + capitals
    for su in (u0 + 0.26, u1 - 0.26):
        _pcol = P(su, 0.0, pd - 0.28)
        cx_c, cz_c = _pcol[0], _pcol[2]
        if square_piers:
            # square fluted pier: shaft + 3 dark recessed flute grooves on front face + stepped base/cap
            add_box_w(sc, cx_c - 0.23, cx_c + 0.23, yb - 0.05, yt - 0.32, cz_c - 0.23, cz_c + 0.23, trim_mat)
            for _fl in (-0.13, 0.0, 0.13):
                _fa = P(su + _fl - 0.028, yb + 0.20, pd - 0.28 + 0.235)
                _fb = P(su + _fl + 0.028, yb + 0.20, pd - 0.28 + 0.235)
                _add_quad_w(sc, (_fa[0], yb + 0.20, _fa[2]), (_fb[0], yb + 0.20, _fb[2]),
                            (_fb[0], yt - 0.46, _fb[2]), (_fa[0], yt - 0.46, _fa[2]),
                            "plinth_dark_de", (nx, 0.0, nz))
            add_box_w(sc, cx_c - 0.31, cx_c + 0.31, yb - 0.05, yb + 0.20, cz_c - 0.31, cz_c + 0.31, trim_mat)
            add_box_w(sc, cx_c - 0.29, cx_c + 0.29, yt - 0.40, yt - 0.18, cz_c - 0.29, cz_c + 0.29, trim_mat)
            add_box_w(sc, cx_c - 0.34, cx_c + 0.34, yt - 0.18, yt - 0.04, cz_c - 0.34, cz_c + 0.34, trim_mat)
        else:
            add_cyl_w(sc, cx_c, cz_c, yb - 0.05, yt - 0.32, 0.19, trim_mat, segs=8, cap_top=True)
            add_box_w(sc, cx_c - 0.27, cx_c + 0.27, yb - 0.05, yb + 0.16, cz_c - 0.27, cz_c + 0.27, trim_mat)
            add_box_w(sc, cx_c - 0.25, cx_c + 0.25, yt - 0.34, yt - 0.16, cz_c - 0.25, cz_c + 0.25, trim_mat)
    # stone entablature beam spanning columns
    _ea = P(u0, 0.0, pd - 0.28); _eb = P(u1, 0.0, pd - 0.28)
    add_obox_w(sc, (_ea[0] + _eb[0]) * 0.5, yt - 0.14,
               (_ea[2] + _eb[2]) * 0.5,
               pw + 0.34, 0.62, 0.26, math.atan2(-uz, ux), trim_mat, skip_bottom=True)
    # triangular pediment (front gable face + sloped cheeks + underside)
    yp = yt + 0.62
    apex_y = yp + 0.62
    pm = 0.10
    _add_tri_w(sc, P(u0 - pm, yp, pd + 0.04), P(u1 + pm, yp, pd + 0.04), P(uc, apex_y, pd + 0.04), trim_mat, (nx, 0.0, nz))
    _add_tri_w(sc, P(u0 - pm, yp, 0.04), P(uc, apex_y, 0.04), P(uc, apex_y, pd + 0.04), trim_mat, (-ux * 0.6 + nx * 0.6, 0.3, -uz * 0.6 + nz * 0.6))
    _add_tri_w(sc, P(u1 + pm, yp, 0.04), P(u1 + pm, yp, pd + 0.04), P(uc, apex_y, pd + 0.04), trim_mat, (ux * 0.6 + nx * 0.6, 0.3, uz * 0.6 + nz * 0.6))
    _add_quad_w(sc, P(u0 - pm, yp, pd + 0.04), P(u1 + pm, yp, pd + 0.04), P(u1 + pm, yp, pd - 0.62), P(u0 - pm, yp, pd - 0.62), trim_mat, (0.0, -1.0, 0.0))
    # pediment tympanum medallion relief (square pier variant)
    if square_piers:
        _med = P(uc, yp + 0.24, pd + 0.055)
        add_disc_wall(sc, fr, uc, yp + 0.24, 0.17, trim_mat, segs=10, d=pd + 0.055)
        _med2 = P(uc, yp + 0.24, pd + 0.070)
        add_disc_wall(sc, fr, uc, yp + 0.24, 0.085, "BrassStolpersteinDE", segs=8, d=pd + 0.070)
    # glazed entrance lobby behind piers (full-height THA7 panes + white mullions)
    if lobby_glazing:
        _lu0, _lu1 = u0 + 0.14, u1 - 0.14
        _ly0, _ly1 = yb + 0.02, yt - 0.10
        _add_quad_w(sc, P(_lu0, _ly0, 0.045), P(_lu1, _ly0, 0.045), P(_lu1, _ly1, 0.045), P(_lu0, _ly1, 0.045),
                    "THA7WindowAtlasDE", (nx, 0.0, nz), uv_rect=(0.05, 0.05, 0.45, 0.95))
        for _mf in (0.25, 0.5, 0.75):
            _um = _lu0 + (_lu1 - _lu0) * _mf
            _add_quad_w(sc, P(_um - 0.035, _ly0, 0.058), P(_um + 0.035, _ly0, 0.058),
                        P(_um + 0.035, _ly1, 0.058), P(_um - 0.035, _ly1, 0.058), "WhiteFrameDE", (nx, 0.0, nz))
        _add_quad_w(sc, P(_lu0, _ly0 + 2.25, 0.058), P(_lu1, _ly0 + 2.25, 0.058),
                    P(_lu1, _ly0 + 2.32, 0.058), P(_lu0, _ly0 + 2.32, 0.058), "WhiteFrameDE", (nx, 0.0, nz))
        _add_quad_w(sc, P(_lu0 - 0.08, _ly0, 0.05), P(_lu0, _ly0, 0.05), P(_lu0, _ly1, 0.05), P(_lu0 - 0.08, _ly1, 0.05), trim_mat, (nx, 0.0, nz))
        _add_quad_w(sc, P(_lu1, _ly0, 0.05), P(_lu1 + 0.08, _ly0, 0.05), P(_lu1 + 0.08, _ly1, 0.05), P(_lu1, _ly1, 0.05), trim_mat, (nx, 0.0, nz))
    # recessed doorway slab behind columns + surround
    dw = 1.15
    _add_quad_w(sc, P(uc - dw * 0.5 - 0.14, yb, 0.04), P(uc - dw * 0.5, yb, 0.04), P(uc - dw * 0.5, yt - 0.42, 0.04), P(uc - dw * 0.5 - 0.14, yt - 0.42, 0.04), trim_mat, (nx, 0.0, nz))
    _add_quad_w(sc, P(uc + dw * 0.5, yb, 0.04), P(uc + dw * 0.5 + 0.14, yb, 0.04), P(uc + dw * 0.5 + 0.14, yt - 0.42, 0.04), P(uc + dw * 0.5, yt - 0.42, 0.04), trim_mat, (nx, 0.0, nz))
    _add_quad_w(sc, P(uc - dw * 0.5 - 0.14, yt - 0.42, 0.04), P(uc + dw * 0.5 + 0.14, yt - 0.42, 0.04), P(uc + dw * 0.5 + 0.14, yt - 0.28, 0.04), P(uc - dw * 0.5 - 0.14, yt - 0.28, 0.04), trim_mat, (nx, 0.0, nz))
    _add_quad_w(sc, P(uc - dw * 0.5, yb, 0.045), P(uc + dw * 0.5, yb, 0.045), P(uc + dw * 0.5, yt - 0.42, 0.045), P(uc - dw * 0.5, yt - 0.42, 0.045), "ShopDoorWoodDE", (nx, 0.0, nz))
    return True


# Cycle 16: bespoke-modeled hero street-view houses (the 7 photo-matched Wohnhäuser seen in
# refs/street_refs/commons_01..07.jpg): sandstone architraves, quoins, console eave brackets,
# decorated gable bargeboards, fanlight entrance steps, rusticated plinth band.
BESPOKE_HOUSE_IDS = {
    "way/193464615", "way/193464609", "way/193464608", "way/193464602",
    "way/193464614", "way/193464617", "way/191125656",
    # Cycle 17: +25 secondary-street Gründerzeit houses (Behring/Hecker/Schlangenweg/Terrasse/
    # Frans-Hals/Amalien/Langenbeck/Emilien/Stilling) with full architrave/quoin/bargeboard dressing
    "way/160435513", "way/193997783", "way/193997782", "way/139717362", "way/193997792",
    "way/250821874", "way/193997778", "way/160435233", "way/191141548", "way/160435618",
    "way/191141545", "way/160435241", "way/193997803", "way/160435242", "way/250821881",
    "way/148251760", "way/160441619", "way/160435597", "way/139717361", "way/160435601",
    "way/255440571", "way/255440569", "way/160435238", "way/250578145", "way/251456477",
}


def _bespoke_house_dress(sc, bh, faces, idx, roof_kind, wall_mat, trim_mat="SandstoneTrimDE", roof_mat="roof_slate_de"):
    """Cycle 16: rich custom facade dressing for photo-matched Gründerzeit hero houses."""
    lens = [f["L"] for f in faces]
    maxL = max(lens)
    main_e = max(range(4), key=lambda i: lens[i])
    ym = bh.plinth_top_y
    fh = bh.floor_h
    for i in range(4):
        fr = faces[i]
        L = fr["L"]
        if L < 3.0:
            continue
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]

        def P(u, y, d=0.055):
            return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

        is_main = (i == main_e)
        is_long = L >= 0.74 * maxL
        # rusticated plinth belt + upper frieze belt
        _add_quad_w(sc, P(0.0, ym + 0.10, 0.05), P(L, ym + 0.10, 0.05), P(L, ym + 0.34, 0.05), P(0.0, ym + 0.34, 0.05),
                    trim_mat, (nx, 0, nz))
        _add_quad_w(sc, P(0.0, bh.eave_y - 0.30, 0.045), P(L, bh.eave_y - 0.30, 0.045),
                    P(L, bh.eave_y - 0.14, 0.045), P(0.0, bh.eave_y - 0.14, 0.045), trim_mat, (nx, 0, nz))
        # corner quoins (alternating widths) on all faces
        for ucq in (0.20, L - 0.20):
            nq = max(3, int((bh.eave_y - ym) / 1.10))
            for kq in range(nq):
                yq = ym + 0.38 + kq * 1.10
                if yq + 0.50 > bh.eave_y - 0.10:
                    break
                wq = 0.40 if kq % 2 == 0 else 0.25
                _add_quad_w(sc, P(ucq - wq * 0.5, yq, 0.052), P(ucq + wq * 0.5, yq, 0.052),
                            P(ucq + wq * 0.5, yq + 0.48, 0.052), P(ucq - wq * 0.5, yq + 0.48, 0.052),
                            trim_mat, (nx, 0, nz))
        # console brackets under eave cornice
        nb = max(2, int(round(L / 2.1)))
        for kb in range(nb):
            ub = L * (kb + 0.5) / nb
            _add_quad_w(sc, P(ub - 0.10, bh.eave_y - 0.34, 0.04), P(ub + 0.10, bh.eave_y - 0.34, 0.04),
                        P(ub + 0.08, bh.eave_y - 0.10, 0.26), P(ub - 0.08, bh.eave_y - 0.10, 0.26),
                        trim_mat, (0.0, -1.0, 0.0))
            _add_quad_w(sc, P(ub - 0.10, bh.eave_y - 0.34, 0.04), P(ub + 0.10, bh.eave_y - 0.34, 0.04),
                        P(ub + 0.10, bh.eave_y - 0.34, 0.20), P(ub - 0.10, bh.eave_y - 0.34, 0.20),
                        trim_mat, (0.0, -1.0, 0.0))
            _add_quad_w(sc, P(ub - 0.10, bh.eave_y - 0.34, 0.20), P(ub + 0.10, bh.eave_y - 0.34, 0.20),
                        P(ub + 0.08, bh.eave_y - 0.10, 0.26), P(ub - 0.08, bh.eave_y - 0.10, 0.26),
                        trim_mat, (nx, 0, nz))
        # window surrounds: architrave frames + sill + keystone for each floor bay
        bays = max(1, min(3 if is_main else 2, int(round((L - 1.6) / 4.4))))
        bay_w = (L - 1.6) / bays
        for fl in range(0, bh.floors):
            if fl == 0 and (is_main or is_long):
                continue
            fl_y0 = ym + fl * fh
            wh = min(1.55, fh - 1.25)
            wy0 = fl_y0 + (fh - wh) * 0.46
            for b in range(bays):
                uc = 0.8 + bay_w * (b + 0.5)
                ww = min(1.25, bay_w * 0.42)
                u0, u1 = uc - ww * 0.5, uc + ww * 0.5
                # outer architrave (4 strips) + sill + lintel pediment + keystone
                _add_quad_w(sc, P(u0 - 0.14, wy0 - 0.10), P(u0, wy0 - 0.10), P(u0, wy0 + wh + 0.12), P(u0 - 0.14, wy0 + wh + 0.12), trim_mat, (nx, 0, nz))
                _add_quad_w(sc, P(u1, wy0 - 0.10), P(u1 + 0.14, wy0 - 0.10), P(u1 + 0.14, wy0 + wh + 0.12), P(u1, wy0 + wh + 0.12), trim_mat, (nx, 0, nz))
                _add_quad_w(sc, P(u0 - 0.14, wy0 + wh, 0.04), P(u1 + 0.14, wy0 + wh, 0.04), P(u1 + 0.14, wy0 + wh + 0.16, 0.06), P(u0 - 0.14, wy0 + wh + 0.16, 0.06), trim_mat, (nx, 0, nz))
                _add_quad_w(sc, P(u0 - 0.16, u0 * 0 + wy0 - 0.15, 0.09), P(u1 + 0.16, wy0 - 0.15, 0.09), P(u1 + 0.16, wy0 - 0.09, 0.09), P(u0 - 0.16, wy0 - 0.09, 0.09), trim_mat, (nx, 0.4, nz))
                if is_main and fl >= 1:
                    _add_quad_w(sc, P(u0 - 0.14, wy0 + wh + 0.16), P(u1 + 0.14, wy0 + wh + 0.16), P(uc, wy0 + wh + 0.34), P(uc - 0.01, wy0 + wh + 0.34), trim_mat, (nx, 0, nz))
                    _add_quad_w(sc, P(uc - 0.09, wy0 + wh - 0.01, 0.07), P(uc + 0.09, wy0 + wh - 0.01, 0.07), P(uc + 0.12, wy0 + wh + 0.26, 0.075), P(uc - 0.12, wy0 + wh + 0.26, 0.075), trim_mat, (nx, 0, nz))
    # decorated gable bargeboards + apex finial on both gable ends
    if roof_kind in ("gable", "hip"):
        for i in range(4):
            fr = faces[i]
            L = fr["L"]
            if L >= 0.74 * maxL:
                continue
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]

            def BP(u, y, d=0.08):
                return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

            ye = bh.eave_y + 0.12
            yr = bh.eave_y + bh.roof_h + 0.08
            for side in (0, 1):
                u_a = 0.0 if side == 0 else L * 0.5
                u_b = L * 0.5 if side == 0 else L
                _add_quad_w(sc, BP(u_a, ye), BP(u_b, yr), BP(u_b, yr + 0.26), BP(u_a, ye + 0.24), trim_mat, (nx, 0.3, nz))
                _add_quad_w(sc, BP(u_a - 0.10 * (1 if side == 0 else -1), ye - 0.30), BP(u_a, ye),
                            BP(u_a, ye + 0.24), BP(u_a - 0.10 * (1 if side == 0 else -1), ye - 0.06), trim_mat, (nx, 0, nz))
        # apex gable finial on the main gable (if main face isn't gable, pick shortest face)
        gable_e = min(range(4), key=lambda i: lens[i])
        fr = faces[gable_e]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        cx = p0x + ux * (fr["L"] * 0.5) + nx * 0.10
        cz = p0z + uz * (fr["L"] * 0.5) + nz * 0.10
        yap = bh.eave_y + bh.roof_h + 0.10
        add_cyl_w(sc, cx, cz, yap, yap + 0.95, 0.045, "BrassStolpersteinDE", segs=6, cap_top=True)
        add_obox_w(sc, cx, yap + 0.52, cz, 0.30, 0.30, 0.08, math.atan2(uz, ux), "BrassStolpersteinDE")


def _oriel_bay(sc, fr, uc, y0, y1, bw, depth, wall_mat, trim_mat="SandstoneTrimDE", roof_mat="roof_slate_de"):
    """Cycle 8/11: projecting stone-trimmed bay/oriel window (front + 2 angled cheeks + sloped
    corbel soffit + cap slab + framed THA7 panes). Cycle 11 retries shallower 0.42 m / 0.30 m
    profiles and alternate facade positions on narrow Tischbeinstraße frontages so more oriels
    actually project. Returns True when placed."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr["L"]

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    placed = False
    for _d_try in (depth, 0.42, 0.30, 0.22):
        for _u_try in (uc, uc - 0.55, uc + 0.55, L * 0.20, L * 0.80):
            if _u_try - bw * 0.5 < 0.55 or _u_try + bw * 0.5 > L - 0.55:
                continue
            _uc_t = _u_try
            _depth = _d_try
            _q = [P(_uc_t - bw * 0.5, 0.0, _depth + 0.14), P(_uc_t + bw * 0.5, 0.0, _depth + 0.14), P(_uc_t, 0.0, _depth + 0.14)]
            if _grid_clear_world([(q_[0], q_[2]) for q_ in _q], margin=0.06, pad=0.06):
                placed = True
                break
        if placed:
            break
    if not placed:
        return False
    uc, depth = _uc_t, _depth
    u0, u1 = uc - bw * 0.5, uc + bw * 0.5
    nw = (nx, 0.0, nz)
    n_l = (-ux * 0.62 + nx * 0.78, 0.0, -uz * 0.62 + nz * 0.78)
    n_r = (ux * 0.62 + nx * 0.78, 0.0, uz * 0.62 + nz * 0.78)
    # front wall + 2 angled cheeks
    _add_quad_w(sc, P(u0, y0, depth), P(u1, y0, depth), P(u1, y1, depth), P(u0, y1, depth), wall_mat, nw)
    _add_quad_w(sc, P(u0, y0, 0.0), P(u0, y0, depth), P(u0, y1, depth), P(u0, y1, 0.0), wall_mat, n_l)
    _add_quad_w(sc, P(u1, y0, depth), P(u1, y0, 0.0), P(u1, y1, 0.0), P(u1, y1, depth), wall_mat, n_r)
    # sloped corbel underside (wall low -> front high) + corbel side cheeks
    yc = y0 - 0.42
    _add_quad_w(sc, P(u0 - 0.08, yc, 0.0), P(u1 + 0.08, yc, 0.0), P(u1 + 0.04, y0, depth), P(u0 - 0.04, y0, depth), trim_mat, (0.0, -1.0, 0.0))
    _add_quad_w(sc, P(u0 - 0.08, yc, 0.0), P(u0 - 0.04, y0, depth), P(u0, y0, depth), P(u0, yc + 0.10, 0.0), wall_mat, n_l)
    _add_quad_w(sc, P(u1 + 0.04, y0, depth), P(u1 + 0.08, yc, 0.0), P(u1, yc + 0.10, 0.0), P(u1, y0, depth), wall_mat, n_r)
    # cap slab (top + front drip)
    _add_quad_w(sc, P(u0 - 0.12, y1, 0.0), P(u1 + 0.12, y1, 0.0), P(u1 + 0.06, y1 + 0.14, depth + 0.10), P(u0 - 0.06, y1 + 0.14, depth + 0.10), trim_mat, (0.0, 1.0, 0.0))
    _add_quad_w(sc, P(u0 + 0.02, y1, depth), P(u1 - 0.02, y1, depth), P(u1 + 0.06, y1 + 0.14, depth + 0.10), P(u0 - 0.06, y1 + 0.14, depth + 0.10), trim_mat, nw)
    # framed panes on the front face
    nwin = 2 if (y1 - y0) > 3.4 else 1
    for k_w in range(nwin):
        wyc = y0 + (y1 - y0) * (k_w + 0.5) / nwin
        ww = min(1.02, bw * 0.52)
        wh = min(1.42, (y1 - y0) / nwin - 0.55)
        if wh < 0.72:
            continue
        ua, ub = uc - ww * 0.5, uc + ww * 0.5
        ya, yb = wyc - wh * 0.5, wyc + wh * 0.5
        _add_quad_w(sc, P(ua - 0.10, ya - 0.07, depth + 0.055), P(ub + 0.10, ya - 0.07, depth + 0.055),
                    P(ub + 0.10, yb + 0.09, depth + 0.045), P(ua - 0.10, yb + 0.09, depth + 0.045), trim_mat, nw)
        _add_quad_w(sc, P(ua, ya, depth + 0.060), P(ub, ya, depth + 0.060),
                    P(ub, yb, depth + 0.060), P(ua, yb, depth + 0.060), "THA7WindowAtlasDE", nw, uv_rect=(0.05, 0.05, 0.45, 0.95))
        _add_quad_w(sc, P(uc - 0.035, ya, depth + 0.072), P(uc + 0.035, ya, depth + 0.072),
                    P(uc + 0.035, yb, depth + 0.072), P(uc - 0.035, yb, depth + 0.072), "WhiteFrameDE", nw)
    return True


def _balcony(sc, fr, uc, y_floor, w, depth=1.30, h=1.0, mat="concrete_conc"):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    u0, u1 = uc - w * 0.5, uc + w * 0.5
    # clear check
    for du in (u0, uc, u1):
        q = P(du, y_floor, depth + 0.15)
        if FSB.has_asphalt_pad(q[0], q[2], pad=0.05):
            return
    # slab top + front + 2 sides
    _add_quad_w(sc, P(u0, y_floor, 0.02), P(u1, y_floor, 0.02), P(u1, y_floor, depth), P(u0, y_floor, depth), mat, (0, 1, 0))
    _add_quad_w(sc, P(u0, y_floor - 0.14, depth), P(u1, y_floor - 0.14, depth),
                P(u1, y_floor, depth), P(u0, y_floor, depth), mat, (nx, 0, nz))
    _add_quad_w(sc, P(u0, y_floor - 0.14, 0.02), P(u0, y_floor - 0.14, depth),
                P(u0, y_floor, depth), P(u0, y_floor, 0.02), mat, (-ux, 0, -uz))
    _add_quad_w(sc, P(u1, y_floor - 0.14, depth), P(u1, y_floor - 0.14, 0.02),
                P(u1, y_floor, 0.02), P(u1, y_floor, depth), mat, (ux, 0, uz))
    # solid parapet front (0.62 h) + top rail
    _add_quad_w(sc, P(u0, y_floor, depth), P(u1, y_floor, depth), P(u1, y_floor + 0.62, depth), P(u0, y_floor + 0.62, depth),
                "plaster_grey_de", (nx, 0, nz))
    _add_quad_w(sc, P(u0, y_floor + 0.62, depth - 0.04), P(u1, y_floor + 0.62, depth - 0.04),
                P(u1, y_floor + 0.66, depth + 0.02), P(u0, y_floor + 0.66, depth + 0.02), "GalvSteelDE", (0, 1, 0))
    _add_quad_w(sc, P(u0, y_floor + 0.62, 0.02), P(u0, y_floor + 0.62, depth), P(u0, y_floor + h, depth), P(u0, y_floor + h, 0.02),
                "GalvSteelDE", (-ux, 0, -uz))
    _add_quad_w(sc, P(u1, y_floor + 0.62, depth), P(u1, y_floor + 0.62, 0.02), P(u1, y_floor + h, 0.02), P(u1, y_floor + h, depth),
                "GalvSteelDE", (ux, 0, uz))
    _add_quad_w(sc, P(u0, y_floor + h - 0.05, 0.02), P(u1, y_floor + h - 0.05, 0.02),
                P(u1, y_floor + h, depth), P(u0, y_floor + h, depth), "GalvSteelDE", (0, 1, 0))
    # Cycle 13: deeper balcony corbel brackets under slab + slim balustrade posts at front corners
    for su_b in (u0 + 0.18, u1 - 0.18):
        _add_quad_w(sc, P(su_b - 0.06, y_floor - 0.14, 0.02), P(su_b + 0.06, y_floor - 0.14, 0.02),
                    P(su_b + 0.06, y_floor - 0.14, depth - 0.05), P(su_b - 0.06, y_floor - 0.14, depth - 0.05), mat, (0.0, -1.0, 0.0))
        _add_quad_w(sc, P(su_b - 0.05, y_floor - 0.46, 0.02), P(su_b + 0.05, y_floor - 0.46, 0.02),
                    P(su_b + 0.05, y_floor - 0.14, 0.02), P(su_b - 0.05, y_floor - 0.14, 0.02), mat, (nx, 0.0, nz))
        _add_quad_w(sc, P(su_b - 0.05, y_floor - 0.14, depth - 0.06), P(su_b + 0.05, y_floor - 0.14, depth - 0.06),
                    P(su_b + 0.05, y_floor, depth - 0.06), P(su_b - 0.05, y_floor, depth - 0.06), mat, (nx, 0.0, nz))


def pick_rect(fsb, poly_pts, srect, min_area=26.0, min_w=4.2, pads=(0.52, 0.40, 0.30, 0.20, 0.14),
              factors=(1.0, 0.96, 0.93, 0.90, 0.86, 0.82, 0.78, 0.73, 0.68, 0.62, 0.56, 0.50, 0.44, 0.38, 0.32),
              return_obb=False):
    """Clip OSM polygon to srect -> OBB rect shrunk clear of GM_ASPHALT (raster + exact)."""
    x0, x1, z0, z1 = srect
    poly = clip_rect(poly_pts, x0, x1, z0, z1)
    if len(poly) < 3 or poly_area(poly) < min_area:
        return None
    try:
        c, met = kbk.oriented_rect_from_poly(poly)
    except Exception:
        return None
    if len(poly) > 4:
        try:
            c, met = kbk.oriented_rect_from_poly(c)
        except Exception:
            pass
    c = [(float(p[0]), float(p[1])) for p in c]
    if min(met["length"], met["width"]) < min_w:
        return None
    ccx, ccz = poly_centroid(c)
    # cap shrink so corners remain inside srect
    fmax = 1.0
    for px, pz in c:
        if px > x1 - 0.05 and px != ccx:
            fmax = min(fmax, max(0.0, (x1 - 0.05 - ccx) / (px - ccx)))
        if px < x0 + 0.05 and px != ccx:
            fmax = min(fmax, max(0.0, (x0 + 0.05 - ccx) / (px - ccx)))
        if pz > z1 - 0.05 and pz != ccz:
            fmax = min(fmax, max(0.0, (z1 - 0.05 - ccz) / (pz - ccz)))
        if pz < z0 + 0.05 and pz != ccz:
            fmax = min(fmax, max(0.0, (z0 + 0.05 - ccz) / (pz - ccz)))
    for pad in pads:
        for fac in factors:
            f = min(fac, fmax)
            if f < 0.30:
                break
            cand = shrink_pts(c, f)
            if poly_area(cand) < min_area:
                continue
            # fast raster pre-filter on boundary
            ok = True
            for i in range(4):
                a, b = cand[i], cand[(i + 1) % 4]
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                n = max(1, int(math.ceil(L / 1.0)))
                for k in range(n + 1):
                    t = k / n
                    if not _fast_clear(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                                       2 if pad >= 0.42 else (1 if pad >= 0.27 else 0)):
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                continue
            # exact boundary pad + interior samples
            ob_ok = True
            for i in range(4):
                a, b = cand[i], cand[(i + 1) % 4]
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                n = max(2, int(math.ceil(L / 1.6)))
                for k in range(n + 1):
                    t = k / n
                    if fsb.has_asphalt_pad(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, pad=pad):
                        ob_ok = False
                        break
                if not ob_ok:
                    break
            if not ob_ok:
                continue
            cx, cz = poly_centroid(cand)
            e1 = (cand[1][0] - cand[0][0], cand[1][1] - cand[0][1])
            e2 = (cand[3][0] - cand[0][0], cand[3][1] - cand[0][1])
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    qx = cx + su * e1[0] + sv * e2[0]
                    qz = cz + su * e1[1] + sv * e2[1]
                    if fsb.has_asphalt_pad(qx, qz, pad=0.06):
                        ob_ok = False
                        break
                if not ob_ok:
                    break
            if ob_ok:
                return (cand, pad, fac) if return_obb else cand
    return None


def _clip_dot(pts, axis, bound, keep_ge):
    out = []
    n = len(pts)
    for i in range(n):
        p0 = pts[i]
        p1 = pts[(i + 1) % n]
        d0 = p0[0] * axis[0] + p0[1] * axis[1] - bound
        d1 = p1[0] * axis[0] + p1[1] * axis[1] - bound
        if not keep_ge:
            d0, d1 = -d0, -d1
        in0, in1 = d0 >= 0.0, d1 >= 0.0
        if in0:
            out.append(p0)
        if in0 != in1:
            t = d0 / (d0 - d1)
            out.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))
    return out


def _proj_rect(axis, vv, a0, a1, b0, b1):
    return [(axis[0] * a + vv[0] * b, axis[1] * a + vv[1] * b)
            for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]


def split_poly_wings(poly0, srect, min_area=50.0, min_w=4.0, min_fill=0.74, max_excess_div=0.985,
                     excess_min=1.16, area_rule=True):
    """Split an irregular L/U/stepped OSM/LoD2 polygon into two true abutting OBB wings.

    Returns ([rectA, rectB], poly_area) or None when the polygon is already near-rectangular
    or no asphalt-clear two-wing decomposition improves on the single shrunk OBB.
    """
    poly = clip_rect(poly0, srect[0], srect[1], srect[2], srect[3])
    if len(poly) < 5:
        return None
    ar = poly_area(poly)
    if ar < 55.0:
        return None
    try:
        c, _ = kbk.oriented_rect_from_poly(poly)
        if len(poly) > 4:
            c, _ = kbk.oriented_rect_from_poly(c)
    except Exception:
        return None
    c = [(float(p[0]), float(p[1])) for p in c]
    e1 = (c[1][0] - c[0][0], c[1][1] - c[0][1])
    e2 = (c[3][0] - c[0][0], c[3][1] - c[0][1])
    L1 = math.hypot(*e1)
    L2 = math.hypot(*e2)
    if L1 < 1.0 or L2 < 1.0:
        return None
    u = (e1[0] / L1, e1[1] / L1) if L1 >= L2 else (e2[0] / L2, e2[1] / L2)
    single_area = poly_area(c)
    excess = single_area / max(ar, 1e-6)
    if not (excess >= excess_min or (area_rule and excess >= 1.10 and ar >= 130.0)):
        return None
    best = None
    for axis in (u, (-u[1], u[0])):
        vv = (-axis[1], axis[0])
        us = [p[0] * axis[0] + p[1] * axis[1] for p in poly]
        a0, a1 = min(us), max(us)
        for frac in (0.30, 0.36, 0.42, 0.48, 0.50, 0.54, 0.58, 0.64, 0.70):
            cut = a0 + (a1 - a0) * frac
            halves = []
            for keep_ge in (False, True):
                hp = _clip_dot(poly, axis, cut, keep_ge)
                if len(hp) < 3 or poly_area(hp) < min_area:
                    break
                pxs = [p[0] * axis[0] + p[1] * axis[1] for p in hp]
                pzs = [p[0] * vv[0] + p[1] * vv[1] for p in hp]
                ra0, ra1, rb0, rb1 = min(pxs), max(pxs), min(pzs), max(pzs)
                rw, rh = ra1 - ra0, rb1 - rb0
                if min(rw, rh) < min_w:
                    break
                halves.append({"a0": ra0, "a1": ra1, "b0": rb0, "b1": rb1,
                               "fill": poly_area(hp) / max(rw * rh, 1e-6)})
            if len(halves) != 2:
                continue
            if min(h["fill"] for h in halves) < min_fill:
                continue
            rects = []
            okall = True
            for h in halves:
                corners = _proj_rect(axis, vv, h["a0"], h["a1"], h["b0"], h["b1"])
                ccx = sum(p[0] for p in corners) / 4.0
                ccz = sum(p[1] for p in corners) / 4.0
                e1_ = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
                e2_ = (corners[3][0] - corners[0][0], corners[3][1] - corners[0][1])
                got = None
                for f in (1.0, 0.985, 0.97, 0.95, 0.93, 0.90, 0.87, 0.84, 0.80, 0.76, 0.72):
                    cand = [(ccx + (p[0] - ccx) * f, ccz + (p[1] - ccz) * f) for p in corners]
                    ok = True
                    for k in range(4):
                        A = cand[k]
                        Bp = cand[(k + 1) % 4]
                        Ls = math.hypot(Bp[0] - A[0], Bp[1] - A[1])
                        ns = max(2, int(math.ceil(Ls / 1.2)))
                        for t_ in range(ns + 1):
                            qx = A[0] + (Bp[0] - A[0]) * t_ / ns
                            qz = A[1] + (Bp[1] - A[1]) * t_ / ns
                            if not (srect[0] + 0.05 <= qx <= srect[1] - 0.05 and srect[2] + 0.05 <= qz <= srect[3] - 0.05):
                                ok = False
                                break
                            if not _fast_clear(qx, qz, 1) or FSB.has_asphalt_pad(qx, qz, pad=0.10):
                                ok = False
                                break
                        if not ok:
                            break
                    if ok:
                        for su in (-0.42, 0.0, 0.42):
                            for sv in (-0.42, 0.0, 0.42):
                                qx = ccx + su * e1_[0] * f + sv * e2_[0] * f
                                qz = ccz + su * e1_[1] * f + sv * e2_[1] * f
                                if FSB.has_asphalt_pad(qx, qz, pad=0.06):
                                    ok = False
                                    break
                            if not ok:
                                break
                    if ok:
                        got = (cand, f)
                        break
                if got is None:
                    okall = False
                    break
                rects.append(got)
            if not okall:
                continue
            sum_area = sum(poly_area(r[0]) for r in rects)
            if sum_area >= single_area * max_excess_div:
                continue
            fillavg = 0.5 * (halves[0]["fill"] + halves[1]["fill"])
            sc_ = fillavg - 0.06 * (1.0 - min(r[1] for r in rects))
            if best is None or sc_ > best[0]:
                best = (sc_, [r[0] for r in rects])
    if best is None:
        return None
    return best[1], ar


def _poly_multiwings(poly0, srect, max_wings=3, min_area=45.0, min_w=4.0, min_fill=0.62):
    """Recursive axis-aligned (in OBB frame) decomposition of an irregular L/U/stepped
    polygon into 2-3 abutting wings that tile the real footprint.

    Works entirely in the OBB's (u, v) frame - clipping is exact planar geometry, no
    world-axis projection mistakes. Returns ([rect_world, ...], poly_area) or None.
    """
    poly = clip_rect(poly0, srect[0], srect[1], srect[2], srect[3])
    if len(poly) < 5:
        return None
    ar0 = poly_area(poly)
    if ar0 < 60.0:
        return None
    try:
        c, _ = kbk.oriented_rect_from_poly(poly)
        if len(poly) > 4:
            c, _ = kbk.oriented_rect_from_poly(c)
    except Exception:
        return None
    c = [(float(p[0]), float(p[1])) for p in c]
    e1 = (c[1][0] - c[0][0], c[1][1] - c[0][1])
    L1 = math.hypot(*e1)
    if L1 < 1.0:
        return None
    u = (e1[0] / L1, e1[1] / L1)
    v = (-u[1], u[0])
    single_rect_area = poly_area(c)
    if single_rect_area / max(ar0, 1e-6) < 1.07:
        return None

    def to_ab(pts):
        return [(p[0] * u[0] + p[1] * u[1], p[0] * v[0] + p[1] * v[1]) for p in pts]

    def from_ab(a, b):
        return (a * u[0] + b * v[0], a * u[1] + b * v[1])

    def clip_ab(pts_ab, axis, cut, keep_ge):
        out = []
        n = len(pts_ab)
        for i in range(n):
            p0 = pts_ab[i]
            p1 = pts_ab[(i + 1) % n]
            v0 = (p0[axis] - cut) * (1.0 if keep_ge else -1.0)
            v1 = (p1[axis] - cut) * (1.0 if keep_ge else -1.0)
            in0, in1 = v0 >= 0.0, v1 >= 0.0
            if in0:
                out.append(p0)
            if in0 != in1:
                t = v0 / (v0 - v1)
                out.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))
        return out

    def bounds_rect(pts_ab):
        xs = [p[0] for p in pts_ab]
        ys = [p[1] for p in pts_ab]
        a0, a1, b0, b1 = min(xs), max(xs), min(ys), max(ys)
        return (a0, a1, b0, b1), max(0.0, (a1 - a0) * (b1 - b0))

    def clear_wing(bounds):
        a0, a1, b0, b1 = bounds
        corners = [from_ab(a0, b0), from_ab(a1, b0), from_ab(a1, b1), from_ab(a0, b1)]
        ccx = sum(p[0] for p in corners) / 4.0
        ccz = sum(p[1] for p in corners) / 4.0
        fmax = 1.0
        for px, pz in corners:
            if px > srect[1] - 0.05 and px != ccx:
                fmax = min(fmax, max(0.0, (srect[1] - 0.05 - ccx) / (px - ccx)))
            if px < srect[0] + 0.05 and px != ccx:
                fmax = min(fmax, max(0.0, (srect[0] + 0.05 - ccx) / (px - ccx)))
            if pz > srect[3] - 0.05 and pz != ccz:
                fmax = min(fmax, max(0.0, (srect[3] - 0.05 - ccz) / (pz - ccz)))
            if pz < srect[2] + 0.05 and pz != ccz:
                fmax = min(fmax, max(0.0, (srect[2] + 0.05 - ccz) / (pz - ccz)))
        if fmax < 0.30:
            return None
        for pad in (0.10, 0.07, 0.05, 0.03):
            for fac in (1.0, 0.99, 0.98, 0.97, 0.96, 0.95, 0.94, 0.92, 0.90, 0.88, 0.86, 0.84, 0.82, 0.80, 0.77, 0.74, 0.70, 0.66, 0.62, 0.58):
                f = min(fac, fmax)
                cand = [(ccx + (p[0] - ccx) * f, ccz + (p[1] - ccz) * f) for p in corners]
                if poly_area(cand) < min_area:
                    continue
                Lr = math.hypot(cand[1][0] - cand[0][0], cand[1][1] - cand[0][1])
                Wr = math.hypot(cand[3][0] - cand[0][0], cand[3][1] - cand[0][1])
                if min(Lr, Wr) < min_w:
                    continue
                ok = True
                for k in range(4):
                    A = cand[k]
                    Bp = cand[(k + 1) % 4]
                    Ls = math.hypot(Bp[0] - A[0], Bp[1] - A[1])
                    ns = max(2, int(math.ceil(Ls / 1.3)))
                    for t_ in range(ns + 1):
                        qx = A[0] + (Bp[0] - A[0]) * t_ / ns
                        qz = A[1] + (Bp[1] - A[1]) * t_ / ns
                        if not _fast_clear(qx, qz, 1) or FSB.has_asphalt_pad(qx, qz, pad=pad):
                            ok = False
                            break
                    if not ok:
                        break
                if ok:
                    e1r = (cand[1][0] - cand[0][0], cand[1][1] - cand[0][1])
                    e2r = (cand[3][0] - cand[0][0], cand[3][1] - cand[0][1])
                    for su in (-0.42, 0.0, 0.42):
                        for sv in (-0.42, 0.0, 0.42):
                            qx = ccx + su * e1r[0] + sv * e2r[0]
                            qz = ccz + su * e1r[1] + sv * e2r[1]
                            if FSB.has_asphalt_pad(qx, qz, pad=0.05):
                                ok = False
                                break
                        if not ok:
                            break
                if ok:
                    return cand
        return None

    poly_ab = to_ab(poly)
    bb, ra = bounds_rect(poly_ab)
    if ra < min_area * 1.04:
        return None
    leaves = [{"pts": poly_ab, "area": ar0, "rect_area": ra, "bounds": bb}]
    while len(leaves) < max_wings:
        best = None
        for li, lf in enumerate(leaves):
            pts = lf["pts"]
            bb_l = lf["bounds"]
            for axis in (0, 1):
                vals = sorted(set(round(p[axis], 2) for p in pts))
                for cut in vals:
                    if cut < bb_l[axis * 2] + 0.5 or cut > bb_l[axis * 2 + 1] - 0.5:
                        continue
                    hp = clip_ab(pts, axis, cut, False)
                    hp2 = clip_ab(pts, axis, cut, True)
                    if len(hp) < 3 or len(hp2) < 3:
                        continue
                    a1, a2 = poly_area(hp), poly_area(hp2)
                    if a1 < min_area or a2 < min_area:
                        continue
                    b1, r1 = bounds_rect(hp)
                    b2, r2 = bounds_rect(hp2)
                    f1 = a1 / r1 if r1 > 1e-6 else 0.0
                    f2 = a2 / r2 if r2 > 1e-6 else 0.0
                    if f1 < min_fill or f2 < min_fill:
                        continue
                    gain = lf["rect_area"] - (r1 + r2)
                    if gain < lf["area"] * 0.06:
                        continue
                    score = gain + 0.30 * lf["area"] * min(f1, f2)
                    if best is None or score > best[0]:
                        best = (score, li, [
                            {"pts": hp, "area": a1, "rect_area": r1, "bounds": b1},
                            {"pts": hp2, "area": a2, "rect_area": r2, "bounds": b2},
                        ])
        if best is None:
            break
        _, li, children = best
        leaves = leaves[:li] + children + leaves[li + 1:]
    if len(leaves) < 2:
        return None
    out_rects = []
    for lf in leaves:
        rc = clear_wing(lf["bounds"])
        if rc is None:
            return None
        out_rects.append(rc)
    return out_rects, ar0


def pick_rect_or_poly(fsb, poly, srect, min_area=10.0):
    """Fallback: clip OSM polygon to srect and emit a thin solid strip directly when
    a strict rectangular OBB cannot be cleared of GM_ASPHALT (edge-boundary structures)."""
    cp = clip_rect(poly, srect[0] + 0.05, srect[1] - 0.05, srect[2] + 0.05, srect[3] - 0.05)
    if len(cp) < 3:
        return None
    # strip nearly-collinear vertices
    simp = [cp[0]]
    for p in cp[1:]:
        if math.hypot(p[0] - simp[-1][0], p[1] - simp[-1][1]) > 0.45:
            simp.append(p)
    if len(simp) >= 2 and math.hypot(simp[0][0] - simp[-1][0], simp[0][1] - simp[-1][1]) < 0.45:
        simp.pop()
    if len(simp) < 3 or poly_area(simp) < min_area:
        return None
    # ensure every vertex is clear of live asphalt
    for x, z in simp:
        if fsb.has_asphalt_pad(x, z, pad=0.05):
            return None
    # limit to convex-ish 4-corner strip (use OBB corners clipped to the polygon's long axis)
    try:
        c, met = kbk.oriented_rect_from_poly(cp)
        if len(cp) > 4:
            c, met = kbk.oriented_rect_from_poly(c)
    except Exception:
        return None
    c = [(float(p[0]), float(p[1])) for p in c]
    if min(met["length"], met["width"]) < 2.2:
        return None
    # shrink toward centroid until all 4 corners + midpoints are asphalt-clear
    for fac in (1.0, 0.97, 0.94, 0.91, 0.88, 0.85, 0.82, 0.79, 0.76, 0.73, 0.70, 0.66, 0.62, 0.58, 0.54, 0.50):
        cand = shrink_pts(c, fac)
        if poly_area(cand) < min_area:
            break
        ok = True
        for k in range(4):
            A, B = cand[k], cand[(k + 1) % 4]
            ns = max(2, int(math.ceil(math.hypot(B[0] - A[0], B[1] - A[1]) / 1.2)))
            for t_ in range(ns + 1):
                qx = A[0] + (B[0] - A[0]) * t_ / ns
                qz = A[1] + (B[1] - A[1]) * t_ / ns
                if fsb.has_asphalt_pad(qx, qz, pad=0.04):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            return cand
    return None


# ==============================================================================
# Building dressing (windows / door / shopfront / balconies / attic / roof clutter)
# ==============================================================================

def dress_building(sc, bh, idx, *, roof_kind="gable", has_shop=False, shop_text=None,
                   shop_bg=(26, 32, 40), shop_aw=None, balconies=False, hero=False,
                   attic=True, clutter=True, win_scale=1.0, skip_floors=None,
                   detailed=False, recessed_level=0, second_shop=None, roof_surface_mat=None,
                   portal_trim="SandstoneTrimDE", deep_shop=False, oriel=False, double_oriel=False, turret=False, portico=False, bespoke_house=False):
    """Decorate a 4-wall building facades.

    recessed_level: 0 = lean proud THA7 quads (default rural/background),
                    1 = cycle-4 true 3D recessed window reveals + 3D sills/lintels on
                        the main street face (compact 7-quad reveal on other faces),
                    2 = full deep reveal + trim surround on main face & upper floors.
    second_shop: optional (sign_key, aw_mat) for corner commercial buildings (dual-face shopfronts).
    """
    faces = [bh.faces[str(i)] for i in range(4)]
    lens = [f["L"] for f in faces]
    order = sorted(range(4), key=lambda i: -lens[i])
    main_e = order[0]
    maxL = lens[main_e]
    floors = int(bh.floors)
    fh = float(bh.floor_h)
    frame_cycle = ["WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE"]
    frame_mat = frame_cycle[idx % 3]
    skip_floors = set(skip_floors or [])
    did_shop = False
    trim = portal_trim
    holes_by_face = {0: [], 1: [], 2: [], 3: []}
    # Cycle 5: residential wooden shutter pairs on detailed gable/hip street facades
    shutter_pool = ["ShutterGreenDE", "ShutterDarkDE", "ShutterBrownDE", "ShutterBlueDE", "ShutterCreamDE"]
    shutter_mat = shutter_pool[idx % len(shutter_pool)]
    want_shutters = detailed and roof_kind in ("gable", "hip") and floors >= 2 and maxL >= 7.5 and (idx % 3 != 2)
    # Cycle 8/10: optional projecting oriel / bay window on the main street face; Cycle 10
    # double_oriel adds a second oriel on the adjacent corner-facing long face (landmark junction).
    oriel_specs = []
    if (oriel or double_oriel) and roof_kind in ("gable", "hip") and floors >= 2 and maxL >= 9.0:
        def _mk_oriel(o_e, frac):
            oL = faces[o_e]["L"]
            if oL < 6.5:
                return None
            o_uc = oL * frac
            o_bw = min(2.15, max(1.45, oL * 0.20))
            y0o = bh.plinth_top_y + fh - 0.15
            y1o = min(bh.eave_y - 0.12, y0o + fh * 1.30 + 0.60)
            if y1o - y0o >= 2.0:
                return (o_e, o_uc, o_bw, 0.55, y0o, y1o)
            return None
        if turret:
            oLm = faces[main_e]["L"]
            o_ucm = oLm * (0.33 if idx % 2 == 0 else 0.67)
            o_bwm = min(2.45, max(1.85, oLm * 0.24))
            y0t = bh.plinth_top_y + fh - 0.15
            y1t = min(bh.eave_y - 0.12, y0t + fh * 1.36 + 0.55)
            if y1t - y0t >= 2.0:
                turret_spec = (main_e, o_ucm, o_bwm, 0.62, y0t, y1t)
                oriel_specs.append(turret_spec)
        else:
            sp1 = _mk_oriel(main_e, 0.27 if idx % 2 == 0 else 0.73)
            if sp1:
                oriel_specs.append(sp1)
        if double_oriel:
            sec_e = order[1]
            if sec_e != main_e and faces[sec_e]["L"] >= 8.0:
                sp2 = _mk_oriel(sec_e, 0.26)
                if sp2:
                    oriel_specs.append(sp2)
    for i in range(4):
        fr = faces[i]
        L = fr["L"]
        if L < 2.8:
            continue
        is_long = L >= 0.74 * maxL
        is_main = (i == main_e)
        usable = L - 1.6
        if usable < 1.8:
            continue
        bay_w = (4.5 if is_long else 5.2) / max(0.8, win_scale)
        bays = int(round(usable / bay_w))
        bays = max(1, min(3 if is_main else (2 if (is_long and L >= 9.5) else 1), bays))
        bay_w = usable / bays
        style = "full" if (is_main or (detailed and L >= 5.5)) else ("casement" if L >= 4.4 else "min")
        if is_main and fh < 2.6:
            style = "casement"
        if (not is_main) and roof_kind == "hip" and floors >= 2 and maxL >= 11.0 and (idx % 2 == 0):
            # Cycle 4: full-height projecting stairwell / bay-window risalit on short hip-roofed fronts
            ux_b, uz_b, nx_b, nz_b = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x_b, p0z_b = fr["p0"]

            def BP(u, y, d):
                return (p0x_b + ux_b * u + nx_b * d, y, p0z_b + uz_b * u + nz_b * d)

            uc_b = L * (0.38 if idx % 4 == 0 else 0.62)
            bw = min(2.7, L * 0.30)
            depth_b = 0.62
            y0_b = bh.plinth_top_y
            y1_b = bh.eave_y - 0.25
            bpts = [(p0x_b + ux_b * (uc_b + du * bw * 0.5) + nx_b * (depth_b + 0.12),
                     p0z_b + uz_b * (uc_b + du * bw * 0.5) + nz_b * (depth_b + 0.12)) for du in (-1, 1)]
            if _grid_clear_world(bpts, margin=0.08, pad=0.08):
                u0b, u1b = uc_b - bw * 0.5, uc_b + bw * 0.5
                # front spandrel wall + two cheeks + flat cap (palladian bay)
                _add_quad_w(sc, BP(u0b, y0_b, depth_b), BP(u1b, y0_b, depth_b), BP(u1b, y1_b, depth_b), BP(u0b, y1_b, depth_b),
                            bh.wall_mat, (nx_b, 0, nz_b))
                _add_quad_w(sc, BP(u0b, y0_b, 0.0), BP(u0b, y0_b, depth_b), BP(u0b, y1_b, depth_b), BP(u0b, y1_b, 0.0),
                            bh.wall_mat, (-ux_b, 0, -uz_b))
                _add_quad_w(sc, BP(u1b, y0_b, depth_b), BP(u1b, y0_b, 0.0), BP(u1b, y1_b, 0.0), BP(u1b, y1_b, depth_b),
                            bh.wall_mat, (ux_b, 0, uz_b))
                _add_quad_w(sc, BP(u0b - 0.1, y1_b, 0.0), BP(u1b + 0.1, y1_b, 0.0), BP(u1b + 0.1, y1_b + 0.18, depth_b + 0.12),
                            BP(u0b - 0.1, y1_b + 0.18, depth_b + 0.12), (roof_surface_mat or bh.roof_mat), (0, 1, 0))
        shop_here = False
        if has_shop and is_main and not did_shop:
            gh = min(fh - 0.08, 4.5)
            if gh >= 2.55:
                sign_key = sc.mat_bank.make_shop_sign_tex(shop_text or "LADEN", bg_rgb=shop_bg, fg_rgb=(246, 244, 238))
                _corner_shopfront(sc, fr, sign_key, bh.plinth_top_y, gh, aw_mat=shop_aw, deep=deep_shop)
                shop_here = True
                did_shop = True
        # Cycle 4: second street-facing shopfront on corner commercial buildings
        if second_shop is not None and not is_main and L >= 7.5 and not shop_here and fh >= 2.8:
            sk2, aw2 = second_shop
            gh2 = min(fh - 0.08, 4.2)
            _corner_shopfront(sc, fr, sk2, bh.plinth_top_y, gh2, aw_mat=aw2, margin=1.1, deep=deep_shop)
            shop_here = True
        fmax = min(floors, 6 if detailed else 4)
        ww = min((1.38 if is_main else 1.20), bay_w * 0.42)
        wh_base = max(0.95, min(1.62, fh - 1.22))
        shut_h_face = want_shutters and (is_main or (is_long and L >= 8.5 and (idx % 2 == 0)))
        for fl in range(fmax):
            if fl in skip_floors:
                continue
            if shop_here and fl == 0:
                continue
            fl_y0 = bh.plinth_top_y + fl * fh
            wy0 = fl_y0 + max(0.78, (fh - wh_base) * 0.46)
            if wy0 + wh_base > bh.eave_y - 0.26:
                wy0 = max(fl_y0 + 0.30, bh.eave_y - 0.26 - wh_base)
            if wy0 < bh.plinth_top_y + 0.25:
                wy0 = bh.plinth_top_y + 0.25
            # Cycle 5: true 3D recessed reveals promoted to upper floors on key street facades
            #   level 1 = compact reveal on main fl 0
            #   level 2 = full reveal main fl 0, compact main fl 1 (+compact fl 2 if >=5 floors)
            #   level 3 = full main fl 0-1, compact main fl 2, compact on second street face fl 0-1
            do_rec = False
            rec_full = False
            if recessed_level >= 1 and is_main:
                if fl == 0:
                    do_rec = True
                    rec_full = (recessed_level >= 2)
                elif fl == 1 and recessed_level >= 2:
                    do_rec = True
                    rec_full = (recessed_level >= 3 and floors <= 4)
                elif fl == 2 and recessed_level >= 2 and floors >= 3:
                    do_rec = True
            elif recessed_level >= 3 and (not is_main) and is_long and L >= 8.0 and fl in (0, 1):
                do_rec = True
            for b in range(bays):
                uc = 0.8 + bay_w * (b + 0.5)
                if oriel_specs and fl >= 1:
                    _skip_o = False
                    for (_oe, _ouc, _obw, _od, _oy0, _oy1) in oriel_specs:
                        if _oe == i and abs(uc - _ouc) < _obw * 0.5 + (0.75 if turret else 0.55):
                            _skip_o = True
                            break
                    if _skip_o:
                        continue
                if do_rec:
                    _window_recessed(sc, fr, uc, wy0, ww, wh_base, frame_mat=frame_mat, style=style,
                                     frame_only=(not rec_full), trim_mat=trim)
                    holes_by_face[i].append((uc - ww * 0.5, uc + ww * 0.5,
                                             wy0, wy0 + wh_base))
                else:
                    _window(sc, fr, uc, wy0, ww, wh_base, frame_mat=frame_mat, style=style)
                # Flanking timber shutter leaves (2 quads/window, flush on wall +0.036)
                if shut_h_face and fl >= 1 and wy0 + wh_base < bh.eave_y - 0.35:
                    ux_s, uz_s, nx_s, nz_s = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                    p0x_s, p0z_s = fr["p0"]
                    nw_s = (nx_s, 0.0, nz_s)

                    def SP(u, y, d=0.036):
                        return (p0x_s + ux_s * u + nx_s * d, y, p0z_s + uz_s * u + nz_s * d)

                    sw_sh = min(0.42, ww * 0.46)
                    gap_s = 0.045
                    y_sh1 = wy0 + wh_base + 0.02
                    for sgn_s in (-1.0, 1.0):
                        ua = uc + sgn_s * (ww * 0.5 + gap_s)
                        ub = ua + sgn_s * sw_sh
                        _add_quad_w(sc, SP(ua, wy0 - 0.01), SP(ub, wy0 - 0.01),
                                    SP(ub, y_sh1), SP(ua, y_sh1), shutter_mat, nw_s)
    # Cycle 8: emit projecting oriel bay on main street face (after face windows so it sits proud)
    if bespoke_house:
        _bespoke_house_dress(sc, bh, faces, idx, roof_kind, bh.wall_mat, trim, roof_surface_mat or (bh.roof_mat if bh.roof_mat in ("roof_slate_de", "roof_clay_de") else "roof_slate_de"))
    if portico:
        _pe = _street_facing_face(sc, faces)
        _stone_portico(sc, faces[_pe], faces[_pe]["L"] * 0.5, bh.plinth_top_y, min(fh - 0.06, 4.2), trim)
    if oriel_specs:
        _or_mat = roof_surface_mat or (bh.roof_mat if bh.roof_mat in ("roof_slate_de", "roof_clay_de") else "roof_slate_de")
        for (_oe, _ouc, _obw, _od, _oy0, _oy1) in oriel_specs:
            if turret and _oe == main_e:
                _ok_t = _oriel_turret(sc, faces[_oe], _ouc, _oy0, _oy1, _obw, _od, bh.wall_mat, trim, _or_mat)
                if not _ok_t:
                    _oriel_bay(sc, faces[_oe], _ouc, _oy0, _oy1, _obw * 0.8, 0.42, bh.wall_mat, trim, _or_mat)
            else:
                _oriel_bay(sc, faces[_oe], _ouc, _oy0, _oy1, _obw, _od, bh.wall_mat, trim, _or_mat)
    # Horizontal string course / floor band (lean 1-quad per face, flush +0.028m)
    if floors >= 2 and maxL >= 7.0:
        for i in range(4):
            fr = faces[i]
            L = fr["L"]
            if L < 3.6:
                continue
            yb = bh.plinth_top_y + fh - 0.10
            _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * (du) + fr["nx"] * 0.028,
                               yb + dv, fr["p0"][1] + fr["uz"] * (du) + fr["nz"] * 0.028)
                              for du, dv in ((0.0, 0.0), (L, 0.0), (L, 0.14), (0.0, 0.14))],
                        "SandstoneTrimDE" if (idx % 3 == 0) else "ConcreteLightDE", (fr["nx"], 0, fr["nz"]))
    # Cycle 5: projecting 3D eave cornice (top soffit + front fascia + drip underside) on
    # detailed / central gable & hip buildings (shadow line under roof overhang)
    if (detailed and roof_kind in ("gable", "hip") and floors >= 2 and maxL >= 7.0
            and (recessed_level >= 1 or idx % 2 == 0)):
        corn_mat = "SandstoneTrimDE" if (idx % 3 == 0) else "ConcreteLightDE"
        c_h = 0.24
        c_out = 0.19
        yc_top = bh.eave_y + 0.02
        for i in range(4):
            fr = faces[i]
            L = fr["L"]
            if L < 3.4:
                continue
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]

            def CP(u, y, d):
                return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

            # front fascia
            _add_quad_w(sc, CP(0.0, yc_top - c_h, c_out), CP(L, yc_top - c_h, c_out),
                        CP(L, yc_top, c_out), CP(0.0, yc_top, c_out), corn_mat, (nx, 0.0, nz))
            # underside soffit (facing down)
            _add_quad_w(sc, CP(0.0, yc_top - c_h, 0.0), CP(L, yc_top - c_h, 0.0),
                        CP(L, yc_top - c_h, c_out), CP(0.0, yc_top - c_h, c_out), corn_mat, (0.0, -1.0, 0.0))
            # thin top lip facing up
            _add_quad_w(sc, CP(0.0, yc_top, c_out), CP(L, yc_top, c_out),
                        CP(L, yc_top + 0.035, c_out - 0.02), CP(0.0, yc_top + 0.035, c_out - 0.02), corn_mat, (0.0, 1.0, 0.0))
    # Residential entry door on the second-longest face (or main face if no shop)
    door_e = None
    for cand in order[1:]:
        if lens[cand] >= 4.6:
            door_e = cand
            break
    if door_e is None and order[2] is not None and lens[order[2]] >= 4.6:
        door_e = order[2]
    if door_e is not None and not did_shop and (idx % 2 == 0):
        fr = faces[door_e]
        L = fr["L"]
        uc = L * 0.5 if idx % 3 else L * 0.30
        _door(sc, fr, uc, bh.plinth_top_y, trim_mat=("stone_wall_de" if bh.wall_mat.startswith("plaster") else "concrete_conc"))
    elif door_e is not None and did_shop and (idx % 2 == 0):
        alt = next((c for c in order[1:] if c != main_e and lens[c] >= 5.0), None)
        if alt is not None:
            fr = faces[alt]
            _door(sc, fr, fr["L"] * 0.72, bh.plinth_top_y, trim_mat="concrete_conc")
    elif detailed and lens[main_e] >= 6.0:
        # street entrance on main face for non-shop buildings on named streets
        fr = faces[main_e]
        _door(sc, fr, fr["L"] * 0.5, bh.plinth_top_y, trim_mat="SandstoneTrimDE", canopy=True)
    # Gable/Bay dormer element on long roof slope for detailed street buildings
    if clutter and detailed and roof_kind in ("gable", "hip") and floors >= 2 and maxL >= 9.5 and (idx % 2 == 0):
        fr = faces[main_e]
        L = fr["L"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        uc = L * (0.36 if idx % 4 == 0 else 0.64)
        dw = 1.9
        yb = bh.eave_y - 0.1
        h_d = min(2.1, max(1.4, bh.roof_h * 0.85))
        dout = min(1.15, bh.roof_h * 0.55)
        clear_pts = [(p0x + ux * (uc + du) + nx * (dout + 0.2), p0z + uz * (uc + du) + nz * (dout + 0.2))
                     for du in (-dw * 0.5, 0.0, dw * 0.5)]
        if _grid_clear_world(clear_pts, margin=0.1, pad=0.1):
            def DP(u, y, d):
                return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
            u0, u1 = uc - dw * 0.5, uc + dw * 0.5
            rmat = roof_surface_mat or bh.roof_mat
            _add_quad_w(sc, DP(u0, yb, 0.0), DP(u1, yb, 0.0), DP(u1, yb + h_d * 0.72, dout), DP(u0, yb + h_d * 0.72, dout),
                        rmat, (nx, 0.8, nz))
            _add_quad_w(sc, DP(u0, yb, 0.0), DP(u0, yb, dout), DP(u0, yb + h_d * 0.72, dout), DP(u0, yb + h_d * 0.72, 0.0),
                        bh.wall_mat, (-ux, 0, -uz))
            _add_quad_w(sc, DP(u1, yb, dout), DP(u1, yb, 0.0), DP(u1, yb + h_d * 0.72, 0.0), DP(u1, yb + h_d * 0.72, dout),
                        bh.wall_mat, (ux, 0, uz))
            _add_tri_w(sc, DP(u0, yb + h_d * 0.72, dout), DP(u1, yb + h_d * 0.72, dout), DP(uc, yb + h_d, dout),
                       bh.wall_mat, (nx, 0.2, nz))
            _add_quad_w(sc, DP(uc - 0.48, yb + 0.22, dout + 0.015), DP(uc + 0.48, yb + 0.22, dout + 0.015),
                        DP(uc + 0.48, yb + h_d * 0.66, dout + 0.015), DP(uc - 0.48, yb + h_d * 0.66, dout + 0.015),
                        "THA7WindowAtlasDE", (nx, 0, nz), uv_rect=(0.05, 0.05, 0.45, 0.95))
    # Cycle 4: street-level projecting entrance portico (2 posts + canopy + gable pediment)
    # on detailed street facades without shopfronts.
    if detailed and (not did_shop) and second_shop is None and lens[main_e] >= 9.0 and (idx % 3 == 1):
        fr = faces[main_e]
        L = fr["L"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        uc_p = L * (0.50 if idx % 2 else 0.36)
        pw = min(2.5, L * 0.24)
        pd = 1.05
        pts_p = [(p0x + ux * (uc_p + du) + nx * (pd + 0.25), p0z + uz * (uc_p + du) + nz * (pd + 0.25)) for du in (-pw * 0.5, 0.0, pw * 0.5)]
        if _grid_clear_world(pts_p, margin=0.1, pad=0.12):
            def PP(u, y, d):
                return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
            y_p = bh.plinth_top_y + min(2.55, fh - 0.35)
            u0p, u1p = uc_p - pw * 0.5, uc_p + pw * 0.5
            # 2 stone/timber porch posts
            yaw_p = math.atan2(uz, ux)
            for du in (u0p + 0.10, u1p - 0.10):
                wx_p, wz_p = PP(du, 0.0, pd - 0.10)[0], PP(du, 0.0, pd - 0.10)[2]
                add_obox_w(sc, wx_p, 0.5 * (bh.plinth_top_y - 0.1 + y_p), wz_p, 0.15, 0.15, y_p - bh.plinth_top_y + 0.1, yaw_p, trim)
            # porch roof slab + soffit + small pediment triangle
            _add_quad_w(sc, PP(u0p - 0.22, y_p, 0.0), PP(u1p + 0.22, y_p, 0.0), PP(u1p + 0.22, y_p + 0.16, pd + 0.25),
                        PP(u0p - 0.22, y_p + 0.16, pd + 0.25), (roof_surface_mat or ("roof_slate_de" if bh.roof_mat == "roof_slate_de" else "roof_clay_de")), (0, 1, 0))
            _add_quad_w(sc, PP(u0p - 0.22, y_p, 0.0), PP(u1p + 0.22, y_p, 0.0), PP(u1p + 0.22, y_p - 0.10, 0.0),
                        PP(u0p - 0.22, y_p - 0.10, 0.0), bh.wall_mat, (0, -1, 0))
            _add_quad_w(sc, PP(u0p - 0.22, y_p - 0.10, pd + 0.25), PP(u1p + 0.22, y_p - 0.10, pd + 0.25),
                        PP(u1p + 0.22, y_p + 0.16, pd + 0.25), PP(u0p - 0.22, y_p + 0.16, pd + 0.25), trim, (nx, 0, nz))
            _add_tri_w(sc, PP(u0p - 0.22, y_p + 0.16, pd + 0.22), PP(u1p + 0.22, y_p + 0.16, pd + 0.22),
                       PP(uc_p, y_p + 0.78, pd + 0.22), bh.wall_mat, (nx, 0, nz))
    # Gable attic windows on short faces
    if clutter and roof_kind == "gable" and attic:
        short_edges = [i for i in range(4) if lens[i] <= 0.75 * maxL and lens[i] >= 4.2]
        for i in short_edges[:2]:
            if idx % 4 == 3:
                continue
            fr = faces[i]
            yc = bh.eave_y + bh.roof_h * 0.30
            ww = min(0.85, fr["L"] * 0.14)
            wh = max(0.55, min(0.85, bh.roof_h * 0.34))
            _window(sc, fr, fr["L"] * 0.5, yc - wh * 0.5, ww, wh, frame_mat=frame_mat, style="min")
    # Roof dormer boxes + chimneys (lean solid boxes in wall-aligned frame)
    if clutter and roof_kind in ("gable", "hip") and floors >= 2 and maxL >= 10.0 and (idx % 3 != 2):
        fr = faces[main_e]
        L = fr["L"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        sh_h = min(1.55, max(0.95, bh.roof_h * 0.62))
        for k_frac in ((0.32, 0.68) if L >= 16.0 else (0.5,)):
            uc = L * k_frac
            d_ins = 1.15
            y0 = bh.eave_y + bh.roof_h * 0.12
            y1 = y0 + sh_h
            qpts = [(p0x + ux * (uc + du) + nx * d_ins, p0z + uz * (uc + du) + nz * d_ins) for du in (-0.62, 0.62)]
            if not _grid_clear_world(qpts, margin=0.1, pad=0.1):
                continue
            # small lean-to dormer box: front + 2 cheeks + sloped/flat top
            def S(u, y, d):
                return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
            _add_quad_w(sc, S(uc - 0.58, y0, d_ins), S(uc + 0.58, y0, d_ins), S(uc + 0.58, y1, d_ins - 0.35), S(uc - 0.58, y1, d_ins - 0.35),
                        "roof_slate_de" if bh.roof_mat == "roof_slate_de" else "roof_clay_de", (nx, 0.7, nz))
            _add_quad_w(sc, S(uc - 0.45, y0 + 0.22, d_ins + 0.015), S(uc + 0.45, y0 + 0.22, d_ins + 0.015),
                        S(uc + 0.45, y1 - 0.16, d_ins - 0.34), S(uc - 0.45, y1 - 0.16, d_ins - 0.34),
                        "THA7WindowAtlasDE", (nx, 0.2, nz), uv_rect=(0.05, 0.05, 0.45, 0.95))
    # Balcony stacks
    if balconies and floors >= 3 and lens[main_e] >= 9.0:
        fr = faces[main_e]
        L = fr["L"]
        ucs = [L * 0.5] if L < 18.0 else [L * 0.34, L * 0.68]
        nfl = 1 if floors <= 4 else 2
        for uc in ucs:
            for fl in range(1, nfl + 1):
                _balcony(sc, fr, uc, bh.plinth_top_y + fl * fh - 0.05, min(2.2, L * 0.22), depth=1.28)
    # Roof clutter (chimneys / HVAC) placed at roof-ridge center line for gable/hip
    if clutter:
        fr0 = faces[0]
        fr1 = faces[1]
        ob = rect_obb([(fr["p0"][0], fr["p0"][1]) for fr in faces])
        cx, cz = ob["cx"], ob["cz"]
        rmat_roof = roof_surface_mat or ("roof_slate_de" if bh.roof_mat == "roof_slate_de" else "roof_clay_de")
        if roof_kind == "flat":
            if lens[main_e] * lens[order[2]] > 120.0 and idx % 3 == 0:
                ytop = bh.eave_y + 0.55
                add_obox_w(sc, cx, ytop + 0.52, cz, 2.4, 1.8, 1.04, math.atan2(ob["uz"], ob["ux"]), "plaster_grey_de")
                if idx % 2 == 0 and lens[main_e] > 18.0:
                    add_obox_w(sc, cx + 2.6, ytop + 0.34, cz, 4.2, 1.5, 0.68, math.atan2(ob["uz"], ob["ux"]), "GalvSteelDE")
        else:
            if idx % 2 == 0:
                yaw_o = math.atan2(ob["uz"], ob["ux"])
                y0 = bh.eave_y + bh.roof_h * 0.35
                y1 = bh.eave_y + bh.roof_h + 0.68
                c, s_ = math.cos(yaw_o), math.sin(yaw_o)
                off_u = ob["hL"] * (0.28 if idx % 4 == 0 else -0.22)
                chx = cx + off_u * c
                chz = cz + off_u * s_
                add_obox_w(sc, chx, 0.5 * (y0 + y1), chz, 0.64, 0.64, y1 - y0, yaw_o, "brick_red_de", skip_bottom=True)
                if idx % 4 == 1:
                    chx2 = cx - off_u * 0.8 * c
                    chz2 = cz - off_u * 0.8 * s_
                    add_obox_w(sc, chx2, 0.5 * (y0 + y1), chz2, 0.56, 0.56, y1 - y0 - 0.2, yaw_o, "brick_red_de", skip_bottom=True)
            # Cycle 4: roof skylight strips / attic vents on wider pitched roofs
            if maxL >= 11.0 and lens[order[2]] >= 7.5 and (idx % 3 == 0):
                yaw_o = math.atan2(ob["uz"], ob["ux"])
                c, s_ = math.cos(yaw_o), math.sin(yaw_o)
                for frac_s, su_off in ((0.30, 0.25), (0.30, -0.22)):
                    skx = cx + ob["hL"] * su_off * c - ob["hW"] * frac_s * s_
                    skz = cz + ob["hL"] * su_off * s_ + ob["hW"] * frac_s * c
                    y_sk = bh.eave_y + bh.roof_h * 0.72
                    _add_quad_w(sc, (skx - 0.55 * c, y_sk, skz - 0.55 * s_), (skx + 0.55 * c, y_sk, skz + 0.55 * s_),
                                (skx + 0.55 * c, y_sk + 0.03, skz + 0.55 * s_), (skx - 0.55 * c, y_sk + 0.03, skz - 0.55 * s_),
                                "THA7WindowAtlasDE", (0, 1, 0), uv_rect=(0.05, 0.05, 0.45, 0.95))
                    # dark metal skylight frame
                    _add_quad_w(sc, (skx - 0.62 * c, y_sk - 0.01, skz - 0.62 * s_), (skx + 0.62 * c, y_sk - 0.01, skz + 0.62 * s_),
                                (skx + 0.62 * c, y_sk + 0.0, skz + 0.62 * s_), (skx - 0.62 * c, y_sk + 0.0, skz - 0.62 * s_),
                                "plinth_dark_de", (0, 1, 0))
    # Cycle 5: if any true recessed window was drawn, emit walls with real rectangular
    # openings and suppress mapkit's solid flush_faces() so reveals are visible in 3D.
    if any(holes_by_face.get(k) for k in range(4)):
        for i in range(4):
            _emit_wall_face_holes(sc, bh, faces[i], holes_by_face.get(i, []))
        bh._flushed = True
    return did_shop


# ==============================================================================
# Generic LoD2/OSM building
# ==============================================================================
HERO_IDS = {
    "way/193997807", "Building_DEHE06180000xc3a", "Building_DEHE061800016vVk",
    "Building_DEHE06180000YlYQ", "way/193464601", "Building_DEHE06180000xbTl",
    "way/26446457", "way/182259197", "way/191125659", "Building_DEHE06180000xd3R",
    "Building_DEHE06180000xd3U", "way/147964677", "way/186496856", "way/160475946",
    "Building_DEHE06180001aVEI", "Building_DEHE06180000xbUi",
}
SKIP_GENERIC = HERO_IDS
PRIORITY_IDS = {
    # NE street-ref houses around Philosophenweg / Tischbeinstrasse 36
    "way/193464615", "way/193464609", "way/193464617", "way/193464602",
    "way/193464608", "way/193464614", "way/193464605", "way/1223294950",
    # SW / NW tall residential blocks
    "Building_DEHE06180000xcV3", "Building_DEHE06180000xd3n", "Building_DEHE06180000xcUV",
    "Building_DEHE061800018KIT", "Building_DEHE06180001aGCw", "way/160475974",
    "Building_DEHE06180000xnTo", "Building_DEHE06180000xnR3",
}
NEAR_STREETS = {
    "Tischbeinstraße", "Philosophenweg", "Heckerstraße", "Heinrich-Heine-Straße",
    "Schlangenweg", "Terrasse", "Stillingstraße", "Humboldtstraße",
}


def _build_generic_one(sc, bld, idx, corners, style, obbs, seed_block, suffix="",
                       has_shop=False, shop_text=None, shop_bg=(26, 32, 40), shop_aw=None,
                       custom_roof_suppressed=False, roof_h_cap=None):
    (roof, wall_mat, roof_mat, floors, floor_h, win_scale, detailed, want_balc,
     recessed_level, second_shop, roof_surface_mat, portal_trim) = style
    bname = f"ks028_b{seed_block}_{idx:03d}{suffix}"
    _orig_cr = None
    if roof_h_cap is not None and roof in ("gable", "hip"):
        import mapkit.architecture as _mka
        _orig_cr = _mka.BuildingHandle._compute_roof_height
        _cap_v = float(roof_h_cap)
        def _capped_cr(self_bh):
            return min(float(_orig_cr(self_bh)), _cap_v)
        _mka.BuildingHandle._compute_roof_height = _capped_cr
    try:
        bh = sc.add_building(
            footprint_xz=corners, floors=floors, floor_h=round(floor_h, 3),
            roof=roof, roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=0.65,
            mask=False, collider=True, name=bname,
        )
    finally:
        if _orig_cr is not None:
            import mapkit.architecture as _mka
            _mka.BuildingHandle._compute_roof_height = _orig_cr
    obbs.append(rect_obb(corners))
    dress_building(
        sc, bh, idx + seed_block * 17 + (5 if suffix else 0), roof_kind=roof, has_shop=has_shop,
        shop_text=shop_text, shop_bg=shop_bg, shop_aw=shop_aw, balconies=want_balc,
        win_scale=win_scale, detailed=detailed, recessed_level=recessed_level,
        second_shop=second_shop, roof_surface_mat=roof_surface_mat, portal_trim=portal_trim,
        clutter=(not custom_roof_suppressed),
        deep_shop=(recessed_level >= 2), oriel=(str(bld.get("id", "")) in ORIEL_IDS),
        double_oriel=(str(bld.get("id", "")) in DOUBLE_ORIEL_IDS),
        turret=(str(bld.get("id", "")) in TURRET_IDS),
        portico=(str(bld.get("id", "")) in PORTICO_IDS),
        bespoke_house=(str(bld.get("id", "")) in BESPOKE_HOUSE_IDS),
    )
    return bh


def _build_garage_one(sc, bld, idx, corners, obbs, seed_block, roof_mat="roof_metal_de"):
    """Cycle 4: low single-storey garage / carport block with sectional steel doors."""
    bname = f"ks028_b{seed_block}_{idx:03d}"
    bh = sc.add_building(
        footprint_xz=corners, floors=1, floor_h=2.55, roof="flat", roof_mat=roof_mat,
        wall_mat="plaster_grey_de", plinth_h=0.35, mask=False, collider=True, name=bname,
    )
    obbs.append(rect_obb(corners))
    faces = [bh.faces[str(i)] for i in range(4)]
    order = sorted(range(4), key=lambda i: -faces[i]["L"])
    main_e = order[0]
    fr = faces[main_e]
    L = fr["L"]
    ym = bh.plinth_top_y
    # 1-2 garage sectional doors facing the access lane
    nd = max(1, min(2, int(round(L / 5.2))))
    dw = min(2.7, (L - 1.0) / nd - 0.4)
    for k in range(nd):
        uc = (k + 0.5) * L / nd
        u0, u1 = uc - dw * 0.5, uc + dw * 0.5
        _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * (u0 + du) + fr["nx"] * 0.04,
                           ym + 0.05 + dv, fr["p0"][1] + fr["uz"] * (u0 + du) + fr["nz"] * 0.04)
                          for du, dv in ((0.0, 0.0), (dw, 0.0), (dw, 2.12), (0.0, 2.12))],
                    "GarageDoorSteelDE", (fr["nx"], 0, fr["nz"]))
        # lintel band over each door
        _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * (u0 - 0.08 + du) + fr["nx"] * 0.03,
                           ym + 2.14 + dv, fr["p0"][1] + fr["uz"] * (u0 - 0.08 + du) + fr["nz"] * 0.03)
                          for du, dv in ((0.0, 0.0), (dw + 0.16, 0.0), (dw + 0.16, 0.13), (0.0, 0.13))],
                    "ConcreteLightDE", (fr["nx"], 0, fr["nz"]))
    return bh


def _infer_stale_height(bld, h_raw, poly_ar, ar):
    """Cycle 7: infer realistic 3-4 storey height for LoD2 part records stuck at the 3.2 m stale
    minimum whose matched OSM polygon is a large multi-storey footprint (e.g. xcVk 204 m2 /
    lod 10 m2, levels 3). Keeps true low bungalows (explicit levels=1 or area_m2 >= 140 with
    h >= 3.8) low so the Cycle 6 flat-roof spike guard still applies to them."""
    t = str(bld.get("building_type") or "").lower()
    if t in ("garages", "shed", "roof", "garage"):
        return h_raw, False
    if h_raw > 4.5 or poly_ar < 80.0:
        return h_raw, False
    lv = bld.get("levels")
    n_lv = None
    try:
        if lv is not None:
            n_lv = int(round(float(lv)))
    except Exception:
        n_lv = None
    if n_lv is not None and n_lv <= 1:
        return h_raw, False
    ratio = ar / max(poly_ar, 1.0)
    is_stale = (poly_ar >= 250.0) or (ratio < 0.45) or (n_lv is not None and n_lv >= 2)
    if not is_stale:
        return h_raw, False
    if n_lv is not None and n_lv >= 2:
        n_fl = n_lv
    else:
        if t in ("apartments", "yes", "detached") and poly_ar >= 180.0:
            n_fl = 4
        elif t in ("apartments", "yes"):
            n_fl = 3
        else:
            n_fl = 2
    n_fl = max(2, min(5, n_fl))
    return max(9.0, 0.65 + n_fl * 3.05 + 2.6), True


def build_generic(sc, bld, idx, srect, obbs, shop_ids, seed_block=0, split_excess_min=1.16, split_area_rule=True,
                  center=False, recessed_all=False):
    cx0, cz0 = float(bld["cx"]), float(bld["cz"])
    if not (srect[0] <= cx0 <= srect[1] and srect[2] <= cz0 <= srect[3]):
        return None
    ar = float(bld.get("area_m2") or 0)
    t = str(bld.get("building_type") or "").lower()
    poly = bld.get("polygon_world") or []
    poly_ar = poly_area(poly) if len(poly) >= 3 else 0.0
    if poly_ar < 5.0:
        return None
    sr0 = (srect[0] - 0.05, srect[1] + 0.05, srect[2] - 0.05, srect[3] + 0.05)
    is_garage = t in ("garages", "shed", "roof", "garage")
    if is_garage or ar < 10.0:
        # Cycle 4: low garage rows / annexes now modeled with steel sectional doors
        if is_garage:
            gp = pick_rect(FSB, poly, sr0, min_area=18.0, min_w=2.2,
                           pads=(0.40, 0.28, 0.18, 0.12, 0.08, 0.05),
                           factors=(1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.76, 0.72, 0.68, 0.64, 0.60, 0.56, 0.52, 0.48, 0.44, 0.40, 0.36, 0.32, 0.28))
            if gp is None:
                gp = pick_rect_or_poly(FSB, poly, sr0, min_area=18.0)
            if gp is None:
                return None
            return _build_garage_one(sc, bld, idx, gp, obbs, seed_block,
                                     roof_mat="roof_metal_de" if idx % 2 else "concrete_conc")
        # tiny annex/outbuilding: rebuild as small flat-roofed utility block (Cycle 6: down to 5 m2
        # so the previously skipped 5.9 m2 annex Building_DEHE06180000xnUa is recovered)
        if poly_ar >= 5.0:
            gp = pick_rect(FSB, poly, sr0, min_area=4.5, min_w=1.8,
                           pads=(0.40, 0.28, 0.18, 0.12, 0.08, 0.05, 0.02, 0.0),
                           factors=(1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.76, 0.72, 0.68, 0.64, 0.60, 0.56, 0.52, 0.48, 0.44, 0.40, 0.36, 0.32, 0.28, 0.22, 0.16))
            if gp is None:
                gp = pick_rect_or_poly(FSB, poly, sr0, min_area=4.0)
            if gp is None:
                return None
            h_t = max(3.0, float(bld.get("height_m") or 6.0))
            fl_t = max(1, min(3, int(round((h_t - 0.65 - 0.55) / 3.0))))
            fh_t = max(2.55, min(3.55, (h_t - 0.65 - 0.55) / fl_t))
            roof, wall_mat, roof_mat = "flat", "plaster_grey_de", "concrete_conc"
            wall_mat = ["plaster_grey_de", "plaster_warm_de", "plaster_cream_de"][idx % 3]
            style = (roof, wall_mat, roof_mat, fl_t, fh_t, 1.0, False, False, 0, None, None, "ConcreteLightDE")
            return _build_generic_one(sc, bld, idx, gp, style, obbs, seed_block, suffix="")
        return None
    h_raw = float(bld.get("height_m") or 9.8)
    h_raw, _stale_h = _infer_stale_height(bld, h_raw, poly_ar, ar)
    h = max(4.0, h_raw)
    picked = pick_rect(FSB, poly, sr0, min_area=10.0, min_w=2.8,
                       pads=(0.45, 0.32, 0.22, 0.14, 0.08, 0.05),
                       factors=(1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.76, 0.72, 0.68, 0.64, 0.60, 0.56, 0.52, 0.48, 0.44, 0.40, 0.36, 0.32, 0.28))
    if picked is None:
        # edge-clipped / skewed long thin buildings that fail strict pick_rect
        picked = pick_rect_or_poly(FSB, poly, sr0, min_area=14.0)
    if picked is None:
        # Cycle 6: buildings straddling the block seam (centroid in this block, mass crossing the
        # clip line) recover via a small clip extension across the seam (fixes Building_DEHE06180000tndH)
        sr_ext = (srect[0] - 6.5, srect[1] + 6.5, srect[2] - 6.5, srect[3] + 6.5)
        picked = pick_rect(FSB, poly, sr_ext, min_area=10.0, min_w=2.8,
                           pads=(0.45, 0.32, 0.22, 0.14, 0.08, 0.05),
                           factors=(1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.76, 0.72, 0.68, 0.64, 0.60, 0.56, 0.52, 0.48, 0.44, 0.40, 0.36, 0.32, 0.28))
        if picked is None:
            picked = pick_rect_or_poly(FSB, poly, sr_ext, min_area=10.0)
    if picked is None:
        return None
    corners = picked
    # Try true multi-wing decomposition for irregular L/U/stepped footprints (Cycle 4:
    # exact planar decomposition in OBB frame supports 2-3 wings and handles deep notches).
    wing_rects = None
    if poly_ar >= 60.0 and len(poly) >= 5 and not is_garage:
        try:
            mw = _poly_multiwings(poly, sr0, max_wings=3, min_area=42.0, min_w=4.0, min_fill=0.62)
        except Exception:
            mw = None
        if mw is not None:
            cand_rects = mw[0]
            sum_a = sum(poly_area(r) for r in cand_rects)
            pick_a = poly_area(picked)
            # accept when multi-wing covers more real footprint than the single shrunk OBB
            # (or when its total area is meaningfully closer to the real polygon)
            err_p = abs(pick_a - poly_ar)
            err_s = abs(sum_a - poly_ar)
            if sum_a <= poly_ar * 1.35 and sum_a >= poly_ar * 0.70 and err_s <= err_p * 0.80:
                wing_rects = cand_rects
        if wing_rects is None:
            try:
                sp = split_poly_wings(poly, sr0, excess_min=split_excess_min, area_rule=split_area_rule)
            except Exception:
                sp = None
            if sp is not None:
                cand_rects = sp[0]
                if sum(poly_area(r) for r in cand_rects) < poly_area(picked) * 0.99:
                    wing_rects = cand_rects
    L = math.hypot(corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
    W = math.hypot(corners[3][0] - corners[0][0], corners[3][1] - corners[0][1])
    long_s = max(L, W)
    short_s = min(L, W)
    rshp = str(bld.get("roof_shape") or "").lower()
    rcol = str(bld.get("roof_colour") or "").lower().strip()
    btype_flat = t in ("commercial", "retail", "supermarket", "office", "school",
                       "industrial", "parking", "construction", "public", "hotel",
                       "hospital", "service", "kindergarten", "bridge")
    # Cycle 6: low & wide / stale-height (3.2 m LoD2 part on a large OSM footprint) buildings never
    # get tall red gable spikes; force flat roof and clamp roof_h <= 1.2 m when h <= 4.5 m.
    low_wide = (h_raw <= 4.6 and max(poly_ar, ar) >= 80.0) or (h_raw <= 5.0 and max(poly_ar, ar) >= 150.0)
    if low_wide or "flat" in rshp or btype_flat or h >= 21.5:
        roof = "flat"
    elif any(k in rshp for k in ("hip", "pyramid", "mansard", "round", "saltbox", "side_hipped")):
        roof = "hip"
    elif "gable" in rshp or "skillion" in rshp:
        roof = "gable"
    else:
        roof = "hip" if idx % 4 == 0 else "gable"
    hid = _hash_id(bld["id"])
    # Cycle 4: richer, deterministically stable wall palette (real Weinberg / Suedstadt
    # plaster tones - cream, warm sand, ochre, rose, sage, white, brick) seeded by building id
    PH_WALLS = ["plaster_cream_de", "plaster_warm_de", "plaster_white_de", "plaster_grey_de",
                "plaster_ochre_de", "plaster_rose_de", "brick_sand_de", "brick_red_de", "plaster_sage_de"]
    SOLID_WALLS = ["plaster_ochre_de", "plaster_rose_de", "plaster_sage_de", "plaster_white_de"]
    if roof == "gable":
        roof_h = min(3.4, max(1.4, short_s * 0.29))
        if h_raw <= 5.0:
            roof_h = min(roof_h, 1.2)
        wall_mat_pool = PH_WALLS if (hid % 5 != 4) else SOLID_WALLS
        roof_mat = "roof_clay_de"
        roof_surface_mat = None
    elif roof == "hip":
        roof_h = min(3.2, max(1.3, short_s * 0.27))
        if h_raw <= 5.0:
            roof_h = min(roof_h, 1.2)
        wall_mat_pool = PH_WALLS if (hid % 5 != 3) else SOLID_WALLS
        roof_mat = "roof_clay_de"
        roof_surface_mat = None
    else:
        roof_h = 0.55
        wall_mat_pool = PH_WALLS + ["plaster_grey_de"]
        roof_mat = "concrete_conc" if hid % 4 != 0 else "roof_metal_de"
        roof_surface_mat = None
    wall_mat = wall_mat_pool[hid % len(wall_mat_pool)]
    # Honor OSM building:material if it says brick/stone
    bmat = str(bld.get("building_material") or "").lower()
    if "brick" in bmat:
        wall_mat = "brick_red_de" if hid % 2 else "brick_sand_de"
    elif "stone" in bmat:
        wall_mat = "stone_wall_de"
    # ---- Roof material variation from OSM roof:colour + roof:shape ----
    if roof in ("gable", "hip"):
        if rcol:
            if "red" in rcol or "#a66c68" in rcol:
                roof_mat = "roof_clay_red_de" if hid % 3 != 0 else "roof_clay_rose_de"
            elif "brown" in rcol:
                roof_mat = "roof_clay_brown_de"
            elif "green" in rcol:
                roof_mat = "roof_clay_de" if rcol == "green" else "roof_clay_de"
            elif any(k in rcol for k in ("dark", "anthracite", "black")):
                roof_mat = "roof_slate_dark_de"
            elif any(k in rcol for k in ("light", "white", "silver")):
                roof_mat = "roof_slate_light_de" if hid % 2 else "roof_metal_de"
            else:
                roof_mat = "roof_slate_de" if hid % 3 != 0 else "roof_slate_dark_de"
        else:
            # realistic Kassel Grundzeit mix: ~55% warm red/orange clay, ~45% slate/grey
            if "hip" in rshp or "pyramid" in rshp or "mansard" in rshp:
                roof_mat = "roof_slate_de" if hid % 5 != 0 else "roof_clay_brown_de"
            elif "saltbox" in rshp or "skillion" in rshp:
                roof_mat = "roof_slate_dark_de"
            else:
                roof_mat = ["roof_clay_de", "roof_clay_red_de", "roof_clay_brown_de", "roof_clay_rose_de",
                            "roof_slate_de", "roof_slate_dark_de"][hid % 6]
        roof_surface_mat = roof_mat
    else:
        if rcol:
            if "green" in rcol:
                roof_mat = "roof_metal_green_de"
                roof_surface_mat = "roof_metal_green_de"
            elif "red" in rcol or "brown" in rcol:
                roof_mat = "roof_clay_brown_de"
                roof_surface_mat = roof_mat
            elif any(k in rcol for k in ("grey", "gray", "white", "light")):
                roof_mat = "roof_metal_de"
                roof_surface_mat = roof_mat
            else:
                roof_mat = "concrete_conc"
                roof_surface_mat = "ConcreteLightDE"
        else:
            roof_mat = "concrete_conc" if hid % 4 != 0 else "roof_metal_de"
            roof_surface_mat = "ConcreteLightDE" if hid % 5 == 0 else None
    if roof == "flat":
        fh0 = 3.25 if h > 15 else 3.0
        floors = max(1, min(11, int(round((h - 0.65 - 0.55) / fh0))))
        floor_h = max(2.75, min(3.65, (h - 0.65 - 0.55) / floors))
    else:
        fh0 = 3.0 if h > 8 else 2.85
        floors = max(1, min(8, int(round((h - 0.65 - roof_h) / fh0))))
        floor_h = max(2.65, min(3.55, (h - 0.65 - roof_h) / floors))
    if floors >= 6:
        floors = min(floors, 6) if roof != "flat" else min(floors, 11)
    has_shop = bld["id"] in shop_ids
    shop_text = None
    shop_bg = (26, 32, 40)
    shop_aw = None
    second_shop = None
    if has_shop:
        sn = SHOP_SIGNS[(idx + seed_block) % len(SHOP_SIGNS)]
        shop_text, shop_bg = sn[0], sn[1]
        if center:
            shop_aw = ["AwningRedDE", "AwningGreenDE", "AwningBlueDE", "AwningRedDE"][idx % 4]
        else:
            shop_aw = ["AwningRedDE", "AwningGreenDE", "AwningBlueDE", None][idx % 4]
        # Cycle 5: dense local Suedstadt signage mix on named streets / center corners
        if center or long_s >= 12.0:
            sign_cycle = ["B\u00c4CKEREI", "APOTHEKE", "FRISEUR", "CAF\u00c9", "BLUMEN",
                          "BUCHHANDLUNG", "GETR\u00c4NKE", "KONDITOREI", "TISCHBEIN OPTIK"]
            shop_text = sign_cycle[(idx + seed_block * 3) % len(sign_cycle)]
            shop_bg = (26, 32, 40)
        # Cycle 4/5: dual-face corner shopfront on commercial corners
        if floors >= 2 and long_s >= 10.0 and short_s >= 7.5 and (hid % 2 == 0 or center):
            sn2 = SHOP_SIGNS[(idx + seed_block + 3) % len(SHOP_SIGNS)]
            sn2_txt = sn2[0] if center else ("CAF\u00c9" if idx % 2 else "B\u00c4CKEREI")
            sk2 = sc.mat_bank.make_shop_sign_tex(sn2_txt, bg_rgb=sn2[1], fg_rgb=(246, 244, 238))
            second_shop = (sk2, shop_aw if center else "AwningGreenDE")
    # Explicit named shops for central streets and local commercial corners
    named_shops = {
        "way/160475946": ("TISCHBEIN OPTIK", (24, 32, 44), "AwningBlueDE"),
        "way/193464608": ("B\u00c4CKEREI", (46, 30, 22), "AwningRedDE"),
        "way/193464615": ("CAF\u00c9", (74, 44, 28), "AwningGreenDE"),
        "way/193464617": ("APOTHEKE", (176, 24, 28), "AwningRedDE"),
        "way/193464614": ("FRISEUR", (28, 62, 112), "AwningBlueDE"),
        "way/193464609": ("BUCHHANDLUNG", (60, 34, 82), None),
        "way/193464602": ("BLUMEN", (30, 92, 54), "AwningGreenDE"),
        "way/1223294950": ("GETR\u00c4NKE", (116, 34, 28), "AwningRedDE"),
        "Building_DEHE06180000xnZy": ("KONDITOREI", (116, 62, 34), "AwningRedDE"),
        "Building_DEHE06180000tnj8": ("BLUMEN", (30, 92, 54), "AwningGreenDE"),
        "way/193464612": ("B\u00c4CKEREI", (46, 30, 22), "AwningRedDE"),
        "way/193464610": ("FRISEUR", (28, 62, 112), "AwningBlueDE"),
        "way/193464616": ("APOTHEKE", (176, 24, 28), "AwningRedDE"),
        # Cycle 7: named shopfronts + awnings on secondary Tischbeinstraße / Philosophenweg corners
        "way/251624810": ("B\u00c4CKEREI", (46, 30, 22), "AwningRedDE"),
        "way/162154494": ("FRISEUR", (28, 62, 112), "AwningBlueDE"),
        "way/162154491": ("GETR\u00c4NKE", (116, 34, 28), "AwningRedDE"),
        "way/250578169": ("BLUMEN", (30, 92, 54), "AwningGreenDE"),
        "way/160441630": ("TISCHBEIN OPTIK", (24, 32, 44), "AwningBlueDE"),
        "way/203251504": ("CAF\u00c9", (74, 44, 28), "AwningRedDE"),
        "way/193997786": ("APOTHEKE", (176, 24, 28), "AwningRedDE"),
        "way/106736415": ("BUCHHANDLUNG", (60, 34, 82), "AwningGreenDE"),
        "way/106736416": ("KONDITOREI", (116, 62, 34), "AwningRedDE"),
        "way/191125663": ("APOTHEKE", (176, 24, 28), "AwningRedDE"),
        "way/191125662": ("STUDIO", (34, 34, 40), "AwningBlueDE"),
        "way/191125661": ("FRISEUR", (28, 62, 112), "AwningBlueDE"),
    }
    if bld["id"] in named_shops:
        nt_, nbg_, naw_ = named_shops[bld["id"]]
        shop_text, shop_bg, shop_aw = nt_, nbg_, naw_
        has_shop = True
        if floors >= 2 and short_s >= 7.5:
            sec_named = [
                ("AUGENOPTIK", (24, 32, 44), "AwningBlueDE"),
                ("CAF\u00c9", (74, 44, 28), "AwningGreenDE"),
                ("B\u00c4CKEREI", (46, 30, 22), "AwningRedDE"),
            ][hid % 3]
            sk2 = sc.mat_bank.make_shop_sign_tex(sec_named[0], bg_rgb=sec_named[1], fg_rgb=(246, 244, 238))
            second_shop = (sk2, sec_named[2])
    want_balc = (floors >= 3 and ar >= 110 and roof != "flat" and bld["id"] not in shop_ids
                 and (hid % 4 == 1))
    win_scale = 0.88 if floors >= 6 else 1.0
    detailed = (roof != "flat" or ar >= 180.0)
    # ---- Cycle 5: recessed 3D window reveals on street-facing / prominent buildings ----
    # Tiered by visual importance & vertex budget:
    #   3 = key central / NE Philosophenweg + Tischbein + Suedstadt street heroes: fl 0-2 reveals
    #       plus second street face reveals + true wall openings
    #   2 = center blocks & prominent named-street facades: fl 0 full + fl 1 compact
    #   1 = all other detailed gable/hip buildings >= 2 floors (compact reveal on fl 0)
    #   0 = small/low buildings
    is_center_blk = center
    KEY_STREET_IDS = {
        "way/193464608", "way/193464615", "way/193464609", "way/193464617",
        "way/193464614", "way/193464602", "way/193464605", "way/193464612",
        "way/193464616", "way/193464610", "way/193464607", "way/193464611",
        "way/191125657", "way/191125658", "way/1223294950", "way/160475974",
        "Building_DEHE06180001aGCw", "Building_DEHE06180000xnZy", "Building_DEHE06180000xnSO",
        "Building_DEHE06180000xnTi", "way/160475946",
    }
    # Cycle 6: 12 prominent secondary-street houses promoted to full fl0-2 wall-hole reveals
    # (Emilienstrasse, Terrasse, Schlangenweg, Heckerstrasse, Esmarchstrasse, Amalienstrasse, Rubensstrasse)
    SECONDARY_STREET_IDS = {
        "way/251456480", "Building_DEHE06180000xd3n", "way/191141530",
        "way/160435242", "way/160435837", "way/197654247",
        "Building_DEHE06180000xnSa", "way/191125660", "way/191141548",
        "way/194225572", "Building_DEHE06180000xnTE", "way/139717156",
    }
    is_key_reveal = (bld["id"] in KEY_STREET_IDS) or (bld["id"] in SECONDARY_STREET_IDS)
    if is_key_reveal and floors >= 2:
        recessed_level = 3
    elif is_center_blk and roof != "flat" and floors >= 2:
        recessed_level = 2 if (floors >= 3 and long_s >= 9.5) else 1
    elif is_center_blk and floors >= 2:
        recessed_level = 2 if (floors >= 3 and long_s >= 10.0) else 1
    elif detailed and floors >= 2 and long_s >= 9.0 and (recessed_all or hid % 3 == 0):
        recessed_level = 2 if (recessed_all and floors >= 3 and long_s >= 10.0 and (hid % 2 == 0 or long_s >= 12.0)) else 1
    else:
        recessed_level = 0
    if roof == "flat" and not is_center_blk and not is_key_reveal:
        recessed_level = 0
    portal_trim = "SandstoneTrimDE" if wall_mat.startswith("plaster") else "ConcreteLightDE"
    style = (roof, wall_mat, roof_mat, floors, floor_h, win_scale, detailed, want_balc,
             recessed_level, second_shop, roof_surface_mat, portal_trim)
    roof_h_cap = 1.2 if (h_raw <= 4.5 and roof in ("gable", "hip")) else None
    if wing_rects is not None:
        # Cycle 5: merge multi-wing roofs into a single continuous hip roof across all valid wings
        valid_wings = []
        for rc in wing_rects:
            Lw = math.hypot(rc[1][0] - rc[0][0], rc[1][1] - rc[0][1])
            Ww = math.hypot(rc[3][0] - rc[0][0], rc[3][1] - rc[0][1])
            if min(Lw, Ww) >= 4.0 and poly_area(rc) >= 42.0:
                valid_wings.append(rc)
        use_union_roof = (roof in ("gable", "hip") and len(valid_wings) >= 2)
        bh = None
        if use_union_roof:
            # build wings with individual mapkit roofs suppressed, then emit ONE continuous
            # union hip roof across all wings (eliminates awkward abutting gables)
            import mapkit.architecture as _mka
            orig_build_roof = _mka.BuildingHandle._build_roof
            saved_roofs = []

            def _noop_roof(self_bh):
                saved_roofs.append(None)
                return None
            wing_bhs = []
            wing_styles = []
            # Cycle 7/9: equalize per-wing eave heights on sloped terrain by adjusting wing floor_h
            # and (for steep spans) per-wing floor counts via `_equalize_wing_eaves`.
            wing_floor_hs = []
            wing_floors = []
            try:
                from mapkit.terrain_math import footprint_min_ground_y as _fmg
                g_est = []
                for rc in valid_wings:
                    cx_w = sum(p[0] for p in rc) / 4.0
                    cz_w = sum(p[1] for p in rc) / 4.0
                    gm = float(_fmg(sc.fsb, cx_w, cz_w, footprint_r=1.0))
                    for p_w in rc:
                        gm = min(gm, float(_fmg(sc.fsb, float(p_w[0]), float(p_w[1]), footprint_r=0.8)))
                    for i_w in range(4):
                        a_w = rc[i_w]; b_w = rc[(i_w + 1) % 4]
                        gm = min(gm, float(_fmg(sc.fsb, 0.5 * (a_w[0] + b_w[0]), 0.5 * (a_w[1] + b_w[1]), footprint_r=0.8)))
                    g_est.append(gm)
                plan_steep = _equalize_wing_eaves(g_est, floors, floor_h, max_eave_span=0.40)
                if plan_steep is not None:
                    wing_floors = [pf[0] for pf in plan_steep]
                    wing_floor_hs = [pf[1] for pf in plan_steep]
                else:
                    base_eaves = sorted(g + 0.65 + floors * floor_h for g in g_est)
                    tgt_eave = sum(base_eaves) / float(len(base_eaves))
                    for g_w in g_est:
                        fh_w = (tgt_eave - 0.65 - g_w) / max(1, floors)
                        wing_floor_hs.append(max(1.90, min(4.60, fh_w)))
            except Exception:
                wing_floor_hs = []
                wing_floors = []
            try:
                _mka.BuildingHandle._build_roof = _noop_roof
                # try drafting a wing; if this wing has true recessed holes, wall emission
                # needs the real roof type while mapkit roof geometry stays suppressed
                for k, rc in enumerate(valid_wings):
                    st_u = list(style)
                    st_u[0] = "hip"
                    if wing_floors and k < len(wing_floors):
                        st_u[3] = int(wing_floors[k])
                    if wing_floor_hs and k < len(wing_floor_hs):
                        st_u[4] = round(wing_floor_hs[k], 3)
                    bhk = _build_generic_one(sc, bld, idx, rc, tuple(st_u), obbs, seed_block,
                                             suffix=("" if k == 0 else ("_b" if k == 1 else "_c")),
                                             has_shop=(has_shop and k == 0), shop_text=shop_text,
                                             shop_bg=shop_bg, shop_aw=(shop_aw if k == 0 else (second_shop[1] if second_shop else None)),
                                             custom_roof_suppressed=True, roof_h_cap=roof_h_cap)
                    if bhk is not None:
                        wing_bhs.append(bhk)
                        wing_styles.append(st_u)
                        bh = bhk
            except Exception as exc:
                print("  [warn] union roof wing build:", exc, flush=True)
            finally:
                _mka.BuildingHandle._build_roof = orig_build_roof
            union_ok = False
            if len(wing_bhs) >= 2:
                eave_vals = sorted(b.eave_y for b in wing_bhs)
                eave_span = eave_vals[-1] - eave_vals[0]
                eave_med = eave_vals[len(eave_vals) // 2]
                min_span = min(min(math.hypot(r[1][0]-r[0][0], r[1][1]-r[0][1]),
                                   math.hypot(r[3][0]-r[0][0], r[3][1]-r[0][1])) for r in valid_wings)
                tgt_roof_h = min(3.3, max(1.5, min_span * 0.28))
                if eave_span <= 0.40:
                    ch_specs = [("brick_red_de" if (idx + k_c) % 2 == 0 else "plaster_grey_de", 0.62, 1.05)
                                for k_c in range(2 if len(valid_wings) >= 3 else 1)]
                    ures = _emit_union_hip_roof(sc, valid_wings, eave_med, tgt_roof_h,
                                                roof_surface_mat or roof_mat, overhang=0.28,
                                                chimneys=ch_specs)
                    union_ok = ures is not None
            try:
                print(f"  [union] {bld.get('id','')} wings={len(valid_wings)} eave_span={eave_span:.2f} union_ok={union_ok}", flush=True)
            except Exception:
                pass
            if not union_ok and wing_bhs:
                # fallback: emit per-wing pitched roofs via _build_pitched_roof (does NOT reset
                # _flushed walls with holes) + eave fascia bands
                for b_w, st_w in zip(wing_bhs, wing_styles):
                    try:
                        b_w.roof = roof
                        b_w.roof_mat = st_w[2]
                        b_w.roof_h = b_w._compute_roof_height()
                        b_w._build_pitched_roof(b_w.eave_y, hip=(roof == "hip"), overhang=0.28)
                        for i_f in range(b_w.n_edges):
                            fr_f = b_w.faces[str(i_f)]
                            _add_quad_w(sc, (fr_f["p0"][0] + fr_f["nx"] * 0.07, b_w.eave_y - 0.14, fr_f["p0"][1] + fr_f["nz"] * 0.07),
                                        (fr_f["p0"][0] + fr_f["ux"] * fr_f["L"] + fr_f["nx"] * 0.07, b_w.eave_y - 0.14, fr_f["p0"][1] + fr_f["uz"] * fr_f["L"] + fr_f["nz"] * 0.07),
                                        (fr_f["p0"][0] + fr_f["ux"] * fr_f["L"] + fr_f["nx"] * 0.07, b_w.eave_y, fr_f["p0"][1] + fr_f["uz"] * fr_f["L"] + fr_f["nz"] * 0.07),
                                        (fr_f["p0"][0] + fr_f["nx"] * 0.07, b_w.eave_y, fr_f["p0"][1] + fr_f["nz"] * 0.07),
                                        "plinth_dark_de", (fr_f["nx"], 0.0, fr_f["nz"]))
                    except Exception as exc:
                        print("  [warn] wing roof fallback:", exc, flush=True)
            return bh
        for k, rc in enumerate(valid_wings):
            bh = _build_generic_one(sc, bld, idx, rc, style, obbs, seed_block,
                                    suffix=("" if k == 0 else ("_b" if k == 1 else "_c")),
                                    has_shop=(has_shop and k == 0), shop_text=shop_text,
                                    shop_bg=shop_bg, shop_aw=(shop_aw if k == 0 else (second_shop[1] if second_shop else None)),
                                    roof_h_cap=roof_h_cap)
        return bh
    return _build_generic_one(sc, bld, idx, corners, style, obbs, seed_block, suffix="",
                              has_shop=has_shop, shop_text=shop_text, shop_bg=shop_bg, shop_aw=shop_aw,
                              roof_h_cap=roof_h_cap)


# ==============================================================================

def _tower(sc, cx, cz, size, yaw, shaft_h, spire_h, wall_mat, spire_mat, name,
           clock=False, louver=True, finial_mat="BrassStolpersteinDE", obbs=None, angel=False):
    c, s = math.cos(yaw), math.sin(yaw)
    hs = size * 0.5

    def P(lx, lz):
        return (cx + lx * c - lz * s, cz + lx * s + lz * c)

    fp = [P(-hs, -hs), P(hs, -hs), P(hs, hs), P(-hs, hs)]
    # verify clear
    chk = pick_rect(FSB, fp, (cx - hs - 0.5, cx + hs + 0.5, cz - hs - 0.5, cz + hs + 0.5),
                    min_area=size * size * 0.45, min_w=size * 0.6, pads=(0.40, 0.28, 0.18, 0.12, 0.08),
                    factors=(1.0, 0.94, 0.88, 0.82, 0.76, 0.70, 0.62))
    if chk is None:
        print(f"  [warn] tower {name} failed clearance; using nominal rect", flush=True)
        corners = fp
    else:
        corners = chk
    bh = sc.add_building(
        footprint_xz=corners, floors=1, floor_h=max(3.0, shaft_h - 0.7),
        roof="flat", roof_mat=wall_mat, wall_mat=wall_mat, plinth_h=0.7,
        mask=False, collider=True, name=name,
    )
    if obbs is not None:
        obbs.append(rect_obb(corners))
    top_y = bh.eave_y
    base_y = bh.plinth_top_y
    # shaft height string courses + corner pilaster strips
    for i in range(4):
        fr = bh.faces[str(i)]
        L = fr["L"]
        if L < 2.4:
            continue
        # top frieze band under cornice
        _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * du + fr["nx"] * 0.03,
                           top_y - 0.55 + dv, fr["p0"][1] + fr["uz"] * du + fr["nz"] * 0.03)
                          for du, dv in ((0.0, 0.0), (L, 0.0), (L, 0.32), (0.0, 0.32))],
                    "SandstoneTrimDE", (fr["nx"], 0, fr["nz"]))
        # mid string course
        ym_s = base_y + (top_y - base_y) * 0.56
        _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * du + fr["nx"] * 0.03,
                           ym_s + dv, fr["p0"][1] + fr["uz"] * du + fr["nz"] * 0.03)
                          for du, dv in ((0.0, 0.0), (L, 0.0), (L, 0.20), (0.0, 0.20))],
                    "SandstoneTrimDE", (fr["nx"], 0, fr["nz"]))
        # belfry pointed-arch louvered openings
        if louver and L >= 2.4:
            for k in (-0.22, 0.22):
                uc = L * 0.5 + k * L
                ww = min(0.62, L * 0.19)
                yb = top_y - 3.95
                ys = yb + 1.75
                ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                p0x, p0z = fr["p0"]

                def TP(u, y, d=0.03):
                    return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

                _add_quad_w(sc, TP(uc - ww * 0.5 - 0.09, yb - 0.08), TP(uc + ww * 0.5 + 0.09, yb - 0.08),
                            TP(uc + ww * 0.5 + 0.09, ys), TP(uc - ww * 0.5 - 0.09, ys), "SandstoneTrimDE", (nx, 0, nz))
                _add_tri_w(sc, TP(uc - ww * 0.5 - 0.09, ys), TP(uc + ww * 0.5 + 0.09, ys), TP(uc, ys + ww * 0.62),
                           "SandstoneTrimDE", (nx, 0, nz))
                _add_quad_w(sc, TP(uc - ww * 0.5, yb, 0.045), TP(uc + ww * 0.5, yb, 0.045),
                            TP(uc + ww * 0.5, ys, 0.045), TP(uc - ww * 0.5, ys, 0.045),
                            "SpandrelPanelDE", (nx, 0, nz), uv_rect=(0.05, 0.05, 0.95, 0.95))
                _add_tri_w(sc, TP(uc - ww * 0.5, ys, 0.045), TP(uc + ww * 0.5, ys, 0.045), TP(uc, ys + ww * 0.58, 0.045),
                           "SpandrelPanelDE", (nx, 0, nz))
        if clock and i % 2 == 0:
            yc = top_y - 5.85
            _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * (L * 0.5 + du) + fr["nx"] * 0.03,
                               yc + dv, fr["p0"][1] + fr["uz"] * (L * 0.5 + du) + fr["nz"] * 0.03)
                              for du, dv in ((-0.70, -0.70), (0.70, -0.70), (0.70, 0.70), (-0.70, 0.70))],
                        "SandstoneTrimDE", (fr["nx"], 0, fr["nz"]))
            add_disc_wall(sc, fr, L * 0.5, yc, 0.54, "THA7WindowAtlasDE", segs=12, d=0.042)
            add_disc_wall(sc, fr, L * 0.5, yc, 0.50, "WhiteFrameDE", segs=12, d=0.048)
            # clock hands (dark L)
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            uc = L * 0.5

            def CP(u, y, d=0.054):
                return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

            _add_quad_w(sc, CP(uc - 0.025, yc, 0.054), CP(uc + 0.025, yc, 0.054),
                        CP(uc + 0.025, yc + 0.38, 0.054), CP(uc - 0.025, yc + 0.38, 0.054), "plinth_dark_de", (nx, 0, nz))
            _add_quad_w(sc, CP(uc - 0.02, yc, 0.054), CP(uc + 0.27, yc - 0.02, 0.054),
                        CP(uc + 0.27, yc + 0.04, 0.054), CP(uc - 0.02, yc + 0.04, 0.054), "plinth_dark_de", (nx, 0, nz))
    # cornice ring
    add_obox_w(sc, cx, top_y + 0.22, cz, size + 0.56, size + 0.56, 0.42, yaw, "SandstoneTrimDE")
    # pyramid spire
    sp_base = top_y + 0.42
    add_pyramid_w(sc, cx, cz, sp_base, sp_base + spire_h, size + 0.12, size + 0.12, yaw, spire_mat)
    # 4 lucarnes (small gabled spire dormers) around spire base
    half = (size + 0.12) * 0.5
    for k in range(4):
        ang = yaw + k * math.pi * 0.5
        nx_, nz_ = -math.sin(ang), math.cos(ang)
        tx_, tz_ = math.cos(ang), math.sin(ang)
        lx = cx + nx_ * half
        lz = cz + nz_ * half
        lw, lh = 0.52, 1.35
        p_bl = (lx - tx_ * lw, sp_base + 0.15, lz - tz_ * lw)
        p_br = (lx + tx_ * lw, sp_base + 0.15, lz + tz_ * lw)
        p_tr = (lx + tx_ * lw * 0.65, sp_base + 0.15 + lh, lz + tz_ * lw * 0.65)
        p_tl = (lx - tx_ * lw * 0.65, sp_base + 0.15 + lh, lz - tz_ * lw * 0.65)
        apex = (lx + nx_ * 0.22, sp_base + 0.15 + lh + 0.45, lz + nz_ * 0.22)
        _add_quad_w(sc, p_bl, p_br, p_tr, p_tl, "plinth_dark_de", (nx_, 0.1, nz_))
        _add_quad_w(sc, (p_bl[0], p_bl[1], p_bl[2]), (p_bl[0] + nx_ * 0.55, p_bl[1], p_bl[2] + nz_ * 0.55),
                    (apex[0], apex[1] - 0.2, apex[2]), p_tl, spire_mat, (nx_ - tx_, 0.7, nz_ - tz_))
    # finial + cross (or gold angel silhouette for LDS spire)
    top_s = sp_base + spire_h
    add_cyl_w(sc, cx, cz, top_s - 0.12, top_s + 1.35, 0.06, finial_mat, segs=6, cap_top=True)
    add_box_w(sc, cx - 0.34, cx + 0.34, top_s + 0.70, top_s + 0.82, cz - 0.05, cz + 0.05, finial_mat)
    add_box_w(sc, cx - 0.05, cx + 0.05, top_s + 0.46, top_s + 1.05, cz - 0.05, cz + 0.05, finial_mat)
    if angel:
        # bright gold trumpet/sentinel figure at spire apex
        add_obox_w(sc, cx, top_s + 1.62, cz, 0.28, 0.22, 0.78, yaw, finial_mat)
        add_obox_w(sc, cx, top_s + 2.04, cz, 0.22, 0.20, 0.24, yaw, finial_mat)
        add_obox_w(sc, cx + 0.25 * math.cos(yaw), top_s + 1.78, cz + 0.25 * math.sin(yaw), 0.78, 0.08, 0.10, yaw - 0.35, finial_mat)
    return bh, corners


def _polygonal_apse(sc, fr, uc, y_base, y_eave, half_w, depth, wall_mat, roof_mat, trim_mat="SandstoneTrimDE"):
    """Cycle 17: 5-facet half-octagon polygonal choir apse projecting from a church gable end
    (true wall offset with its own walls, faceted roof, 3 tall lancet windows and plinth belt)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    plan_local = [
        (-half_w, 0.02), (-half_w * 0.84, depth * 0.55), (-half_w * 0.42, depth * 0.92),
        (half_w * 0.42, depth * 0.92), (half_w * 0.84, depth * 0.55), (half_w, 0.02),
    ]
    plan = [(uc + pu, pd) for (pu, pd) in plan_local]
    chk = [P(u, 0.0, d) for (u, d) in plan[1:-1]] + [P(plan[2][0], 0.0, plan[2][1]), P(plan[3][0], 0.0, plan[3][1])]
    if not _grid_clear_world([(q[0], q[2]) for q in chk], margin=0.08, pad=0.08):
        return False
    # corner pilaster strips + walls
    for k in range(5):
        ua, da = plan[k]; ub, db = plan[k + 1]
        eu, ed = ub - ua, db - da
        el = math.hypot(eu, ed) or 1.0
        nu, nd = ed / el, -eu / el
        if nd < 0:
            nu, nd = -nu, -nd
        nw3 = (ux * nu + nx * nd, 0.0, uz * nu + nz * nd)
        _add_quad_w(sc, P(ua, y_base, da), P(ub, y_base, db), P(ub, y_eave, db), P(ua, y_eave, da), wall_mat, nw3)
        # sandstone plinth belt + lancet window on the 3 front facets (k=1,2,3)
        _add_quad_w(sc, P(ua, y_base + 0.05, da + 0.04 * nd), P(ub, y_base + 0.05, db + 0.04 * nd),
                    P(ub, y_base + 0.65, db + 0.04 * nd), P(ua, y_base + 0.65, da + 0.04 * nd), trim_mat, nw3)
        if k in (1, 2, 3):
            um_, dm_ = (ua + ub) * 0.5, (da + db) * 0.5
            ww = min(0.78, el * 0.52)
            yw0 = y_base + 1.35
            yw1 = y_eave - 0.55
            if yw1 - yw0 > 1.5:
                # pointed-arch lancet (stone surround + glass + mullion)
                def AP(du, y):
                    return P(um_ + du, y, dm_ + 0.05 * nd)
                _add_quad_w(sc, AP(-ww * 0.5 - 0.09, yw0 - 0.08), AP(ww * 0.5 + 0.09, yw0 - 0.08),
                            AP(ww * 0.5 + 0.09, yw1), AP(-ww * 0.5 - 0.09, yw1), trim_mat, nw3)
                _add_tri_w(sc, AP(-ww * 0.5 - 0.09, yw1), AP(ww * 0.5 + 0.09, yw1), AP(0, yw1 + ww * 0.62), trim_mat, nw3)
                _add_quad_w(sc, AP(-ww * 0.5, yw0), AP(ww * 0.5, yw0), AP(ww * 0.5, yw1), AP(-ww * 0.5, yw1),
                            "THA7WindowAtlasDE", nw3, uv_rect=(0.05, 0.05, 0.45, 0.95))
                _add_tri_w(sc, AP(-ww * 0.5, yw1), AP(ww * 0.5, yw1), AP(0, yw1 + ww * 0.56), "THA7WindowAtlasDE", nw3)
                _add_quad_w(sc, AP(-0.03, yw0), AP(0.03, yw0), AP(0.03, yw1), AP(-0.03, yw1), "WhiteFrameDE", nw3)
    # stone corner ribs at each apse facet joint
    for (u, d) in plan[1:-1]:
        add_cyl_w(sc, P(u, 0.0, d)[0], P(u, 0.0, d)[2], y_base - 0.05, y_eave + 0.10, 0.075, trim_mat, segs=6, cap_top=True)
    # faceted slate roof cap (cones from eave to ridge apex)
    apex = P(uc, y_eave + 2.35, depth * 0.66)
    for k in range(5):
        ua, da = plan[k]; ub, db = plan[k + 1]
        _add_tri_w(sc, P(ua, y_eave + 0.05, da), P(ub, y_eave + 0.05, db), apex, roof_mat, (0.0, 1.0, 0.0))
    # eave fascia band
    for k in range(5):
        ua, da = plan[k]; ub, db = plan[k + 1]
        _add_quad_w(sc, P(ua, y_eave - 0.12, da), P(ub, y_eave - 0.12, db), P(ub, y_eave + 0.12, db), P(ua, y_eave + 0.12, da), trim_mat, (0.0, 0.0, 1.0))
    return True


def _stone_buttress(sc, fr, uc, y_base, y_top, depth=0.58, width=0.46, mat="SandstoneTrimDE"):
    """Stepped Gothic stone buttress with weathered sloped cap."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    hw = width * 0.5
    y_mid = y_base + (y_top - y_base) * 0.62

    def B(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # lower tier (wider)
    for sgn, nw_ in ((1, (nx, 0, nz)), (-1, (-nx, 0, -nz))):
        du0 = -hw * 0.55 if sgn < 0 else hw * 0.55
        _add_quad_w(sc, B(uc + du0, y_base, 0.0 if sgn > 0 else depth), B(uc + du0, y_base, depth if sgn > 0 else 0.0),
                    B(uc + du0 * 0.72, y_mid, depth if sgn > 0 else 0.0), B(uc + du0 * 0.72, y_mid, 0.0 if sgn > 0 else depth),
                    mat, nw_)
    _add_quad_w(sc, B(uc - hw, y_base, depth), B(uc + hw, y_base, depth), B(uc + hw * 0.72, y_mid, depth), B(uc - hw * 0.72, y_mid, depth), mat, (nx, 0, nz))
    _add_quad_w(sc, B(uc - hw * 0.72, y_mid, depth), B(uc + hw * 0.72, y_mid, depth), B(uc + hw * 0.42, y_top, depth * 0.62), B(uc - hw * 0.42, y_top, depth * 0.62), mat, (nx, 0, nz))
    _add_quad_w(sc, B(uc - hw * 0.72, y_mid, 0.0), B(uc - hw * 0.72, y_mid, depth), B(uc - hw * 0.42, y_top, depth * 0.62), B(uc - hw * 0.42, y_top, 0.0), mat, (-ux, 0, -uz))
    _add_quad_w(sc, B(uc + hw * 0.72, y_mid, depth), B(uc + hw * 0.72, y_mid, 0.0), B(uc + hw * 0.42, y_top, 0.0), B(uc + hw * 0.42, y_top, depth * 0.62), mat, (ux, 0, uz))
    # sloped cap
    _add_quad_w(sc, B(uc - hw * 0.42, y_top, depth * 0.62), B(uc + hw * 0.42, y_top, depth * 0.62),
                B(uc + hw * 0.42, y_top, 0.0), B(uc - hw * 0.42, y_top, 0.0), mat, (0, 1, 0))


def build_st_michaelis(sc, srect, obbs):
    nave_c = [(5431.8, -6210.1), (5437.2, -6224.2), (5461.9, -6214.8), (5456.5, -6200.6)]
    picked = pick_rect(FSB, nave_c, srect, min_area=300.0, min_w=10.0, pads=(0.45, 0.32, 0.22), factors=(1.0, 0.96, 0.92, 0.88, 0.84))
    if picked is None:
        print("  [warn] St. Michaelis nave pick failed", flush=True)
        return
    bh = sc.add_building(footprint_xz=picked, floors=2, floor_h=3.30, roof="gable",
                         roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.80,
                         mask=False, collider=True, name="ks028_st_michaelis")
    obbs.append(rect_obb(picked))
    faces = [bh.faces[str(i)] for i in range(4)]
    lens = [f["L"] for f in faces]
    maxL = max(lens)
    ym = bh.plinth_top_y
    for i in range(4):
        fr = faces[i]
        L = fr["L"]
        if L >= 0.74 * maxL:
            # 5 tall Gothic lancet windows per long side with stone surrounds & tracery bars
            wh = min(4.45, bh.eave_y - ym - 1.75)
            for b in range(5):
                uc = L * (b + 0.5) / 5.0
                _lancet_window(sc, fr, uc, ym + 1.05, 1.22, wh, trim_mat="SandstoneTrimDE",
                               frame_mat="WhiteFrameDE", mullion=True, trim=True)
            # 6 stepped stone buttresses between bays
            for b in range(6):
                uc = L * b / 5.0
                if b == 0:
                    uc = 0.52
                elif b == 5:
                    uc = L - 0.52
                _stone_buttress(sc, fr, uc, ym - 0.15, min(bh.eave_y - 0.55, ym + 5.4), depth=0.58, width=0.48)
            # sill string course band
            _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * du + fr["nx"] * 0.03,
                               ym + 0.92 + dv, fr["p0"][1] + fr["uz"] * du + fr["nz"] * 0.03)
                              for du, dv in ((0.0, 0.0), (L, 0.0), (L, 0.16), (0.0, 0.16))],
                        "SandstoneTrimDE", (fr["nx"], 0, fr["nz"]))
        else:
            # gable end: rose window with stone tracery + 2 lancets + portal on east gable
            yc = bh.eave_y + bh.roof_h * 0.36
            _rose_window(sc, fr, L * 0.5, yc, 0.92, trim_mat="SandstoneTrimDE", segs=12)
            for k in (-1, 1):
                _lancet_window(sc, fr, L * 0.5 + k * 2.45, ym + 2.15, 0.95, min(4.2, bh.eave_y - ym - 1.5),
                               trim_mat="SandstoneTrimDE", frame_mat="WhiteFrameDE", mullion=True, trim=True)
    # main portal door on the east gable end nearest tower (or nearest tower side)
    short_edges = [i for i in range(4) if lens[i] < 0.74 * maxL]
    door_e = max(short_edges, key=lambda i: faces[i]["p0"][0] + faces[i]["ux"] * faces[i]["L"] * 0.5)
    fr = faces[door_e]
    Ld = fr["L"]
    d_w, d_h = 1.75, 2.95
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def DP(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    uc = Ld * 0.5
    # stone portal surround with pointed arch tympanum
    _add_quad_w(sc, DP(uc - d_w * 0.5 - 0.28, ym, 0.03), DP(uc + d_w * 0.5 + 0.28, ym, 0.03),
                DP(uc + d_w * 0.5 + 0.28, ym + d_h, 0.03), DP(uc - d_w * 0.5 - 0.28, ym + d_h, 0.03), "SandstoneTrimDE", (nx, 0, nz))
    _add_tri_w(sc, DP(uc - d_w * 0.5 - 0.28, ym + d_h, 0.03), DP(uc + d_w * 0.5 + 0.28, ym + d_h, 0.03),
               DP(uc, ym + d_h + 0.85, 0.03), "SandstoneTrimDE", (nx, 0, nz))
    _add_quad_w(sc, DP(uc - d_w * 0.5, ym + 0.06, 0.048), DP(uc + d_w * 0.5, ym + 0.06, 0.048),
                DP(uc + d_w * 0.5, ym + d_h, 0.048), DP(uc - d_w * 0.5, ym + d_h, 0.048), "plinth_dark_de", (nx, 0, nz))
    _add_tri_w(sc, DP(uc - d_w * 0.5, ym + d_h, 0.048), DP(uc + d_w * 0.5, ym + d_h, 0.048),
               DP(uc, ym + d_h + 0.62, 0.048), "THA7WindowAtlasDE", (nx, 0, nz), uv_rect=(0.05, 0.05, 0.95, 0.95))
    _add_quad_w(sc, DP(uc - 0.04, ym + 0.06, 0.056), DP(uc + 0.04, ym + 0.06, 0.056),
                DP(uc + 0.04, ym + d_h, 0.056), DP(uc - 0.04, ym + d_h, 0.056), "DarkMetalFrameDE", (nx, 0, nz))
    # 3 stone portal steps descending outward
    gy0 = float(FSB.hgt_at(p0x + ux * uc + nx * 0.4, p0z + uz * uc + nz * 0.4))
    _stone_steps(sc, p0x + ux * uc + nx * 0.02, p0z + uz * uc + nz * 0.02, ym + 0.02, gy0 - 0.02, 3.3, 3, math.atan2(nz, nx))
    # paved churchyard forecourt apron around nave & tower (clear of asphalt)
    yaw_n = math.atan2(rect_obb(picked)["uz"], rect_obb(picked)["ux"])
    _paved_apron(sc, 5447.0, -6212.5, 34.0, 22.0, yaw_n, mat="cobble_cool_de", lift=0.032, obbs=None, avoid=True)
    # Cycle 17: true wall offset — polygonal choir apse on the east gable end
    _sf_e = max((i for i in range(4)), key=lambda i: faces[i]["p0"][0] + faces[i]["ux"] * faces[i]["L"] * 0.5)
    _sf_fr = faces[_sf_e]
    _apse_ok = _polygonal_apse(sc, _sf_fr, _sf_fr["L"] * 0.5, bh.plinth_top_y, bh.eave_y - 0.20,
                               min(3.4, _sf_fr["L"] * 0.34), 2.6, "plaster_cream_de", "roof_slate_de", "SandstoneTrimDE")
    print(f"  [apse] st_michaelis ok={_apse_ok}", flush=True)
    # Cycle 16 bespoke Gothic detailing: gable stone coping, apex cross, quoins, clerestory band
    for i in range(4):
        frg = faces[i]
        Lg = frg["L"]
        uxg, uzg, nxg, nzg = frg["ux"], frg["uz"], frg["nx"], frg["nz"]
        p0gx, p0gz = frg["p0"]
        def GP(u, y, d=0.06):
            return (p0gx + uxg * u + nxg * d, y, p0gz + uzg * u + nzg * d)
        if Lg < 0.74 * maxL:
            # sloped gable coping stones along both roof rakes + apex stone cross
            y_e = bh.eave_y + 0.10
            y_r = bh.eave_y + bh.roof_h
            for du_s in (0.0, 0.5):
                _add_quad_w(sc, GP(du_s * Lg, y_e), GP(du_s * Lg + 0.34, y_e), GP(Lg * 0.5, y_r + 0.02, 0.10),
                            GP(Lg * 0.5 - 0.30 * (1 - 2 * du_s), y_r + 0.02, 0.06), "SandstoneTrimDE", (nxg, 0.3, nzg))
            cxa = p0gx + uxg * (Lg * 0.5) + nxg * 0.10
            cza = p0gz + uzg * (Lg * 0.5) + nzg * 0.10
            add_box_w(sc, cxa - 0.06, cxa + 0.06, y_r + 0.02, y_r + 1.05, cza - 0.06, cza + 0.06, "SandstoneTrimDE")
            add_box_w(sc, cxa - 0.28, cxa + 0.28, y_r + 0.62, y_r + 0.74, cza - 0.06, cza + 0.06, "SandstoneTrimDE")
        else:
            # corner stone quoins (alternating long/short blocks) + high clerestory string course
            for uc_q in (0.20, Lg - 0.20):
                for kq in range(6):
                    yq = ym + 0.15 + kq * 1.15
                    wq = 0.42 if kq % 2 == 0 else 0.26
                    _add_quad_w(sc, GP(uc_q - wq * 0.5, yq, 0.055), GP(uc_q + wq * 0.5, yq, 0.055),
                                GP(uc_q + wq * 0.5, yq + 0.52, 0.055), GP(uc_q - wq * 0.5, yq + 0.52, 0.055), "SandstoneTrimDE", (nxg, 0, nzg))
            _add_quad_w(sc, GP(0.0, bh.eave_y - 0.55, 0.05), GP(Lg, bh.eave_y - 0.55, 0.05),
                        GP(Lg, bh.eave_y - 0.30, 0.05), GP(0.0, bh.eave_y - 0.30, 0.05), "SandstoneTrimDE", (nxg, 0, nzg))
    # sloped slate apron under main gable (weathering skirt)
    # corner bell tower
    _tower(sc, 5457.0, -6206.0, 4.4, yaw_n, 15.8, 7.8, "plaster_cream_de", "roof_slate_de",
           "ks028_stm_tower", clock=True, louver=True, obbs=obbs)
    # 4 stone corner pinnacles on bell tower cornice + clock surround rings
    for (px_, pz_) in ((5457.0 - 2.05, -6206.0 - 2.05), (5457.0 + 2.05, -6206.0 - 2.05),
                       (5457.0 + 2.05, -6206.0 + 2.05), (5457.0 - 2.05, -6206.0 + 2.05)):
        add_obox_w(sc, px_, 15.8 + 1.05, pz_, 0.34, 0.34, 1.55, yaw_n, "SandstoneTrimDE", skip_bottom=True)
        add_pyramid_w(sc, px_, pz_, 15.8 + 1.82, 15.8 + 2.75, 0.42, 0.42, yaw_n, "roof_slate_de")


def build_lds(sc, srect, obbs):
    hallA = [(5513.38, -6247.29), (5549.33, -6231.66), (5543.43, -6218.09), (5507.48, -6233.72)]
    hallB = [(5513.03, -6227.93), (5524.04, -6223.14), (5516.14, -6204.99), (5505.14, -6209.77)]
    pa = pick_rect(FSB, hallA, srect, min_area=430.0, min_w=11.0, pads=(0.42, 0.30, 0.20, 0.14, 0.10), factors=(1.0, 0.96, 0.92, 0.87, 0.82, 0.76, 0.70))
    if pa is None:
        print("  [warn] LDS hallA pick failed", flush=True)
    else:
        bh = sc.add_building(footprint_xz=pa, floors=2, floor_h=2.92, roof="gable",
                             roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.7,
                             mask=False, collider=True, name="ks028_lds_hall_a")
        obbs.append(rect_obb(pa))
        faces = [bh.faces[str(i)] for i in range(4)]
        lens = [f["L"] for f in faces]
        maxL = max(lens)
        for i in range(4):
            fr = faces[i]
            L = fr["L"]
            if L >= 0.74 * maxL:
                # 4 tall church windows per long side with arched heads + stone surrounds
                for b in range(4):
                    uc = L * (b + 0.5) / 4.0
                    y0 = bh.plinth_top_y + 1.15
                    wh = min(3.9, bh.eave_y - y0 - 0.55)
                    _lancet_window(sc, fr, uc, y0, 1.35, wh, trim_mat="SandstoneTrimDE",
                                   frame_mat="WhiteFrameDE", mullion=True, trim=True)
                # vertical stone piers between bays
                for b in range(5):
                    uc = 0.4 if b == 0 else (L - 0.4 if b == 4 else L * b / 4.0)
                    _stone_buttress(sc, fr, uc, bh.plinth_top_y - 0.1, bh.eave_y - 0.45, depth=0.36, width=0.34)
            elif L >= 4.2:
                # gable end: rose window + arched door/side windows
                yc = bh.eave_y + bh.roof_h * 0.32
                _rose_window(sc, fr, L * 0.5, yc, 0.70, trim_mat="SandstoneTrimDE", segs=10)
                for k in (-1, 1):
                    _lancet_window(sc, fr, L * 0.5 + k * 2.4, bh.plinth_top_y + 1.25, 0.95, 2.9,
                                   trim_mat="SandstoneTrimDE", frame_mat="WhiteFrameDE", mullion=True, trim=True)
        # street-side long face (nz > 0): entrance + canopy + low street-level sign (relative to plinth!)
        main_e = max(range(4), key=lambda i: faces[i]["nz"])
        fr = faces[main_e]
        L = fr["L"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        e_uc = L * 0.24
        _door(sc, fr, e_uc, bh.plinth_top_y, w=1.65, h=2.45, trim_mat="SandstoneTrimDE")
        # entrance portico canopy
        y_can = bh.plinth_top_y + 2.78
        _add_quad_w(sc, *[(p0x + ux * (e_uc + du) + nx * 0.0, y_can, p0z + uz * (e_uc + du) + nz * 0.0) for du in (-1.55, 1.55)] +
                    [(p0x + ux * (e_uc + du) + nx * 1.85, y_can - 0.12, p0z + uz * (e_uc + du) + nz * 1.85) for du in (1.55, -1.55)],
                    "SandstoneTrimDE", (0, 1, 0))
        _add_quad_w(sc, *[(p0x + ux * (e_uc + du) + nx * 1.85, y_can - 0.12, p0z + uz * (e_uc + du) + nz * 1.85) for du in (-1.55, 1.55)] +
                    [(p0x + ux * (e_uc + du) + nx * 1.85, y_can - 0.28, p0z + uz * (e_uc + du) + nz * 1.85) for du in (1.55, -1.55)],
                    "SandstoneTrimDE", (nx, 0, nz))
        for du in (-1.4, 1.4):
            add_obox_w(sc, p0x + ux * (e_uc + du) + nx * 1.65, bh.plinth_top_y + 1.30, p0z + uz * (e_uc + du) + nz * 1.65,
                       0.16, 0.16, 2.60, math.atan2(uz, ux), "SandstoneTrimDE")
        # low street-level sign at 3.35 m above ground (plinth-relative, visible from road)
        sk = sc.mat_bank.make_shop_sign_tex("KIRCHE JESU CHRISTI", bg_rgb=(64, 66, 72), fg_rgb=(246, 244, 236))
        y_sgn = bh.plinth_top_y + 3.45
        _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * (L * 0.66 + du) + fr["nx"] * 0.06,
                           y_sgn + dv, fr["p0"][1] + fr["uz"] * (L * 0.66 + du) + fr["nz"] * 0.06)
                          for du, dv in ((-2.25, -0.30), (2.25, -0.30), (2.25, 0.30), (-2.25, 0.30))],
                    sk, (fr["nx"], 0, fr["nz"]), uv_rect=(0, 0, 1, 1))
    pb = pick_rect(FSB, hallB, srect, min_area=180.0, min_w=8.5, pads=(0.40, 0.28, 0.18, 0.12, 0.08), factors=(1.0, 0.95, 0.90, 0.84, 0.78, 0.72))
    if pb is None:
        print("  [warn] LDS hallB pick failed", flush=True)
    else:
        bh2 = sc.add_building(footprint_xz=pb, floors=2, floor_h=2.85, roof="gable",
                              roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.7,
                              mask=False, collider=True, name="ks028_lds_hall_b")
        obbs.append(rect_obb(pb))
        faces = [bh2.faces[str(i)] for i in range(4)]
        lens = [f["L"] for f in faces]
        maxL = max(lens)
        for i in range(4):
            fr = faces[i]
            L = fr["L"]
            if L >= 0.74 * maxL:
                for b in range(3):
                    uc = L * (b + 0.5) / 3.0
                    y0 = bh2.plinth_top_y + 1.10
                    wh = min(3.65, bh2.eave_y - y0 - 0.5)
                    _lancet_window(sc, fr, uc, y0, 1.20, wh, trim_mat="SandstoneTrimDE",
                                   frame_mat="WhiteFrameDE", mullion=True, trim=True)
            elif L >= 4.2:
                yc = bh2.eave_y + bh2.roof_h * 0.28
                _rose_window(sc, fr, L * 0.5, yc, 0.56, trim_mat="SandstoneTrimDE", segs=10)
    # Cycle 17: true wall offset — polygonal choir apse on LDS hall A east gable
    _la_f = [bh.faces[str(i)] for i in range(4)]
    _la_e = max(range(4), key=lambda i: _la_f[i]["p0"][0] + _la_f[i]["ux"] * _la_f[i]["L"] * 0.5)
    _apse_ok2 = _polygonal_apse(sc, _la_f[_la_e], _la_f[_la_e]["L"] * 0.5, bh.plinth_top_y, bh.eave_y - 0.18,
                                min(2.8, _la_f[_la_e]["L"] * 0.36), 2.1, "plaster_cream_de", "roof_slate_de", "SandstoneTrimDE")
    print(f"  [apse] lds_hall_a ok={_apse_ok2}", flush=True)
    # Cycle 16 bespoke detailing on both LDS halls: gable coping, apex crosses, corner quoins, plinth band
    for _bh_, _faces_ in ((bh, [bh.faces[str(i)] for i in range(4)]), (bh2, [bh2.faces[str(i)] for i in range(4)])):
        _lens_ = [f["L"] for f in _faces_]
        _mL_ = max(_lens_)
        for _fr_ in _faces_:
            _L_ = _fr_["L"]
            _ux, _uz, _nx, _nz = _fr_["ux"], _fr_["uz"], _fr_["nx"], _fr_["nz"]
            _p0x, _p0z = _fr_["p0"]
            def _LP(u, y, d=0.06):
                return (_p0x + _ux * u + _nx * d, y, _p0z + _uz * u + _nz * d)
            if _L_ < 0.74 * _mL_ and _L_ >= 4.2:
                _ye = _bh_.eave_y + 0.09
                _yr = _bh_.eave_y + _bh_.roof_h
                for _ds in (0.0, 0.5):
                    _add_quad_w(sc, _LP(_ds * _L_, _ye), _LP(_ds * _L_ + 0.32, _ye), _LP(_L_ * 0.5, _yr + 0.02, 0.10),
                                _LP(_L_ * 0.5 - 0.28 * (1 - 2 * _ds), _yr + 0.02, 0.06), "SandstoneTrimDE", (_nx, 0.3, _nz))
                _cx = _p0x + _ux * (_L_ * 0.5) + _nx * 0.09
                _cz = _p0z + _uz * (_L_ * 0.5) + _nz * 0.09
                add_box_w(sc, _cx - 0.055, _cx + 0.055, _yr + 0.02, _yr + 0.95, _cz - 0.055, _cz + 0.055, "BrassStolpersteinDE")
                add_box_w(sc, _cx - 0.24, _cx + 0.24, _yr + 0.56, _yr + 0.67, _cz - 0.055, _cz + 0.055, "BrassStolpersteinDE")
            elif _L_ >= 0.74 * _mL_:
                for _ucq in (0.22, _L_ - 0.22):
                    for _kq in range(5):
                        _yq = _bh_.plinth_top_y + 0.12 + _kq * 1.08
                        _wq = 0.40 if _kq % 2 == 0 else 0.25
                        _add_quad_w(sc, _LP(_ucq - _wq * 0.5, _yq, 0.055), _LP(_ucq + _wq * 0.5, _yq, 0.055),
                                    _LP(_ucq + _wq * 0.5, _yq + 0.50, 0.055), _LP(_ucq - _wq * 0.5, _yq + 0.50, 0.055), "SandstoneTrimDE", (_nx, 0, _nz))
                _add_quad_w(sc, _LP(0.0, _bh_.plinth_top_y - 0.28, 0.055), _LP(_L_, _bh_.plinth_top_y - 0.28, 0.055),
                            _LP(_L_, _bh_.plinth_top_y - 0.04, 0.055), _LP(0.0, _bh_.plinth_top_y - 0.04, 0.055), "SandstoneTrimDE", (_nx, 0, _nz))
    # paved church plaza / parking apron between halls
    _paved_apron(sc, 5521.0, -6222.0, 48.0, 36.0, math.radians(23.5), mat="cobble_cool_de", lift=0.030, obbs=None, avoid=True)
    # slender white spire tower at entrance corner with gold angel finial
    _tower(sc, 5526.5, -6223.7, 3.5, math.radians(23.5), 15.8, 9.2, "plaster_cream_de", "roof_slate_de",
           "ks028_lds_spire_tower", clock=True, louver=True, finial_mat="BrassStolpersteinDE", obbs=obbs, angel=True)


def build_netto(sc, srect, obbs):
    rect = [(5533.4, -6177.1), (5553.9, -6229.6), (5578.6, -6219.9), (5558.1, -6167.4)]
    picked = pick_rect(FSB, rect, srect, min_area=900.0, min_w=20.0, pads=(0.45, 0.32, 0.22), factors=(1.0, 0.97, 0.94, 0.90))
    if picked is None:
        print("  [warn] Netto pick failed", flush=True)
        return
    bh = sc.add_building(footprint_xz=picked, floors=1, floor_h=5.25, roof="flat",
                         roof_mat="concrete_conc", wall_mat="plaster_grey_de", plinth_h=0.55,
                         mask=False, collider=True, name="ks028_netto")
    obbs.append(rect_obb(picked))
    faces = [bh.faces[str(i)] for i in range(4)]
    lens = [f["L"] for f in faces]
    maxL = max(lens)
    ym = bh.plinth_top_y
    for i in range(4):
        fr = faces[i]
        L = fr["L"]
        if L >= 0.74 * maxL:
            is_front = fr["nz"] > 0
            if is_front:
                # glazed storefront band
                sk = sc.mat_bank.make_shop_sign_tex("NETTO Marken-Discount", bg_rgb=(198, 28, 34), fg_rgb=(252, 226, 60))
                _shopfront(sc, fr, sk, ym, 4.55, aw_mat=None, margin=2.8)
                # large rooftop-parapet sign band
                sk2 = sc.mat_bank.make_shop_sign_tex("NETTO", bg_rgb=(198, 28, 34), fg_rgb=(252, 226, 60))
                _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * (L * 0.30 + du) + fr["nx"] * 0.08,
                                   ym + 4.86 + dv, fr["p0"][1] + fr["uz"] * (L * 0.30 + du) + fr["nz"] * 0.08)
                                  for du, dv in ((-2.1, -0.60), (2.1, -0.60), (2.1, 0.60), (-2.1, 0.60))],
                            sk2, (fr["nx"], 0, fr["nz"]), uv_rect=(0, 0, 1, 1))
                # entrance canopy with steel posts, sign band and double sliding doors
                ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                p0x, p0z = fr["p0"]
                cu = L * 0.58
                can_ok = True
                for du_ in (-3.2, 0.0, 3.2):
                    for dd_ in (0.4, 1.2, 2.0):
                        qx_ = p0x + ux * (cu + du_) + nx * dd_
                        qz_ = p0z + uz * (cu + du_) + nz * dd_
                        if FSB.has_asphalt_pad(qx_, qz_, pad=0.10):
                            can_ok = False
                            break
                    if not can_ok:
                        break
                if can_ok:
                    yaw_f = math.atan2(uz, ux)
                    cx_c = p0x + ux * cu + nx * 1.15
                    cz_c = p0z + uz * cu + nz * 1.15
                    # canopy roof slab + underside
                    add_obox_w(sc, cx_c, ym + 3.65, cz_c, 7.0, 2.35, 0.22, yaw_f, "GalvSteelDE")
                    add_obox_w(sc, cx_c, ym + 3.81, cz_c + 0.0, 7.04, 2.39, 0.14, yaw_f, "RM_WhiteStripeDE")
                    # red fascia band along canopy front edge
                    fxp = p0x + ux * cu + nx * 2.28
                    fzp = p0z + uz * cu + nz * 2.28
                    add_obox_w(sc, fxp, ym + 3.74, fzp, 7.0, 0.14, 0.46, yaw_f, "HoardingRedDE")
                    # 2 steel posts supporting canopy
                    for du_ in (-3.25, 3.25):
                        pxp = p0x + ux * (cu + du_) + nx * 2.15
                        pzp = p0z + uz * (cu + du_) + nz * 2.15
                        add_obox_w(sc, pxp, ym + 1.72, pzp, 0.14, 0.14, 3.36, yaw_f, "GalvSteelDE")
                    # Cycle 17: glazed entrance vestibule porch projecting 1.45 m under canopy (real depth):
                    # side glass walls, dark mat floor, soffit ceiling, front automatic sliding door planes,
                    # transom sign strip and wind-lobby framing.
                    def _VP(du_, dy_, dd_):
                        return (p0x + ux * (cu + du_) + nx * dd_, ym + dy_, p0z + uz * (cu + du_) + nz * dd_)
                    _vd = 1.45
                    _vw = 2.75
                    _vh = 2.82
                    # floor mat + ceiling soffit inside vestibule
                    _add_quad_w(sc, _VP(-_vw, 0.03, 0.02), _VP(_vw, 0.03, 0.02), _VP(_vw, 0.03, _vd), _VP(-_vw, 0.03, _vd), "DarkMetalFrameDE", (0.0, 1.0, 0.0))
                    _add_quad_w(sc, _VP(-_vw, _vh, 0.02), _VP(_vw, _vh, 0.02), _VP(_vw, _vh, _vd), _VP(-_vw, _vh, _vd), "GalvSteelDE", (0.0, -1.0, 0.0))
                    # side glass walls with frame posts (left & right returns)
                    for _sgn in (-1.0, 1.0):
                        _u_ed = _sgn * _vw
                        _add_quad_w(sc, _VP(_u_ed, 0.10, 0.04), _VP(_u_ed, 0.10, _vd), _VP(_u_ed, _vh - 0.05, _vd), _VP(_u_ed, _vh - 0.05, 0.04),
                                    "THA7WindowAtlasDE", (_sgn * ux, 0.0, _sgn * uz), uv_rect=(0.05, 0.05, 0.45, 0.95))
                        for _dd in (0.04, 0.50, 0.98, _vd):
                            add_obox_w(sc, _VP(_u_ed, 0.0, _dd)[0], ym + _vh * 0.5, _VP(_u_ed, 0.0, _dd)[2], 0.07, 0.07, _vh, yaw_f, "DarkMetalFrameDE", skip_bottom=True)
                    # front automatic sliding doors at d=_vd: 2 sliding leaves + sidelight panes + header transom
                    _add_quad_w(sc, _VP(-_vw + 0.06, 0.10, _vd), _VP(_vw - 0.06, 0.10, _vd), _VP(_vw - 0.06, _vh - 0.30, _vd), _VP(-_vw + 0.06, _vh - 0.30, _vd),
                                "THA7WindowAtlasDE", (nx, 0.0, nz), uv_rect=(0.05, 0.05, 0.45, 0.95))
                    # dark door jambs + center meeting stile + bottom kick rail + overhead sliding header
                    for _dd_u in (-_vw, -1.02, 0.0, 1.02, _vw):
                        add_obox_w(sc, _VP(_dd_u, 0.0, _vd)[0], ym + _vh * 0.5, _VP(_dd_u, 0.0, _vd)[2], 0.09, 0.09, _vh, yaw_f, "DarkMetalFrameDE", skip_bottom=True)
                    add_obox_w(sc, _VP(0.0, 0.0, _vd)[0], ym + 0.14, _VP(0.0, 0.0, _vd)[2], _vw * 2, 0.08, 0.22, yaw_f, "DarkMetalFrameDE", skip_bottom=True)
                    add_obox_w(sc, _VP(0.0, 0.0, _vd)[0], ym + _vh - 0.14, _VP(0.0, 0.0, _vd)[2], _vw * 2, 0.16, 0.30, yaw_f, "DarkMetalFrameDE", skip_bottom=True)
                    # small green entry marker stripe on vestibule header + sliding door sensor box
                    add_obox_w(sc, _VP(0.0, 0.0, _vd + 0.04)[0], ym + _vh - 0.14, _VP(0.0, 0.0, _vd + 0.04)[2], 1.6, 0.05, 0.12, yaw_f, "AwningGreenDE", skip_bottom=True)
                    add_obox_w(sc, _VP(0.0, 0.0, _vd + 0.09)[0], ym + _vh - 0.02, _VP(0.0, 0.0, _vd + 0.09)[2], 0.32, 0.10, 0.10, yaw_f, "DarkMetalFrameDE", skip_bottom=True)
                    # shopping cart bay (steel frame) at left of entrance
                    cbx = p0x + ux * (cu - 5.8) + nx * 1.6
                    cbz = p0z + uz * (cu - 5.8) + nz * 1.6
                    add_obox_w(sc, cbx, ym + 1.05, cbz, 3.1, 0.10, 0.10, yaw_f, "GalvSteelDE")
                    for du in (-1.5, 0.0, 1.5):
                        add_obox_w(sc, cbx + du * ux, ym + 0.55, cbz + du * uz, 0.08, 0.08, 1.10, yaw_f, "GalvSteelDE")
                    for lv in (0.45, 0.90):
                        add_obox_w(sc, cbx, ym + lv, cbz, 3.1, 0.55, 0.05, yaw_f, "GalvSteelDE")
            else:
                # loading bay: 2 garage doors + 2 high windows + red Netto band
                for gi in (0.30, 0.62):
                    uc = L * gi
                    _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * (uc + du) + fr["nx"] * 0.04,
                                       ym + 0.10 + dv, fr["p0"][1] + fr["uz"] * (uc + du) + fr["nz"] * 0.04)
                                      for du, dv in ((-1.45, 0.0), (1.45, 0.0), (1.45, 2.85), (-1.45, 2.85))],
                                "GarageDoorSteelDE", (fr["nx"], 0, fr["nz"]))
                for b in range(3):
                    _window(sc, fr, L * (b + 0.5) / 3.0, ym + 3.4, 1.6, 1.0, frame_mat="DarkMetalFrameDE", style="simple")
                skb = sc.mat_bank.make_shop_sign_tex("NETTO", bg_rgb=(198, 28, 34), fg_rgb=(252, 226, 60))
                _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * (L * 0.5 + du) + fr["nx"] * 0.07,
                                   ym + 4.78 + dv, fr["p0"][1] + fr["uz"] * (L * 0.5 + du) + fr["nz"] * 0.07)
                                  for du, dv in ((-2.1, -0.58), (2.1, -0.58), (2.1, 0.58), (-2.1, 0.58))],
                            skb, (fr["nx"], 0, fr["nz"]), uv_rect=(0, 0, 1, 1))
        else:
            # short side: high ribbon + big side sign (plinth-relative)
            _window(sc, fr, L * 0.5, ym + 3.35, min(6.0, L * 0.45), 1.05, frame_mat="DarkMetalFrameDE", style="simple")
            sk = sc.mat_bank.make_shop_sign_tex("NETTO", bg_rgb=(198, 28, 34), fg_rgb=(252, 226, 60))
            _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * (L * 0.5 + du) + fr["nx"] * 0.08,
                               ym + 4.75 + dv, fr["p0"][1] + fr["uz"] * (L * 0.5 + du) + fr["nz"] * 0.08)
                              for du, dv in ((-2.6, -0.85), (2.6, -0.85), (2.6, 0.85), (-2.6, 0.85))],
                        sk, (fr["nx"], 0, fr["nz"]), uv_rect=(0, 0, 1, 1))
    # roof HVAC units
    cx, cz = poly_centroid(picked)
    yt = bh.eave_y + 0.30
    yaw_r = math.atan2(rect_obb(picked)["uz"], rect_obb(picked)["ux"])
    add_obox_w(sc, cx - 2.5, yt + 0.68, cz - 0.6, 3.4, 2.6, 1.36, yaw_r, "plaster_grey_de")
    add_obox_w(sc, cx + 2.8, yt + 0.62, cz + 1.9, 3.2, 2.4, 1.24, yaw_r, "GalvSteelDE")
    add_obox_w(sc, cx + 0.4, yt + 0.42, cz - 3.2, 2.0, 1.6, 0.84, yaw_r, "plaster_grey_de")
    # Cycle 16 bespoke superstore detailing: vertical pilaster bays, parapet coping cap, rooftop plant screen + ductwork
    for i in range(4):
        fr = faces[i]
        L = fr["L"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        def NP(u, y, d=0.07):
            return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
        # projecting parapet coping cap + dark metal fascia trim
        _add_quad_w(sc, NP(0.0, bh.eave_y, 0.16), NP(L, bh.eave_y, 0.16), NP(L, bh.eave_y + 0.22, 0.16), NP(0.0, bh.eave_y + 0.22, 0.16), "ConcreteLightDE", (nx, 0, nz))
        _add_quad_w(sc, NP(0.0, bh.eave_y, 0.0), NP(L, bh.eave_y, 0.0), NP(L, bh.eave_y, 0.16), NP(0.0, bh.eave_y, 0.16), "ConcreteLightDE", (0, -1, 0))
        _add_quad_w(sc, NP(0.0, ym + 4.02, 0.06), NP(L, ym + 4.02, 0.06), NP(L, ym + 4.24, 0.06), NP(0.0, ym + 4.24, 0.06), "DarkMetalFrameDE", (nx, 0, nz))
        if L >= 0.74 * maxL:
            n_pil = 9 if L > 40 else 7
            for kp in range(n_pil + 1):
                up = L * kp / n_pil
                _add_quad_w(sc, NP(up - 0.16, ym - 0.02, 0.11), NP(up + 0.16, ym - 0.02, 0.11),
                            NP(up + 0.16, ym + 4.02, 0.11), NP(up - 0.16, ym + 4.02, 0.11), "ConcreteLightDE", (nx, 0, nz))
                _add_quad_w(sc, NP(up + 0.16, ym - 0.02, 0.0), NP(up + 0.16, ym - 0.02, 0.11),
                            NP(up + 0.16, ym + 4.02, 0.11), NP(up + 0.16, ym + 4.02, 0.0), "ConcreteLightDE", (ux, 0, uz))
    # rooftop AHU intake louvre screens around plant + galvanised duct run
    add_obox_w(sc, cx - 2.5, yt + 1.46, cz - 0.6, 3.7, 0.10, 0.42, yaw_r, "DarkMetalFrameDE")
    add_obox_w(sc, cx - 4.3, yt + 1.2, cz - 0.6, 0.10, 2.9, 0.90, yaw_r, "DarkMetalFrameDE")
    add_obox_w(sc, cx + 2.8, yt + 1.34, cz + 1.9, 3.5, 0.10, 0.44, yaw_r, "DarkMetalFrameDE")
    add_obox_w(sc, cx - 0.9, yt + 0.86, cz + 0.7, 3.0, 0.55, 0.55, yaw_r, "GalvSteelDE")
    add_obox_w(sc, cx + 0.9, yt + 0.50, cz - 2.2, 2.6, 0.48, 0.48, yaw_r, "GalvSteelDE")
    # paved customer parking / forecourt apron in front of Netto (asphalt-clear side)
    p0x, p0z = 5558.1, -6167.4
    uxf, uzf = 0.36373, -0.93150
    nxf, nzf = 0.93150, 0.36373
    yaw_f = math.atan2(uzf, uxf)
    apron_ok = _paved_apron(sc, 5575.75, -6189.50, 48.0, 14.0, yaw_f, mat="granite_de", lift=0.028, obbs=None, avoid=True)
    if apron_ok:
        def AP(t, d):
            return (p0x + uxf * t + nxf * d, p0z + uzf * t + nzf * d)

        def emit_apron_stripe(t0, d0, t1, d1, width=0.10):
            dxw = uxf * (t1 - t0) + nxf * (d1 - d0)
            dzw = uzf * (t1 - t0) + nzf * (d1 - d0)
            Lw = math.hypot(dxw, dzw)
            if Lw < 0.05:
                return
            pux, puz = -dzw / Lw, dxw / Lw
            hw = width * 0.5
            ns = max(1, int(math.ceil(Lw / 1.5)))
            for s in range(ns):
                a = s / ns
                b = (s + 1) / ns
                c0 = AP(t0 + (t1 - t0) * a, d0 + (d1 - d0) * a)
                c1 = AP(t0 + (t1 - t0) * b, d0 + (d1 - d0) * b)
                cc = [(c0[0] - pux * hw, c0[1] - puz * hw), (c0[0] + pux * hw, c0[1] + puz * hw),
                      (c1[0] + pux * hw, c1[1] + puz * hw), (c1[0] - pux * hw, c1[1] - puz * hw)]
                if any(FSB.has_asphalt(qx, qz) for qx, qz in cc):
                    continue
                q3 = [(qx, float(FSB.hgt_at(qx, qz)) + 0.040, qz) for qx, qz in cc]
                _add_quad_w(sc, q3[0], q3[1], q3[2], q3[3], "RM_WhiteStripeDE", (0, 1, 0))

        # Cycle 4: leveled skirted wheel-pad bays on the sloped south end (t > 42).
        # The basalt apron follows FSB terrain; the south end falls 7-10 cm over a car length.
        # Each bay gets a subtle flat granite-edged pad (15 cm buried skirt) sitting 2.5-3.5 cm
        # proud of the local surface so flush parked vehicles read cleanly without floating.
        def emit_south_bay_pad(tc, d0=4.05, d1=8.95):
            corners2 = [AP(tc - 1.23, d0), AP(tc + 1.23, d0), AP(tc + 1.23, d1), AP(tc - 1.23, d1)]
            hs = [float(FSB.hgt_at(x, z)) for x, z in corners2]
            y_top = max(hs) + 0.036
            if any(FSB.has_asphalt_pad(x, z, pad=0.05) for x, z in corners2):
                return None
            # top slab
            _add_quad_w(sc, (corners2[0][0], y_top, corners2[0][1]), (corners2[1][0], y_top, corners2[1][1]),
                        (corners2[2][0], y_top, corners2[2][1]), (corners2[3][0], y_top, corners2[3][1]),
                        "granite_de", (0, 1, 0))
            # skirted edges down 0.35 m into terrain (no levitation, clean wheel bay reveal)
            for k in range(4):
                a, b = corners2[k], corners2[(k + 1) % 4]
                mx, mz = 0.5 * (a[0] + b[0]) - (p0x + uxf * tc + nxf * 6.5), 0.5 * (a[1] + b[1]) - (p0z + uzf * tc + nzf * 6.5)
                _add_quad_w(sc, (a[0], y_top - 0.35, a[1]), (b[0], y_top - 0.35, b[1]),
                            (b[0], y_top, b[1]), (a[0], y_top, a[1]), "granite_de", (mx, 0, mz))
            return y_top

        # painted perpendicular parking stalls (left block of 7, right block of 4, entrance kept clear)
        left_dividers = [5.8 + 2.6 * k for k in range(8)]
        right_dividers = [38.4 + 2.6 * k for k in range(5)]
        for td in left_dividers + right_dividers:
            emit_apron_stripe(td, 4.1, td, 8.9)
        for t_a, t_b in ((5.8, 24.0), (38.4, 48.8)):
            emit_apron_stripe(t_a, 4.1, t_b, 4.1)
            emit_apron_stripe(t_a, 8.9, t_b, 8.9)
        # south-end leveled wheel pads (three bays t=42.3, 44.9, 47.5) + aligned stall outlines
        south_bay_y = {}
        for tst in (42.3, 44.9, 47.5):
            yb = emit_south_bay_pad(tst)
            if yb is not None:
                south_bay_y[tst] = yb
        # parked customer cars flush on apron (0 wheel sink, 0 levitation)
        car_specs = [(9.7, 0, (192, 195, 198), "sedan"), (12.3, 1, (34, 38, 44), "wagon"),
                     (14.9, 0, (134, 36, 34), "sedan"), (17.5, 0, (212, 208, 196), "sedan"),
                     (20.1, 1, (36, 68, 122), "wagon"), (39.7, 0, (150, 154, 158), "sedan"),
                     (42.3, 1, (64, 72, 84), "wagon"), (44.9, 0, (148, 142, 132), "sedan")]
        for k, (tst, rev, col, cstyle) in enumerate(car_specs):
            cxk, czk = AP(tst, 6.4)
            nose = (-nxf, -nzf) if rev == 0 else (nxf, nzf)
            yaw_b = math.degrees(math.atan2(-nose[1], nose[0]))
            gys = []
            for a_, b_ in ((-2.05, 0.0), (-1.4, -0.8), (-1.4, 0.8), (0.0, 0.0), (1.4, -0.8), (1.4, 0.8), (2.05, 0.0)):
                qx = cxk + nose[0] * a_ + nose[1] * b_
                qz = czk + nose[1] * a_ - nose[0] * b_
                gys.append(float(FSB.hgt_at(qx, qz)))
            if tst in south_bay_y:
                base_y = south_bay_y[tst] + 0.002
            else:
                base_y = min(gys) + 0.028
            try:
                sc.add_parked_car((cxk, czk), yaw_b, style=cstyle, color=col, base_y_override=base_y)
                if sc.collision_boxes:
                    cb = sc.collision_boxes[-1]
                    if cb.get("kind") == "vehicle":
                        cb["yawDeg"] = round(-yaw_b, 2)
                        hl, hw_ = 2.23, 0.89
                        rad_ = math.radians(-yaw_b)
                        ca_, sa_ = abs(math.cos(rad_)), abs(math.sin(rad_))
                        rx_ = hl * ca_ + hw_ * sa_
                        rz_ = hl * sa_ + hw_ * ca_
                        cb["aabb"] = [round(cxk - rx_, 2), round(cxk + rx_, 2), round(czk - rz_, 2), round(czk + rz_, 2)]
            except Exception as exc:
                print("  [warn] netto car:", exc, flush=True)

        # ---- Cycle 4: bicycle racks, shopping-cart corral, waste bins, bollards ----
        def add_bike_rack(wx, wz, yaw_deg):
            gy = float(FSB.hgt_at(wx, wz))
            yaw_r = math.radians(yaw_deg)
            ca, sa = math.cos(yaw_r), math.sin(yaw_r)
            # 2 inverted-U galvanized hoops per rack stand (lean: 7 boxes total)
            for lx in (-0.55, 0.55):
                px, pz = wx + lx * ca, wz + lx * sa
                for lz in (-0.26, 0.26):
                    add_obox_w(sc, px - lz * sa, gy + 0.42, pz + lz * ca, 0.055, 0.055, 0.86, yaw_r, "GalvSteelDE", skip_bottom=True)
                add_obox_w(sc, px, gy + 0.85, pz, 0.055, 0.56, 0.055, yaw_r, "GalvSteelDE", skip_bottom=True)

        yaw_apron_deg = math.degrees(math.atan2(uzf, uxf))
        for t_rk in (10.0, 11.6, 26.4, 36.6):
            rx_, rz_ = AP(t_rk, 2.35)
            add_bike_rack(rx_, rz_, yaw_apron_deg)

        # shopping-cart corral (steel rails + yellow bumper posts + sign) right of entrance
        ccx, ccz = AP(38.8, 2.05)
        gy_c = float(FSB.hgt_at(ccx, ccz))
        yaw_c = math.atan2(uzf, uxf)
        c_c, s_c = math.cos(yaw_c), math.sin(yaw_c)
        # 4 corner posts + 2 lengthwise rails
        for dl in (-1.65, 1.65):
            for dd in (-0.52, 0.52):
                px = ccx + dl * c_c - dd * s_c
                pz = ccz + dl * s_c + dd * c_c
                add_cyl_w(sc, px, pz, gy_c - 0.05, gy_c + 1.02, 0.035, "GalvSteelDE", segs=6, cap_top=True)
        for dd in (-0.52, 0.52):
            px = ccx - dd * s_c
            pz = ccz + dd * c_c
            add_obox_w(sc, px, gy_c + 0.62, pz, 3.30, 0.045, 0.045, yaw_c, "GalvSteelDE", skip_bottom=True)
            add_obox_w(sc, px, gy_c + 0.98, pz, 3.30, 0.045, 0.045, yaw_c, "CraneYellowDE", skip_bottom=True)
            add_obox_w(sc, px, gy_c + 0.26, pz, 3.30, 0.045, 0.045, yaw_c, "GalvSteelDE", skip_bottom=True)
        # corral entry sign plate
        sk_cart = sc.mat_bank.make_shop_sign_tex("EINKAUFSWAGEN", bg_rgb=(196, 152, 18), fg_rgb=(24, 24, 24))
        _add_quad_w(sc, (ccx - 0.85 * c_c, gy_c + 1.10, ccz - 0.85 * s_c - 0.55 * c_c),
                    (ccx + 0.85 * c_c, gy_c + 1.10, ccz + 0.85 * s_c - 0.55 * c_c),
                    (ccx + 0.85 * c_c, gy_c + 1.46, ccz + 0.85 * s_c - 0.55 * c_c),
                    (ccx - 0.85 * c_c, gy_c + 1.46, ccz - 0.85 * s_c - 0.55 * c_c),
                    sk_cart, (-s_c, 0.0, c_c), uv_rect=(0, 0, 1, 1))
        # 4 red steel bollards protecting entrance walls / facade
        for t_b, d_b in ((4.2, 1.35), (7.4, 1.35), (22.0, 1.35), (34.2, 1.35), (41.0, 1.35)):
            bx_, bz_ = AP(t_b, d_b)
            gy_b = float(FSB.hgt_at(bx_, bz_))
            add_cyl_w(sc, bx_, bz_, gy_b - 0.18, gy_b + 0.90, 0.060, "HoardingRedDE", segs=8, cap_top=True)
        # waste bins (green/grey municipal style) outside entrance & cart bay
        for t_bn, d_bn in ((39.8, 1.65), (4.9, 2.1), (35.4, 1.95)):
            bn_x, bn_z = AP(t_bn, d_bn)
            gy_bn = float(FSB.hgt_at(bn_x, bn_z))
            add_obox_w(sc, bn_x, gy_bn + 0.50, bn_z, 0.62, 0.62, 0.98, yaw_apron_deg, "RecycleGreenDE", skip_bottom=True)
            add_obox_w(sc, bn_x, gy_bn + 1.02, bn_z, 0.66, 0.66, 0.08, yaw_apron_deg, "plinth_dark_de")
        # 2 signposts on apron edge: customer parking + opening hours
        sk_p = sc.mat_bank.make_shop_sign_tex("KUNDENPARKPLATZ", bg_rgb=(24, 72, 152), fg_rgb=(250, 250, 248))
        for t_sp in (6.2, 40.6):
            spx, spz = AP(t_sp, 9.1)
            gy_s = float(FSB.hgt_at(spx, spz))
            add_cyl_w(sc, spx, spz, gy_s - 0.25, gy_s + 2.35, 0.035, "GalvSteelDE", segs=6, cap_top=True)
            _add_quad_w(sc, (spx - 0.52, gy_s + 1.85, spz), (spx + 0.52, gy_s + 1.85, spz),
                        (spx + 0.52, gy_s + 2.32, spz), (spx - 0.52, gy_s + 2.32, spz),
                        sk_p, (0.0, 0.0, 1.0), uv_rect=(0, 0, 1, 1))
            _add_quad_w(sc, (spx + 0.52, gy_s + 1.85, spz), (spx - 0.52, gy_s + 1.85, spz),
                        (spx - 0.52, gy_s + 2.32, spz), (spx + 0.52, gy_s + 2.32, spz),
                        sk_p, (0.0, 0.0, -1.0), uv_rect=(0, 0, 1, 1))
    return bh


def _loggia_frame(sc, fr, uc, y_floor, w, depth, h, mat="concrete_conc", back_mat="THA7WindowAtlasDE"):
    """Cycle 13: hero projecting loggia bay (side piers, slab, soffit, back THA7 glazing, rail)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def P(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    u0, u1 = uc - w * 0.5, uc + w * 0.5
    for du in (u0, uc, u1):
        q = P(du, y_floor, depth + 0.16)
        if FSB.has_asphalt_pad(q[0], q[2], pad=0.06):
            return False
    yt = y_floor + h
    nw = (nx, 0.0, nz)
    # floor slab (top + front) + soffit
    _add_quad_w(sc, P(u0, y_floor, 0.02), P(u1, y_floor, 0.02), P(u1, y_floor, depth), P(u0, y_floor, depth), mat, (0.0, 1.0, 0.0))
    _add_quad_w(sc, P(u0, y_floor - 0.16, depth), P(u1, y_floor - 0.16, depth), P(u1, y_floor, depth), P(u0, y_floor, depth), mat, nw)
    _add_quad_w(sc, P(u0, y_floor - 0.16, 0.02), P(u0, y_floor - 0.16, depth), P(u0, y_floor, depth), P(u0, y_floor, 0.02), mat, (-ux, 0.0, -uz))
    _add_quad_w(sc, P(u1, y_floor - 0.16, depth), P(u1, y_floor - 0.16, 0.02), P(u1, y_floor, 0.02), P(u1, y_floor, depth), mat, (ux, 0.0, uz))
    # side piers + top header
    _add_quad_w(sc, P(u0, y_floor, 0.02), P(u0, y_floor, depth), P(u0, yt, depth), P(u0, yt, 0.02), mat, (-ux, 0.0, -uz))
    _add_quad_w(sc, P(u1, y_floor, depth), P(u1, y_floor, 0.02), P(u1, yt, 0.02), P(u1, yt, depth), mat, (ux, 0.0, uz))
    _add_quad_w(sc, P(u0, yt - 0.22, 0.02), P(u0, yt - 0.22, depth), P(u0, yt, depth), P(u0, yt, 0.02), mat, (-ux, 0.0, -uz))
    _add_quad_w(sc, P(u1, yt - 0.22, depth), P(u1, yt - 0.22, 0.02), P(u1, yt, 0.02), P(u1, yt, depth), mat, (ux, 0.0, uz))
    _add_quad_w(sc, P(u0, yt, depth), P(u1, yt, depth), P(u1, yt, 0.02), P(u0, yt, 0.02), mat, (0.0, -1.0, 0.0))
    _add_quad_w(sc, P(u0 - 0.06, yt, depth), P(u1 + 0.06, yt, depth), P(u1 + 0.06, yt + 0.16, depth), P(u0 - 0.06, yt + 0.16, depth), mat, nw)
    _add_quad_w(sc, P(u0 - 0.06, yt, 0.02), P(u1 + 0.06, yt, 0.02), P(u1 + 0.06, yt + 0.16, depth), P(u0 - 0.06, yt + 0.16, depth), mat, (0.0, 1.0, 0.0))
    # recessed back glazing + white mullions
    _add_quad_w(sc, P(u0 + 0.08, y_floor + 0.55, 0.03), P(u1 - 0.08, y_floor + 0.55, 0.03),
                P(u1 - 0.08, yt - 0.24, 0.03), P(u0 + 0.08, yt - 0.24, 0.03), back_mat, nw, uv_rect=(0.05, 0.05, 0.45, 0.95))
    for mf in (0.34, 0.5, 0.66):
        um = u0 + (u1 - u0) * mf
        _add_quad_w(sc, P(um - 0.035, y_floor + 0.55, 0.045), P(um + 0.035, y_floor + 0.55, 0.045),
                    P(um + 0.035, yt - 0.24, 0.045), P(um - 0.035, yt - 0.24, 0.045), "WhiteFrameDE", nw)
    # glass balustrade + steel top rail
    _add_quad_w(sc, P(u0 + 0.08, y_floor + 0.12, depth - 0.06), P(u1 - 0.08, y_floor + 0.12, depth - 0.06),
                P(u1 - 0.08, y_floor + 0.94, depth - 0.06), P(u0 + 0.08, y_floor + 0.94, depth - 0.06), "THA7WindowAtlasDE", nw, uv_rect=(0.05, 0.05, 0.45, 0.95))
    _add_quad_w(sc, P(u0 + 0.06, y_floor + 0.95, depth - 0.07), P(u1 - 0.06, y_floor + 0.95, depth - 0.07),
                P(u1 - 0.06, y_floor + 1.00, depth - 0.07), P(u0 + 0.06, y_floor + 1.00, depth - 0.07), "GalvSteelDE", (0.0, 1.0, 0.0))
    return True


def build_office_hero(sc, srect, obbs, name, rect, floors, floor_h, wall_mat, roof_mat,
                      shop_text=None, shop_bg=(26, 32, 40), sign_bg2=None, hero_ribbon=False, min_area=150.0):
    picked = pick_rect(FSB, rect, srect, min_area=min_area, min_w=9.0, pads=(0.44, 0.30, 0.20),
                       factors=(1.0, 0.97, 0.94, 0.90, 0.86, 0.82))
    if picked is None:
        print(f"  [warn] {name} pick failed", flush=True)
        return None
    bh = sc.add_building(footprint_xz=picked, floors=floors, floor_h=floor_h, roof="flat",
                         roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=0.65,
                         mask=False, collider=True, name=name)
    obbs.append(rect_obb(picked))
    faces = [bh.faces[str(i)] for i in range(4)]
    lens = [f["L"] for f in faces]
    maxL = max(lens)
    ym = bh.plinth_top_y
    did_shop = False
    holes_by_face = {0: [], 1: [], 2: [], 3: []}
    frame_m = "WhiteFrameDE" if wall_mat not in ("plaster_grey_de",) else "DarkMetalFrameDE"
    trim_m = "ConcreteLightDE" if ("plaster" in wall_mat or wall_mat == "ConcreteLightDE") else "SandstoneTrimDE"
    for i in range(4):
        fr = faces[i]
        L = fr["L"]
        if L < 4.4:
            continue
        is_long = L >= 0.74 * maxL
        is_main = L >= maxL - 0.6
        shop_here = False
        if shop_text and is_main and not did_shop and floor_h >= 2.8:
            sk = sc.mat_bank.make_shop_sign_tex(shop_text, bg_rgb=shop_bg, fg_rgb=(246, 244, 238))
            gh = min(floor_h - 0.06, 4.0)
            _shopfront(sc, fr, sk, ym, gh, aw_mat=None, margin=1.1)
            did_shop = True
            shop_here = True
        usable = L - 1.8
        bays = max(1, min(6 if is_main else 4, int(round(usable / (4.2 if is_long else 5.2)))))
        bay_w = usable / bays
        ww = min(2.0 if hero_ribbon else 1.45, bay_w * (0.68 if hero_ribbon else 0.44))
        wh = max(0.95, min(1.62, floor_h - 1.22))
        style = "full" if is_main else "min"
        for fl in range(min(floors, 6)):
            if shop_here and fl == 0:
                continue
            fl_y0 = ym + fl * floor_h
            wy0 = fl_y0 + max(0.78, (floor_h - wh) * 0.46)
            if wy0 + wh > bh.eave_y - 0.26:
                wy0 = max(fl_y0 + 0.30, bh.eave_y - 0.26 - wh)
            do_rec = is_main and (fl <= 2) and (fl == 0 or fl == 1 or (fl == 2 and floors >= 3))
            for b in range(bays):
                uc = 0.9 + bay_w * (b + 0.5)
                if do_rec:
                    _window_recessed(sc, fr, uc, wy0, ww, wh, frame_mat=frame_m,
                                     style="casement", frame_only=(fl > 0), trim_mat=trim_m)
                    holes_by_face[i].append((uc - ww * 0.5, uc + ww * 0.5,
                                             wy0, wy0 + wh))
                else:
                    _window(sc, fr, uc, wy0, ww, wh, frame_mat=frame_m, style=style)
    # Cycle 5: true wall openings on office heroes so recessed reveals read in 3D
    if any(holes_by_face.get(k) for k in range(4)):
        for i in range(4):
            _emit_wall_face_holes(sc, bh, faces[i], holes_by_face.get(i, []))
        bh._flushed = True
    # Cycle 5: projecting modern flat eave cornice + parapet coping band
    for i in range(4):
        fr = faces[i]
        L = fr["L"]
        if L < 4.0:
            continue
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]

        def CP(u, y, d):
            return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

        yt = bh.eave_y
        _add_quad_w(sc, CP(0.0, yt - 0.30, 0.16), CP(L, yt - 0.30, 0.16),
                    CP(L, yt + 0.04, 0.16), CP(0.0, yt + 0.04, 0.16), "ConcreteLightDE", (nx, 0.0, nz))
        _add_quad_w(sc, CP(0.0, yt - 0.30, 0.0), CP(L, yt - 0.30, 0.0),
                    CP(L, yt - 0.30, 0.16), CP(0.0, yt - 0.30, 0.16), "ConcreteLightDE", (0.0, -1.0, 0.0))
    # Cycle 14: classical dentil cornice + setback slate mansard/attic penthouse cap on hero offices
    _hero_cornice(sc, bh, faces, overhang=0.30, h=0.40, dentil=True, mat="ConcreteLightDE", dentil_mat="SandstoneTrimDE")
    _hero_mansard_cap(sc, bh, faces, inset=1.2, h=1.75, wall_mat="SpandrelPanelDE", roof_mat="roof_slate_de", trim_mat="ConcreteLightDE")
    # Cycle 13: projecting hero loggia bays on the main face (upper floors)
    if floors >= 3:
        fr_m = faces[max(range(4), key=lambda i: faces[i]["L"])]
        Lm = fr_m["L"]
        if Lm >= 12.0:
            for uc_l in (Lm * 0.28, Lm * 0.72) if Lm >= 24.0 else (Lm * 0.5,):
                _loggia_frame(sc, fr_m, uc_l, bh.plinth_top_y + floor_h - 0.05, min(3.4, Lm * 0.16), 1.45, min(2.45, floor_h - 0.35))
    # secondary sign on short side for offices
    if sign_bg2 and shop_text:
        sk = sc.mat_bank.make_shop_sign_tex(shop_text, bg_rgb=sign_bg2, fg_rgb=(246, 244, 238))
        fe = max(range(4), key=lambda i: faces[i]["nx"])
        fr = faces[fe]
        L = fr["L"]
        _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * (L * 0.5 + du) + fr["nx"] * 0.06,
                           ym + 2.15 + dv, fr["p0"][1] + fr["uz"] * (L * 0.5 + du) + fr["nz"] * 0.06)
                          for du, dv in ((-min(3.0, L * 0.35), -0.5), (min(3.0, L * 0.35), -0.5),
                                         (min(3.0, L * 0.35), 0.5), (-min(3.0, L * 0.35), 0.5))],
                    sk, (fr["nx"], 0, fr["nz"]), uv_rect=(0, 0, 1, 1))
    # entrance door + canopy on second long face
    alt = next((i for i in sorted(range(4), key=lambda i: -lens[i])[1:] if lens[i] >= 7.0), None)
    if alt is not None:
        fr = faces[alt]
        _door(sc, fr, fr["L"] * 0.5, ym, w=1.5, h=2.35, trim_mat="ConcreteLightDE")
        # flat cantilevered entrance canopy + fascia
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        cu = fr["L"] * 0.5
        if _grid_clear_world([(p0x + ux * (cu + du) + nx * 1.2, p0z + uz * (cu + du) + nz * 1.2) for du in (-1.6, 0.0, 1.6)], margin=0.1, pad=0.1):
            add_obox_w(sc, p0x + ux * cu + nx * 0.85, ym + 2.85, p0z + uz * cu + nz * 0.85,
                       3.8, 1.7, 0.20, math.atan2(uz, ux), "DarkMetalFrameDE")
    # vertical stone/concrete mullion fins for hero_ribbon offices (Pruefungsamt etc.)
    if hero_ribbon and maxL >= 12.0:
        for i in range(4):
            fr = faces[i]
            L = fr["L"]
            if L < 6.0:
                continue
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            nf = max(3, int(round(L / 2.6)))
            for k in range(nf + 1):
                uc = 0.5 + (L - 1.0) * k / nf
                _add_quad_w(sc, (p0x + ux * (uc - 0.14) + nx * 0.22, ym + 0.35, p0z + uz * (uc - 0.14) + nz * 0.22),
                            (p0x + ux * (uc + 0.14) + nx * 0.22, ym + 0.35, p0z + uz * (uc + 0.14) + nz * 0.22),
                            (p0x + ux * (uc + 0.14) + nx * 0.22, bh.eave_y - 0.10, p0z + uz * (uc + 0.14) + nz * 0.22),
                            (p0x + ux * (uc - 0.14) + nx * 0.22, bh.eave_y - 0.10, p0z + uz * (uc - 0.14) + nz * 0.22),
                            "ConcreteLightDE", (nx, 0, nz))
    # rooftop plant
    cx, cz = poly_centroid(picked)
    add_box_w(sc, cx - 2.2, cx + 1.2, bh.eave_y + 0.25, bh.eave_y + 1.65, cz - 1.6, cz + 1.4, "plaster_grey_de")
    return bh


def build_vcp(sc, srect, obbs):
    rect = [(5256.1, -6379.8), (5278.2, -6378.1), (5277.4, -6367.7), (5255.3, -6369.4)]
    picked = pick_rect(FSB, rect, srect, min_area=170.0, min_w=8.0, pads=(0.44, 0.30, 0.20), factors=(1.0, 0.96, 0.92, 0.88))
    if picked is None:
        print("  [warn] VCP pick failed", flush=True)
        return
    bh = sc.add_building(footprint_xz=picked, floors=2, floor_h=3.25, roof="hip",
                         roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.65,
                         mask=False, collider=True, name="ks028_vcp_bundeszentrale")
    obbs.append(rect_obb(picked))
    dress_building(sc, bh, 5, roof_kind="hip", has_shop=False, clutter=True, detailed=True)
    _hero_cornice(sc, bh, [bh.faces[str(i)] for i in range(bh.n_edges)], overhang=0.30, h=0.34, dentil=True, mat="SandstoneTrimDE", dentil_mat="ConcreteLightDE")
    faces = [bh.faces[str(i)] for i in range(4)]
    fe = max(range(4), key=lambda i: faces[i]["nz"] + 0.3 * faces[i]["L"])
    fr = faces[fe]
    sk = sc.mat_bank.make_shop_sign_tex("VCP", bg_rgb=(28, 56, 42), fg_rgb=(246, 244, 236))
    _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * (fr["L"] * 0.5 + du) + fr["nx"] * 0.06,
                       bh.plinth_top_y + 4.10 + dv, fr["p0"][1] + fr["uz"] * (fr["L"] * 0.5 + du) + fr["nz"] * 0.06)
                      for du, dv in ((-0.55, -0.22), (0.55, -0.22), (0.55, 0.22), (-0.55, 0.22))],
                sk, (fr["nx"], 0, fr["nz"]), uv_rect=(0, 0, 1, 1))
    # Cycle 16 bespoke VCP Bundeszentrale entrance: projecting stone portico, plaque, flagpoles, quoins, dormers
    _street_e = _street_facing_face(sc, faces)
    _frs = faces[_street_e]
    _stone_portico(sc, _frs, _frs["L"] * 0.5, bh.plinth_top_y, 3.05, "SandstoneTrimDE", square_piers=True, lobby_glazing=True)
    _ux, _uz, _nx, _nz = _frs["ux"], _frs["uz"], _frs["nx"], _frs["nz"]
    _p0x, _p0z = _frs["p0"]
    _Lv = _frs["L"]
    # brass VCP plaque beside portal
    _plx = _p0x + _ux * (_Lv * 0.5 + 2.15) + _nx * 0.08
    _plz = _p0z + _uz * (_Lv * 0.5 + 2.15) + _nz * 0.08
    add_obox_w(sc, _plx, bh.plinth_top_y + 1.55, _plz, 0.85, 0.05, 0.55, math.atan2(_uz, _ux), "BrassStolpersteinDE")
    # 3 flagpoles (white mast + green/white pennant) in front of entrance where asphalt-clear
    for _df in (-3.6, 0.0, 3.6):
        _fx = _p0x + _ux * (_Lv * 0.5 + _df) + _nx * 1.65
        _fz = _p0z + _uz * (_Lv * 0.5 + _df) + _nz * 1.65
        if not FSB.has_asphalt_pad(_fx, _fz, pad=0.25):
            _gy = float(FSB.hgt_at(_fx, _fz))
            add_cyl_w(sc, _fx, _fz, _gy - 0.10, _gy + 6.4, 0.055, "WhiteFrameDE", segs=6, cap_top=True)
            add_obox_w(sc, _fx + 0.42 * math.cos(math.atan2(_uz, _ux)), _gy + 5.9, _fz + 0.42 * math.sin(math.atan2(_uz, _ux)),
                       0.75, 0.04, 0.50, math.atan2(_uz, _ux), "AwningGreenDE", skip_bottom=True)
    # corner stone quoins on the street face + stone window lintel/sill blocks on upper windows
    for _ucq in (0.22, _Lv - 0.22):
        for _kq in range(4):
            _yq = bh.plinth_top_y + 0.10 + _kq * 1.05
            _wq = 0.42 if _kq % 2 == 0 else 0.27
            _add_quad_w(sc, (_p0x + _ux * (_ucq - _wq * 0.5) + _nx * 0.055, _yq, _p0z + _uz * (_ucq - _wq * 0.5) + _nz * 0.055),
                        (_p0x + _ux * (_ucq + _wq * 0.5) + _nx * 0.055, _yq, _p0z + _uz * (_ucq + _wq * 0.5) + _nz * 0.055),
                        (_p0x + _ux * (_ucq + _wq * 0.5) + _nx * 0.055, _yq + 0.50, _p0z + _uz * (_ucq + _wq * 0.5) + _nz * 0.055),
                        (_p0x + _ux * (_ucq - _wq * 0.5) + _nx * 0.055, _yq + 0.50, _p0z + _uz * (_ucq - _wq * 0.5) + _nz * 0.055),
                        "SandstoneTrimDE", (_nx, 0, _nz))
    # 3 gabled hip dormers on street slope
    for _udm in (_Lv * 0.25, _Lv * 0.50, _Lv * 0.75):
        _d_in = min(1.55, bh.roof_h * 0.48)
        _yd0 = bh.eave_y + bh.roof_h * 0.08
        _yd1 = _yd0 + min(1.30, bh.roof_h * 0.60)
        def _DP(u, y, d):
            return (_p0x + _ux * u + _nx * d, y, _p0z + _uz * u + _nz * d)
        _chk = [(_p0x + _ux * (_udm + dq) + _nx * _d_in, _p0z + _uz * (_udm + dq) + _nz * _d_in) for dq in (-0.62, 0.62)]
        if _grid_clear_world(_chk, margin=0.05, pad=0.05):
            _add_quad_w(sc, _DP(_udm - 0.60, _yd0, _d_in), _DP(_udm + 0.60, _yd0, _d_in), _DP(_udm + 0.60, _yd1, _d_in), _DP(_udm - 0.60, _yd1, _d_in), bh.wall_mat, (_nx, 0, _nz))
            _add_quad_w(sc, _DP(_udm - 0.46, _yd0 + 0.20, _d_in + 0.02), _DP(_udm + 0.46, _yd0 + 0.20, _d_in + 0.02), _DP(_udm + 0.46, _yd1 - 0.18, _d_in + 0.02), _DP(_udm - 0.46, _yd1 - 0.18, _d_in + 0.02), "THA7WindowAtlasDE", (_nx, 0, _nz), uv_rect=(0.05, 0.05, 0.45, 0.95))
            _add_quad_w(sc, _DP(_udm - 0.68, _yd0, 0.0), _DP(_udm + 0.68, _yd0, 0.0), _DP(_udm + 0.68, _yd1 + 0.12, _d_in + 0.10), _DP(_udm - 0.68, _yd1 + 0.12, _d_in + 0.10), "roof_slate_de", (_nx, 0.6, _nz))


def build_galerie(sc, srect, obbs):
    rect = [(5467.7, -6418.9), (5482.2, -6419.3), (5482.5, -6408.2), (5468.0, -6407.7)]
    picked = pick_rect(FSB, rect, srect, min_area=110.0, min_w=8.0, pads=(0.42, 0.30, 0.20), factors=(1.0, 0.96, 0.92, 0.88, 0.84))
    if picked is None:
        print("  [warn] Galerie pick failed", flush=True)
        return
    bh = sc.add_building(footprint_xz=picked, floors=5, floor_h=3.05, roof="hip",
                         roof_mat="roof_slate_de", wall_mat="plaster_warm_de", plinth_h=0.65,
                         mask=False, collider=True, name="ks028_galerie_melchior")
    obbs.append(rect_obb(picked))
    faces = [bh.faces[str(i)] for i in range(4)]
    lens = [f["L"] for f in faces]
    maxL = max(lens)
    main_e = max(range(4), key=lambda i: (faces[i]["L"], faces[i]["nz"]))
    sk = sc.mat_bank.make_shop_sign_tex("GALERIE MELCHIOR", bg_rgb=(24, 26, 30), fg_rgb=(244, 240, 230))
    _shopfront(sc, faces[main_e], sk, bh.plinth_top_y, 2.92, aw_mat="AwningRedDE", margin=0.65)
    frame_mat = "WhiteFrameDE"
    for i in range(4):
        fr = faces[i]
        L = fr["L"]
        if L < 4.2:
            continue
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]
        def GP(u, y, d=0.05):
            return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
        bays = max(1, min(3, int(round((L - 1.4) / 4.0))))
        bay_w = (L - 1.4) / bays
        start_fl = 1 if i == main_e else 0
        for fl in range(start_fl, 5):
            fl_y0 = bh.plinth_top_y + fl * bh.floor_h
            wh = min(1.52, bh.floor_h - 1.25)
            wy0 = fl_y0 + (bh.floor_h - wh) * 0.46
            for b in range(bays):
                uc = 0.7 + bay_w * (b + 0.5)
                ww = min(1.3, bay_w * 0.42)
                # bespoke stone architrave surround + projecting sill + keystone
                _add_quad_w(sc, GP(uc - ww * 0.5 - 0.13, wy0 - 0.11, 0.045), GP(uc + ww * 0.5 + 0.13, wy0 - 0.11, 0.045),
                            GP(uc + ww * 0.5 + 0.13, wy0 + wh + 0.12, 0.045), GP(uc - ww * 0.5 - 0.13, wy0 + wh + 0.12, 0.045),
                            "SandstoneTrimDE", (nx, 0, nz))
                _add_quad_w(sc, GP(uc - ww * 0.5 - 0.17, wy0 - 0.17, 0.10), GP(uc + ww * 0.5 + 0.17, wy0 - 0.17, 0.10),
                            GP(uc + ww * 0.5 + 0.17, wy0 - 0.07, 0.10), GP(uc - ww * 0.5 - 0.17, wy0 - 0.07, 0.10),
                            "ConcreteLightDE", (nx, 0.4, nz))
                _add_quad_w(sc, GP(uc - 0.10, wy0 + wh - 0.02, 0.065), GP(uc + 0.10, wy0 + wh - 0.02, 0.065),
                            GP(uc + 0.16, wy0 + wh + 0.24, 0.065), GP(uc - 0.16, wy0 + wh + 0.24, 0.065),
                            "SandstoneTrimDE", (nx, 0, nz))
                _window(sc, fr, uc, wy0, ww, wh, frame_mat=frame_mat,
                        style=("full" if i == main_e else "casement"))
        # floor string courses + corner quoins
        for fl in range(1, 5):
            ysc = bh.plinth_top_y + fl * bh.floor_h - 0.10
            _add_quad_w(sc, GP(0.04, ysc, 0.06), GP(L - 0.04, ysc, 0.06), GP(L - 0.04, ysc + 0.15, 0.06), GP(0.04, ysc + 0.15, 0.06),
                        "SandstoneTrimDE", (nx, 0, nz))
        for ucq in (0.22, L - 0.22):
            for kq in range(7):
                yq = bh.plinth_top_y + 0.10 + kq * 1.25
                wq = 0.40 if kq % 2 == 0 else 0.26
                _add_quad_w(sc, GP(ucq - wq * 0.5, yq, 0.055), GP(ucq + wq * 0.5, yq, 0.055),
                            GP(ucq + wq * 0.5, yq + 0.55, 0.055), GP(ucq - wq * 0.5, yq + 0.55, 0.055),
                            "SandstoneTrimDE", (nx, 0, nz))
    # projecting blade sign perpendicular to main facade (GALERIE MELCHIOR) + gallery steps/portal
    _fm = faces[main_e]
    _uxm, _uzm, _nxm, _nzm = _fm["ux"], _fm["uz"], _fm["nx"], _fm["nz"]
    _p0xm, _p0zm = _fm["p0"]
    _bs_u = 1.15
    _bs_x = _p0xm + _uxm * _bs_u + _nxm * 0.62
    _bs_z = _p0zm + _uzm * _bs_u + _nzm * 0.62
    skb = sc.mat_bank.make_shop_sign_tex("GALERIE MELCHIOR", bg_rgb=(24, 26, 30), fg_rgb=(244, 240, 230))
    _bs_yaw = math.atan2(_uzm, _uxm) + math.pi * 0.5
    add_obox_w(sc, _bs_x, bh.plinth_top_y + 3.45, _bs_z, 1.95, 0.07, 0.46, _bs_yaw, "DarkMetalFrameDE", skip_bottom=True)
    _add_quad_w(sc, (_bs_x - 0.80 * math.cos(_bs_yaw), bh.plinth_top_y + 3.30, _bs_z - 0.80 * math.sin(_bs_yaw)),
                (_bs_x + 0.80 * math.cos(_bs_yaw), bh.plinth_top_y + 3.30, _bs_z + 0.80 * math.sin(_bs_yaw)),
                (_bs_x + 0.80 * math.cos(_bs_yaw), bh.plinth_top_y + 3.58, _bs_z + 0.80 * math.sin(_bs_yaw)),
                (_bs_x - 0.80 * math.cos(_bs_yaw), bh.plinth_top_y + 3.58, _bs_z - 0.80 * math.sin(_bs_yaw)),
                skb, (_nxm + 0.6 * _uxm, 0, _nzm + 0.6 * _uzm), uv_rect=(0, 0, 1, 1))
    # balconies on rear long face
    rear_e = min(range(4), key=lambda i: faces[i]["L"] if i != main_e else 999.0)
    fr = faces[rear_e]
    for uc in (fr["L"] * 0.34, fr["L"] * 0.68):
        for fl in range(1, 4):
            _balcony(sc, fr, uc, bh.plinth_top_y + fl * bh.floor_h - 0.05, 1.9, depth=1.22)
    _hero_cornice(sc, bh, faces, overhang=0.32, h=0.40, dentil=True, mat="SandstoneTrimDE", dentil_mat="ConcreteLightDE")
    # roof dormers + iron ridge finial
    if bh.roof_h > 1.6:
        for k_d, (o_e, uf) in enumerate(((main_e, 0.5),)):
            frd = faces[o_e]
            ux_d, uz_d, nx_d, nz_d = frd["ux"], frd["uz"], frd["nx"], frd["nz"]
            p0x_d, p0z_d = frd["p0"]
            ucd = frd["L"] * uf
            d_in = min(1.35, bh.roof_h * 0.52)
            y_d0 = bh.eave_y + bh.roof_h * 0.10
            y_d1 = y_d0 + min(1.35, bh.roof_h * 0.62)
            def SD(u_, y_, dd_):
                return (p0x_d + ux_d * u_ + nx_d * dd_, y_, p0z_d + uz_d * u_ + nz_d * dd_)
            qchk = [(p0x_d + ux_d * (ucd + du) + nx_d * d_in, p0z_d + uz_d * (ucd + du) + nz_d * d_in) for du in (-0.72, 0.72)]
            if _grid_clear_world(qchk, margin=0.05, pad=0.05):
                _add_quad_w(sc, SD(ucd - 0.68, y_d0, d_in), SD(ucd + 0.68, y_d0, d_in), SD(ucd + 0.68, y_d1, d_in), SD(ucd - 0.68, y_d1, d_in), bh.wall_mat, (nx_d, 0.0, nz_d))
                _add_quad_w(sc, SD(ucd - 0.54, y_d0 + 0.22, d_in + 0.02), SD(ucd + 0.54, y_d0 + 0.22, d_in + 0.02), SD(ucd + 0.54, y_d1 - 0.20, d_in + 0.02), SD(ucd - 0.54, y_d1 - 0.20, d_in + 0.02), "THA7WindowAtlasDE", (nx_d, 0.0, nz_d), uv_rect=(0.05, 0.05, 0.45, 0.95))
                _add_quad_w(sc, SD(ucd - 0.76, y_d0, 0.0), SD(ucd + 0.76, y_d0, 0.0), SD(ucd + 0.76, y_d1 + 0.10, d_in + 0.08), SD(ucd - 0.76, y_d1 + 0.10, d_in + 0.08), "roof_slate_de", (nx_d, 0.6, nz_d))
    cx, cz = poly_centroid(picked)
    add_box_w(sc, cx - 0.3, cx + 0.3, bh.eave_y + bh.roof_h * 0.25, bh.eave_y + bh.roof_h + 0.7, cz - 0.3, cz + 0.3, "brick_red_de")


def build_sophie1(sc, srect, obbs):
    rect = [(5399.1, -6431.4), (5391.4, -6452.3), (5406.2, -6457.8), (5413.9, -6436.9)]
    picked = pick_rect(FSB, rect, srect, min_area=190.0, min_w=10.0, pads=(0.44, 0.30, 0.20), factors=(1.0, 0.96, 0.92, 0.88))
    if picked is None:
        print("  [warn] Sophie1 pick failed", flush=True)
        return
    bh = sc.add_building(footprint_xz=picked, floors=10, floor_h=3.30, roof="flat",
                         roof_mat="concrete_conc", wall_mat="concrete_conc", plinth_h=0.70,
                         mask=False, collider=True, name="ks028_sophienstrasse1_baustelle")
    obbs.append(rect_obb(picked))
    faces = [bh.faces[str(i)] for i in range(4)]
    lens = [f["L"] for f in faces]
    maxL = max(lens)
    ym = bh.plinth_top_y
    for i in range(4):
        fr = faces[i]
        L = fr["L"]
        if L < 4.0:
            continue
        wwidth = L * 0.80
        u0 = L * 0.10
        for fl in range(10):
            yb = ym + fl * bh.floor_h + 0.95
            hh = min(1.35, bh.floor_h - 1.5)
            # dark glazing / spandrel openings under construction
            _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * (u0 + du) + fr["nx"] * 0.045,
                               yb + dv, fr["p0"][1] + fr["uz"] * (u0 + du) + fr["nz"] * 0.045)
                              for du, dv in ((0.0, 0.0), (wwidth, 0.0), (wwidth, hh), (0.0, hh))],
                        "SpandrelPanelDE", (fr["nx"], 0, fr["nz"]), uv_rect=(0.02, 0.02, 0.98, 0.98))
            # floor slab edge reveal
            _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * (L * 0.06 + du) + fr["nx"] * 0.06,
                               ym + fl * bh.floor_h + 0.10 + dv, fr["p0"][1] + fr["uz"] * (L * 0.06 + du) + fr["nz"] * 0.06)
                              for du, dv in ((0.0, 0.0), (L * 0.88, 0.0), (L * 0.88, 0.16), (0.0, 0.16))],
                        "ConcreteLightDE", (fr["nx"], 0, fr["nz"]))
    # scaffolding on south long face (max z normal), only when 2.2 m outward is asphalt-free
    fe = max(range(4), key=lambda i: faces[i]["nz"])
    fr = faces[fe]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr["L"]
    s_yaw = math.atan2(uz, ux)
    sc_ok = True
    for fu_ in (0.02, 0.25, 0.5, 0.75, 0.98):
        for dd_ in (0.6, 1.2, 1.9, 2.2):
            qx_ = p0x + ux * (L * fu_) + nx * dd_
            qz_ = p0z + uz * (L * fu_) + nz * dd_
            if FSB.has_asphalt_pad(qx_, qz_, pad=0.12):
                sc_ok = False
                break
        if not sc_ok:
            break
    if not sc_ok:
        print("  [info] Sophie1 scaffolding skipped (asphalt clearance)", flush=True)
    n_bay = 5
    h_sc = 17.5
    for k in (range(n_bay + 1) if sc_ok else ()):
        u = 0.8 + (L - 1.6) * k / n_bay
        wx = p0x + ux * u + nx * 1.15
        wz = p0z + uz * u + nz * 1.15
        add_obox_w(sc, wx, ym + (h_sc - 0.7) * 0.5, wz, 0.09, 0.09, h_sc + 0.7, s_yaw, "ScaffoldSteelDE")
    for lv in ([0, 1, 2, 3] if sc_ok else []):
        yl = ym + 1.4 + lv * 4.0
        for dx in (0.55, 1.15):
            wx = p0x + ux * (L * 0.5) + nx * dx
            wz = p0z + uz * (L * 0.5) + nz * dx
            add_obox_w(sc, wx, yl, wz, L - 1.2, 0.08, 0.10, s_yaw, "ScaffoldSteelDE")
        # toe board
        wx = p0x + ux * (L * 0.5) + nx * 1.55
        wz = p0z + uz * (L * 0.5) + nz * 1.55
        add_obox_w(sc, wx, yl + 0.16, wz, L - 1.4, 0.04, 0.34, s_yaw, "ScaffoldSteelDE" if lv % 2 else "HoardingWhiteDE")
        # diagonal timber plank
        add_obox_w(sc, wx, yl - 0.05, wz, L - 1.2, 0.28, 0.05, s_yaw, "HoardingWhiteDE")
    # Cycle 16 bespoke construction-site structure: vertical concrete frame fins every bay on all faces,
    # orange-red safety netting strips on scaffold, tower crane mast + jib + hook block, site container cabin
    for _i in range(4):
        _fr = faces[_i]
        _Lf = _fr["L"]
        if _Lf < 4.0:
            continue
        _u_, _v_, _n1, _n2 = _fr["ux"], _fr["uz"], _fr["nx"], _fr["nz"]
        _q0x, _q0z = _fr["p0"]
        _nf = max(2, int(round(_Lf / 3.6)))
        for _k in range(_nf + 1):
            _uf = _Lf * _k / _nf
            _uf = min(max(_uf, 0.16), _Lf - 0.16)
            _add_quad_w(sc, (_q0x + _u_ * (_uf - 0.13) + _n1 * 0.09, ym - 0.05, _q0z + _v_ * (_uf - 0.13) + _n2 * 0.09),
                        (_q0x + _u_ * (_uf + 0.13) + _n1 * 0.09, ym - 0.05, _q0z + _v_ * (_uf + 0.13) + _n2 * 0.09),
                        (_q0x + _u_ * (_uf + 0.13) + _n1 * 0.09, bh.eave_y - 0.10, _q0z + _v_ * (_uf + 0.13) + _n2 * 0.09),
                        (_q0x + _u_ * (_uf - 0.13) + _n1 * 0.09, bh.eave_y - 0.10, _q0z + _v_ * (_uf - 0.13) + _n2 * 0.09),
                        "ConcreteLightDE", (_n1, 0, _n2))
    if sc_ok:
        for _lv in (1, 2, 3):
            _yl = ym + 1.4 + _lv * 4.0
            _wx = p0x + ux * (L * 0.5) + nx * 1.82
            _wz = p0z + uz * (L * 0.5) + nz * 1.82
            add_obox_w(sc, _wx, _yl + 1.55, _wz, L - 2.4, 0.03, 2.60, s_yaw, "AwningGreenDE", skip_bottom=True)
            add_obox_w(sc, _wx, _yl - 0.25, _wz, L - 2.4, 0.03, 0.10, s_yaw, "AwningRedDE")
    # tower crane: mast at SE rear corner + jib + counter-jib + tie rods + trolley/hook
    _ccx, _ccz = poly_centroid(picked)
    _crx = _ccx + 7.6
    _crz = _ccz + 4.4
    if not FSB.has_asphalt_pad(_crx, _crz, pad=0.6):
        _cgy = float(FSB.hgt_at(_crx, _crz))
        _mast_top = _cgy + 46.0
        for _dz_ in (-0.55, 0.55):
            for _dx_ in (-0.55, 0.55):
                add_obox_w(sc, _crx + _dx_, _cgy + 23.0, _crz + _dz_, 0.14, 0.14, 46.0, 0.0, "CraneYellowDE", skip_bottom=True)
        for _kz in range(1, 16):
            _yb = _cgy + _kz * 3.0
            add_obox_w(sc, _crx, _yb, _crz, 1.22, 1.22, 0.10, 0.0, "CraneYellowDE", skip_bottom=True)
        # slewing platform + cab
        add_obox_w(sc, _crx, _mast_top - 0.6, _crz, 1.5, 1.5, 0.7, 0.0, "CraneYellowDE")
        add_obox_w(sc, _crx + 0.75, _mast_top + 0.35, _crz + 0.75, 1.15, 1.15, 1.25, 0.0, "HoardingWhiteDE", skip_bottom=True)
        # jib arm (32 m toward NW) + counter jib (10 m)
        _jy = _mast_top + 0.55
        add_obox_w(sc, _crx - 12.0, _jy, _crz - 5.0, 32.0, 0.85, 0.55, math.atan2(-5.0, -24.0), "CraneYellowDE", skip_bottom=True)
        add_obox_w(sc, _crx + 4.6, _jy, _crz + 1.2, 10.0, 0.90, 0.50, math.atan2(1.2, 4.6), "CraneYellowDE", skip_bottom=True)
        # apex tower + tie rods + counterweight blocks
        add_obox_w(sc, _crx, _jy + 3.2, _crz, 0.55, 0.55, 6.2, 0.0, "CraneYellowDE", skip_bottom=True)
        add_obox_w(sc, _crx - 13.5, _jy + 2.35, _crz - 5.6, 0.09, 0.09, 0.09, math.atan2(-5.6, -13.5), "ScaffoldSteelDE", skip_bottom=True)
        add_obox_w(sc, _crx + 5.5, _jy + 1.95, _crz + 1.5, 10.4, 0.10, 0.10, math.atan2(1.5, 5.5), "ScaffoldSteelDE", skip_bottom=True)
        add_obox_w(sc, _crx + 8.5, _jy + 0.25, _crz + 2.3, 2.6, 1.35, 1.55, math.atan2(1.2, 4.6), "ConcreteLightDE", skip_bottom=True)
        # trolley + hoist cable + hook block
        _tx = _crx - 9.0; _tz = _crz - 3.75
        add_obox_w(sc, _tx, _jy + 0.25, _tz, 1.1, 0.95, 0.35, math.atan2(-5.0, -24.0), "ScaffoldSteelDE", skip_bottom=True)
        add_obox_w(sc, _tx, _jy - 7.5, _tz, 0.06, 0.06, 15.0, 0.0, "ScaffoldSteelDE", skip_bottom=True)
        add_obox_w(sc, _tx, _jy - 15.4, _tz, 0.36, 0.36, 0.72, 0.0, "CraneYellowDE", skip_bottom=True)
    # site storage container cabin on asphalt-clear side (south-west of building)
    _scx = _ccx - 9.5
    _scz = _ccz + 5.5
    if not FSB.has_asphalt_pad(_scx, _scz, pad=1.4):
        _sgy = float(FSB.hgt_at(_scx, _scz))
        add_obox_w(sc, _scx, _sgy + 1.32, _scz, 5.8, 2.35, 2.55, s_yaw, "RecycleBlueDE")
        add_obox_w(sc, _scx, _sgy + 2.62, _scz, 5.9, 2.45, 0.12, s_yaw, "ConcreteLightDE")
        add_obox_w(sc, _scx + 1.1 * math.cos(s_yaw) - 1.2 * math.sin(s_yaw), _sgy + 1.55,
                   _scz + 1.1 * math.sin(s_yaw) + 1.2 * math.cos(s_yaw), 1.1, 0.04, 0.85, s_yaw, "THA7WindowAtlasDE", skip_bottom=True)
    # safety hoarding boards on lower two bays facing street
    if sc_ok:
        sk = sc.mat_bank.make_shop_sign_tex("BAUSTELLE SOPHIENSTRASSE 1", bg_rgb=(196, 132, 20), fg_rgb=(24, 24, 24))
        _add_quad_w(sc, *[(p0x + ux * (L * 0.5 + du) + nx * 1.58, ym + 2.65 + dv, p0z + uz * (L * 0.5 + du) + nz * 1.58)
                          for du, dv in ((-2.8, -0.32), (2.8, -0.32), (2.8, 0.32), (-2.8, 0.32))],
                    sk, (nx, 0, nz), uv_rect=(0, 0, 1, 1))
    # building hoist mast near right edge on street face
    hx = p0x + ux * (L - 0.6) + nx * 0.78
    hz = p0z + uz * (L - 0.6) + nz * 0.78
    if all(not FSB.has_asphalt_pad(hx + ox, hz + oz, pad=0.10) for ox in (-0.5, 0.5) for oz in (-0.5, 0.5)):
        add_box_w(sc, hx - 0.45, hx + 0.45, ym - 0.70, ym + 24.0, hz - 0.45, hz + 0.45, "HoardingRedDE")
        add_box_w(sc, hx - 0.9, hx + 0.9, ym + 23.2, ym + 24.4, hz - 0.75, hz + 0.75, "GalvSteelDE")
    # Tower crane beside the construction site (clear of asphalt)
    crx, crz = 5417.5, -6440.5
    if _grid_clear_world([(crx + ox, crz + oz) for ox in (-2.2, 0.0, 2.2) for oz in (-2.2, 0.0, 2.2)], margin=0.15, pad=0.25):
        gy_cr = float(FSB.hgt_at(crx, crz))
        crane_h = 42.0
        # crane mast (lattice-esque 4 legs + cross ties)
        for lx in (-0.65, 0.65):
            for lz in (-0.65, 0.65):
                add_obox_w(sc, crx + lx, gy_cr + crane_h * 0.5, crz + lz, 0.16, 0.16, crane_h, 0.0, "CraneYellowDE")
        for k in range(0, 14):
            yl = gy_cr + 1.5 + k * 2.9
            add_obox_w(sc, crx, yl, crz, 1.46, 1.46, 0.14, 0.0, "CraneYellowDE", skip_bottom=True)
            add_obox_w(sc, crx, yl, crz, 1.40, 0.10, 1.40, 0.0 if k % 2 == 0 else math.pi * 0.5, "ScaffoldSteelDE")
        # slewing unit + operator cab
        add_obox_w(sc, crx, gy_cr + crane_h + 0.3, crz, 2.2, 2.2, 0.7, 0.0, "CraneYellowDE")
        add_obox_w(sc, crx + 1.15, gy_cr + crane_h - 0.5, crz, 1.2, 1.3, 1.5, 0.0, "ConcreteLightDE")
        # jib (long horizontal arm pointing SE toward center) + counter-jib + counterweights
        jib_yaw = math.radians(38.0)
        jc, js = math.cos(jib_yaw), math.sin(jib_yaw)
        jib_len = 26.0
        add_obox_w(sc, crx + jc * (jib_len * 0.5 - 1.0), gy_cr + crane_h + 1.05, crz + js * (jib_len * 0.5 - 1.0),
                   jib_len, 1.0, 0.85, jib_yaw, "CraneYellowDE")
        # counter-jib back arm + concrete counterweight
        add_obox_w(sc, crx - jc * 5.2, gy_cr + crane_h + 1.05, crz - js * 5.2, 9.0, 1.1, 0.85, jib_yaw, "CraneYellowDE")
        add_obox_w(sc, crx - jc * 8.8, gy_cr + crane_h + 0.35, crz - js * 8.8, 1.8, 1.7, 1.9, jib_yaw, "concrete_conc")
        # A-frame cathead + tie bars
        add_obox_w(sc, crx, gy_cr + crane_h + 3.4, crz, 0.55, 0.55, 4.6, 0.0, "CraneYellowDE")
        _add_quad_w(sc, (crx, gy_cr + crane_h + 5.6, crz),
                    (crx + jc * 18.0, gy_cr + crane_h + 1.5, crz + js * 18.0),
                    (crx + jc * 18.12, gy_cr + crane_h + 1.5, crz + js * 18.12),
                    (crx, gy_cr + crane_h + 5.72, crz), "ScaffoldSteelDE", (js, 0.3, -jc))
        _add_quad_w(sc, (crx, gy_cr + crane_h + 5.6, crz),
                    (crx - jc * 7.6, gy_cr + crane_h + 1.5, crz - js * 7.6),
                    (crx - jc * 7.72, gy_cr + crane_h + 1.5, crz - js * 7.72),
                    (crx, gy_cr + crane_h + 5.72, crz), "ScaffoldSteelDE", (-js, 0.3, jc))
        # hoist cable + hook block
        add_obox_w(sc, crx + jc * 16.5, gy_cr + crane_h * 0.56, crz + js * 16.5, 0.05, 0.05, crane_h * 0.92, 0.0, "plinth_dark_de")
        add_obox_w(sc, crx + jc * 16.5, gy_cr + 11.2, crz + js * 16.5, 0.55, 0.42, 0.75, jib_yaw, "HoardingRedDE")
    # perimeter site hoarding along street-side lower bays (red/white panels)
    if sc_ok:
        for k in range(5):
            u = 1.0 + (L - 2.0) * (k + 0.5) / 5.0
            hxp = p0x + ux * u + nx * 2.45
            hzp = p0z + uz * u + nz * 2.45
            if _grid_clear_world([(hxp, hzp)], margin=0.05, pad=0.10):
                add_obox_w(sc, hxp, ym + 1.05, hzp, (L - 2.0) / 5.0 - 0.12, 0.08, 2.10, s_yaw,
                           "HoardingRedDE" if k % 2 == 0 else "HoardingWhiteDE")
        # site hoist mesh / material platform at 3rd floor
        mxp = p0x + ux * (L * 0.30) + nx * 1.55
        mzp = p0z + uz * (L * 0.30) + nz * 1.55
        add_obox_w(sc, mxp, ym + 9.3, mzp, 4.6, 1.15, 0.14, s_yaw, "HoardingWhiteDE")
        add_obox_w(sc, mxp, ym + 10.15, mzp, 4.6, 0.12, 1.55, s_yaw, "HoardingRedDE")
        add_obox_w(sc, mxp, ym + 10.95, mzp, 4.8, 0.14, 0.16, s_yaw, "ScaffoldSteelDE")


def build_block182(sc, srect, obbs):
    wa = [(5722.4, -6312.2), (5727.5, -6324.9), (5759.2, -6312.6), (5754.2, -6300.2)]
    # SE tail wing of the L-shaped perimeter block (covers missing south-east remainder)
    wb = [(5759.3, -6318.0), (5748.4, -6317.5), (5748.0, -6325.5), (5758.9, -6326.0)]
    pa = pick_rect(FSB, wa, srect, min_area=260.0, min_w=8.0, pads=(0.40, 0.28, 0.18), factors=(1.0, 0.96, 0.92, 0.88, 0.84))
    if pa is not None:
        bh = sc.add_building(footprint_xz=pa, floors=3, floor_h=2.62, roof="hip",
                             roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.65,
                             mask=False, collider=True, name="ks028_block182_wing_a")
        obbs.append(rect_obb(pa))
        dress_building(sc, bh, 11, roof_kind="hip", balconies=False, clutter=True)
        _hero_cornice(sc, bh, [bh.faces[str(i)] for i in range(bh.n_edges)], overhang=0.30, h=0.34, dentil=True, mat="SandstoneTrimDE", dentil_mat="ConcreteLightDE")
    else:
        print("  [warn] block182 wing A pick failed", flush=True)
    pb = pick_rect(FSB, wb, srect, min_area=45.0, min_w=4.0, pads=(0.36, 0.26, 0.18), factors=(1.0, 0.96, 0.92, 0.86, 0.80))
    if pb is not None:
        bh2 = sc.add_building(footprint_xz=pb, floors=3, floor_h=2.62, roof="hip",
                              roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.65,
                              mask=False, collider=True, name="ks028_block182_wing_b")
        obbs.append(rect_obb(pb))
        dress_building(sc, bh2, 12, roof_kind="hip", balconies=False, clutter=True)
        _hero_cornice(sc, bh2, [bh2.faces[str(i)] for i in range(bh2.n_edges)], overhang=0.30, h=0.34, dentil=True, mat="SandstoneTrimDE", dentil_mat="ConcreteLightDE")
    else:
        print("  [warn] block182 wing B pick failed", flush=True)


def build_parkhaus191(sc, srect, obbs):
    poly = [(5739.7, -6299.2), (5734.6, -6284.8), (5730.0, -6271.4), (5745.5, -6265.9), (5752.2, -6284.1), (5755.6, -6293.3)]
    picked = pick_rect(FSB, poly, srect, min_area=180.0, min_w=9.0, pads=(0.40, 0.28, 0.18), factors=(0.92, 0.86, 0.80, 0.74, 0.68, 0.62))
    if picked is None:
        print("  [warn] Parkhaus 191 skipped (asphalt overlap)", flush=True)
        return
    bh = sc.add_building(footprint_xz=picked, floors=3, floor_h=3.10, roof="flat",
                         roof_mat="concrete_conc", wall_mat="concrete_conc", plinth_h=0.65,
                         mask=False, collider=True, name="ks028_parkhaus_philosophenweg40")
    obbs.append(rect_obb(picked))
    faces = [bh.faces[str(i)] for i in range(4)]
    ym = bh.plinth_top_y
    for i in range(4):
        fr = faces[i]
        L = fr["L"]
        if L < 4.0:
            continue
        for fl in range(3):
            yb = ym + fl * bh.floor_h + 0.35
            hh = min(1.55, bh.floor_h - 0.9)
            _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * (L * 0.08 + du) + fr["nx"] * 0.04,
                               yb + dv, fr["p0"][1] + fr["uz"] * (L * 0.08 + du) + fr["nz"] * 0.04)
                              for du, dv in ((0.0, 0.0), (L * 0.84, 0.0), (L * 0.84, hh), (0.0, hh))],
                        "SpandrelPanelDE", (fr["nx"], 0, fr["nz"]), uv_rect=(0.02, 0.02, 0.98, 0.98))
            # slab edge
            _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * (L * 0.04 + du) + fr["nx"] * 0.06,
                               ym + fl * bh.floor_h + 0.05 + dv, fr["p0"][1] + fr["uz"] * (L * 0.04 + du) + fr["nz"] * 0.06)
                              for du, dv in ((0.0, 0.0), (L * 0.92, 0.0), (L * 0.92, 0.20), (0.0, 0.20))],
                        "ConcreteLightDE", (fr["nx"], 0, fr["nz"]))
    _hero_cornice(sc, bh, faces, overhang=0.28, h=0.38, dentil=True, mat="ConcreteLightDE", dentil_mat="ConcreteLightDE")
    _hero_mansard_cap(sc, bh, faces, inset=1.3, h=1.45, wall_mat="concrete_conc", roof_mat="roof_slate_de", trim_mat="ConcreteLightDE")
    skp = sc.mat_bank.make_shop_sign_tex("P", bg_rgb=(20, 66, 152), fg_rgb=(248, 248, 248))
    fe = max(range(4), key=lambda i: faces[i]["nz"])
    fr = faces[fe]
    L = fr["L"]
    _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * (L * 0.5 + du) + fr["nx"] * 0.10,
                       bh.eave_y + 1.15 + dv, fr["p0"][1] + fr["uz"] * (L * 0.5 + du) + fr["nz"] * 0.10)
                      for du, dv in ((-1.15, -1.15), (1.15, -1.15), (1.15, 1.15), (-1.15, 1.15))],
                skp, (fr["nx"], 0, fr["nz"]), uv_rect=(0, 0, 1, 1))


def build_kiosk_kw(sc, srect, obbs):
    # small vacant shop building (Building_DEHE06180000xbUi ~ 18 m2, h 5.3)
    poly = [(5633.1, -6181.5), (5624.5, -6184.9), (5628.2, -6194.2), (5636.9, -6190.8)]
    picked = pick_rect(FSB, poly, srect, min_area=28.0, min_w=4.0, pads=(0.42, 0.30, 0.20), factors=(1.0, 0.92, 0.85, 0.78))
    if picked is None:
        print("  [warn] kiosk skipped", flush=True)
        return
    bh = sc.add_building(footprint_xz=picked, floors=1, floor_h=4.05, roof="flat",
                         roof_mat="concrete_conc", wall_mat="plaster_grey_de", plinth_h=0.55,
                         mask=False, collider=True, name="ks028_vacant_kiosk_tischbein")
    obbs.append(rect_obb(picked))
    faces = [bh.faces[str(i)] for i in range(4)]
    fr = max(faces, key=lambda f: f["L"])
    sk = sc.mat_bank.make_shop_sign_tex("ZU VERMIETEN", bg_rgb=(210, 196, 60), fg_rgb=(24, 24, 24))
    L = fr["L"]
    _window(sc, fr, L * 0.5, bh.plinth_top_y + 1.05, L * 0.55, 1.85, frame_mat="DarkMetalFrameDE", style="simple")
    _add_quad_w(sc, *[(fr["p0"][0] + fr["ux"] * (L * 0.5 + du) + fr["nx"] * 0.06,
                       bh.plinth_top_y + 3.25 + dv, fr["p0"][1] + fr["uz"] * (L * 0.5 + du) + fr["nz"] * 0.06)
                      for du, dv in ((-1.15, -0.26), (1.15, -0.26), (1.15, 0.26), (-1.15, 0.26))],
                sk, (fr["nx"], 0, fr["nz"]), uv_rect=(0, 0, 1, 1))


def build_carport_sw(sc, brect, obbs):
    # Building_DEHE06180001aVEI carport (13 m2) and 1aVEJ (21 m2) near Rubensstrasse
    for idx, poly, nm in (
        (0, [(5512.6, -6050.1), (5513.8, -6055.4), (5521.7, -6053.6), (5520.6, -6048.4)], "ks028_carport_a"),
        (1, [(5517.0, -6046.8), (5518.9, -6053.1), (5525.9, -6051.0), (5524.0, -6044.7)], "ks028_carport_b"),
    ):
        picked = pick_rect(FSB, poly, brect, min_area=14.0, min_w=3.0, pads=(0.40, 0.28, 0.18), factors=(1.0, 0.94, 0.88, 0.80))
        if picked is None:
            continue
        cx, cz = poly_centroid(picked)
        ob = rect_obb(picked)
        yaw = math.atan2(ob["uz"], ob["ux"])
        gy = float(FSB.surface_y(cx, cz, mode="max_ground"))
        L = 2.0 * ob["hL"]
        W = 2.0 * ob["hW"]
        # 4 posts + flat roof slab
        for su in (-1, 1):
            for sv in (-1, 1):
                px = cx + (su * (ob["hL"] - 0.35)) * ob["ux"] - (sv * (ob["hW"] - 0.35)) * (-ob["uz"])
                pz = cz + (su * (ob["hL"] - 0.35)) * ob["uz"] + (sv * (ob["hW"] - 0.35)) * ob["ux"]
                add_cyl_w(sc, px, pz, gy - 0.45, gy + 2.45, 0.08, "GalvSteelDE", segs=6, cap_top=True)
        add_obox_w(sc, cx, gy + 2.55, cz, L + 0.5, W + 0.5, 0.22, yaw, "roof_metal_de")
        obbs.append(ob)


# ==============================================================================
# Street-scape helpers (curbs / zebra / trees / hedges / lamps / furniture)
# ==============================================================================

def _smooth_y(ys):
    if len(ys) >= 3:
        for _ in range(2):
            ys = [ys[0]] + [0.25 * ys[i - 1] + 0.5 * ys[i] + 0.25 * ys[i + 1] for i in range(1, len(ys) - 1)] + [ys[-1]]
    return ys


def _make_run(sc, samples, side, offset, width, name="", max_slope=0.085):
    """Given dense centerline samples (x,z), offset to one side and emit curb + paver strip."""
    n = len(samples)
    if n < 3:
        return None
    # local normals (left of travel direction)
    norms = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        dx, dz = samples[i1][0] - samples[i0][0], samples[i1][1] - samples[i0][1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        norms.append((nx * side, nz * side))
    pts = [(samples[i][0] + norms[i][0] * offset, samples[i][1] + norms[i][1] * offset) for i in range(n)]
    # all points clear
    for (x, z) in pts:
        if not _fast_clear(x, z, 1) or FSB.has_asphalt_pad(x, z, pad=0.14):
            return None
    # ground heights
    ys = [float(FSB.hgt_at(x, z)) + 0.085 for (x, z) in pts]
    ys = _smooth_y(ys)
    ys = _smooth_y(ys)
    # slope check
    for i in range(n - 1):
        ds = math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        if ds < 0.2 or abs(ys[i + 1] - ys[i]) / ds > max_slope:
            return None
    curb_w = 0.18
    paver_w = width
    segs = 0
    for i in range(n - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        nx0, nz0 = norms[i]
        nx1, nz1 = norms[i + 1]
        y0, y1 = ys[i], ys[i + 1]
        yt0, yt1 = y0 + 0.055, y1 + 0.055
        yb0, yb1 = y0 - 0.35, y1 - 0.35
        # lateral offsets: curb on sidewalk side from 0 .. curb_w, paver curb_w .. curb_w+paver_w
        p00 = (x0, z0)
        p01 = (x1, z1)
        p10 = (x0 + nx0 * curb_w, z0 + nz0 * curb_w)
        p11 = (x1 + nx1 * curb_w, z1 + nz1 * curb_w)
        p20 = (x0 + nx0 * (curb_w + paver_w), z0 + nz0 * (curb_w + paver_w))
        p21 = (x1 + nx1 * (curb_w + paver_w), z1 + nz1 * (curb_w + paver_w))
        # curbside riser (faces road side = -normal)
        _add_quad_w(sc, (p00[0], yb0, p00[1]), (p01[0], yb1, p01[1]), (p01[0], yt1, p01[1]), (p00[0], yt0, p00[1]),
                    "granite_de", (-nx0, 0, -nz0))
        # curb top
        _add_quad_w(sc, (p00[0], yt0, p00[1]), (p01[0], yt1, p01[1]), (p11[0], yt1, p11[1]), (p10[0], yt0, p10[1]),
                    "granite_de", (0, 1, 0))
        # paver top (2 mm below curb top)
        _add_quad_w(sc, (p10[0], yt0 - 0.004, p10[1]), (p11[0], yt1 - 0.004, p11[1]),
                    (p21[0], yt1 - 0.004, p21[1]), (p20[0], yt0 - 0.004, p20[1]), "concrete_block_de", (0, 1, 0), uv_scale=0.5)
        # outer paver skirt
        _add_quad_w(sc, (p20[0], yt0 - 0.37, p20[1]), (p21[0], yt1 - 0.37, p21[1]),
                    (p21[0], yt1 - 0.004, p21[1]), (p20[0], yt0 - 0.004, p20[1]), "plinth_dark_de", (nx0, 0, nz0))
        segs += 1
    total_len = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(n - 1))
    return {"pts": pts, "norms": norms, "ys": ys, "len": total_len, "name": name, "offset": offset}


def add_street_runs(sc, srect, streets, street_names, max_runs=8, max_len=160.0, obbs=None, max_slope=0.105):
    rx0, rx1, rz0, rz1 = srect
    ix0, ix1, iz0, iz1 = rx0 + 1.2, rx1 - 1.2, rz0 + 1.2, rz1 - 1.2
    obbs = obbs or []
    cands = []
    seen_mids = []
    for nm in street_names:
        for st in streets:
            if (st.get("name") or "") != nm:
                continue
            geom = st.get("geometry_world") or []
            if len(geom) < 2:
                continue
            chains = []
            seg = []
            for p in geom:
                wx, wz = float(p[0]), float(p[1])
                if ix0 <= wx <= ix1 and iz0 <= wz <= iz1:
                    seg.append((wx, wz))
                else:
                    if len(seg) >= 2:
                        chains.append(seg)
                    seg = []
            if len(seg) >= 2:
                chains.append(seg)
            for ch in chains:
                dense = [ch[0]]
                for i in range(len(ch) - 1):
                    a, b = ch[i], ch[i + 1]
                    L = math.hypot(b[0] - a[0], b[1] - a[1])
                    if L < 0.5:
                        continue
                    k = max(1, int(math.ceil(L / 4.5)))
                    for q in range(1, k + 1):
                        t = q / k
                        dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
                if len(dense) < 3:
                    continue
                for side in (1, -1):
                    # pick clear offsets for this chain+side (Cycle 5: extra offsets recover
                    # Emilienstrasse / Wichernweg / Pfannkuch / Stillingstrasse runs on steep terrain)
                    for off, width in ((4.0, 1.8), (4.7, 1.9), (3.4, 1.7), (5.5, 1.8), (6.3, 1.7),
                                       (3.1, 1.65), (3.8, 1.75), (7.0, 1.7)):
                        valid = []
                        for i in range(len(dense)):
                            i0 = max(0, i - 1)
                            i1 = min(len(dense) - 1, i + 1)
                            dx, dz = dense[i1][0] - dense[i0][0], dense[i1][1] - dense[i0][1]
                            L = math.hypot(dx, dz) or 1.0
                            nx, nz = -dz / L * side, dx / L * side
                            ok = True
                            for d_ in (off, off + width * 0.5, off + width):
                                px = dense[i][0] + nx * d_
                                pz = dense[i][1] + nz * d_
                                if not (ix0 <= px <= ix1 and iz0 <= pz <= iz1) or not _fast_clear(px, pz, 1) or FSB.has_asphalt_pad(px, pz, pad=0.14):
                                    ok = False
                                    break
                            if ok and obbs:
                                for d_ in (off + 0.05, off + width * 0.5, off + width - 0.05):
                                    px = dense[i][0] + nx * d_
                                    pz = dense[i][1] + nz * d_
                                    if obb_blocked(obbs, px, pz, margin=0.22):
                                        ok = False
                                        break
                            valid.append(ok)
                        got_any = False
                        idx = 0
                        while idx < len(valid):
                            if not valid[idx]:
                                idx += 1
                                continue
                            j = idx
                            while j < len(valid) and valid[j]:
                                j += 1
                            sub = dense[idx:j]
                            if 3 <= len(sub) <= 45:
                                d_pts = []
                                for i in range(len(sub)):
                                    i0 = max(0, i - 1)
                                    i1 = min(len(sub) - 1, i + 1)
                                    dx, dz = sub[i1][0] - sub[i0][0], sub[i1][1] - sub[i0][1]
                                    L = math.hypot(dx, dz) or 1.0
                                    nx, nz = -dz / L * side, dx / L * side
                                    d_pts.append((sub[i][0] + nx * off, sub[i][1] + nz * off))
                                ys = _smooth_y([float(FSB.hgt_at(x, z)) + 0.085 for (x, z) in d_pts])
                                ys = _smooth_y(ys)
                                sl_ok = True
                                for i in range(len(d_pts) - 1):
                                    ds = math.hypot(d_pts[i + 1][0] - d_pts[i][0], d_pts[i + 1][1] - d_pts[i][1])
                                    if ds < 0.2 or abs(ys[i + 1] - ys[i]) / ds > max_slope:
                                        sl_ok = False
                                        break
                                if sl_ok:
                                    slen = sum(math.hypot(sub[i + 1][0] - sub[i][0], sub[i + 1][1] - sub[i][1]) for i in range(len(sub) - 1))
                                    if slen >= 8.5:
                                        cands.append((slen, nm, side, off, width, sub))
                                        got_any = True
                            idx = j
                        # do not break on first offset: try all offsets so shorter clear stretches
                        # on the opposite edge / narrower verge can still yield runs
    cands.sort(key=lambda t: -t[0])
    runs = []
    for slen, nm, side, off, width, sub in cands:
        if len(runs) >= max_runs:
            break
        mid = sub[len(sub) // 2]
        if any(math.hypot(mid[0] - mx_, mid[1] - mz_) < 12.0 for mx_, mz_ in seen_mids):
            continue
        r = _make_run(sc, sub, side, off, width, name=nm, max_slope=max_slope)
        if r is not None and r["len"] >= 8.5:
            runs.append(r)
            seen_mids.append(mid)
    return runs


def _zebra(sc, p0, p1, width=3.0):
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.0:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    bar_w, gap = 0.50, 0.50
    margin = max(0.25, (L - 5.0) * 0.12)
    usable = L - 2.0 * margin
    if usable < 1.6:
        return 0
    nbars = max(2, int(usable / (bar_w + gap)))
    pitch = usable / nbars
    nv = max(1, int(math.ceil(width / 1.0)))
    placed = 0
    for b in range(nbars):
        uc = margin + (b + 0.5) * pitch
        u0, u1 = uc - bar_w * 0.5, uc + bar_w * 0.5
        for vi in range(nv):
            va = -width * 0.5 + width * vi / nv
            vb = -width * 0.5 + width * (vi + 1) / nv
            corners = [
                (x0 + ux * u0 + vx * va, z0 + uz * u0 + vz * va),
                (x0 + ux * u0 + vx * vb, z0 + uz * u0 + vz * vb),
                (x0 + ux * u1 + vx * vb, z0 + uz * u1 + vz * vb),
                (x0 + ux * u1 + vx * va, z0 + uz * u1 + vz * va),
            ]
            mid = (0.5 * (corners[0][0] + corners[2][0]), 0.5 * (corners[0][1] + corners[2][1]))
            chk = corners + [mid]
            if not all(FSB.has_asphalt(qx, qz) for qx, qz in chk):
                continue
            pts = []
            for qx, qz in corners:
                ry = _asph_y_exact(qx, qz)
                pts.append((qx, ry + 0.020, qz))
            _add_quad_w(sc, pts[0], pts[1], pts[2], pts[3], "RM_ZebraWhiteDE", (0, 1, 0))
            placed += 1
    return placed


def _snap_to_asphalt(wx, wz, max_r=6.5):
    if FSB.has_asphalt(wx, wz):
        return (wx, wz, 0.0)
    for rad in [i * 0.25 for i in range(1, int(max_r / 0.25) + 1)]:
        for k in range(24):
            a = math.tau * k / 24.0
            x, z = wx + rad * math.cos(a), wz + rad * math.sin(a)
            if FSB.has_asphalt(x, z):
                return (x, z, rad)
    return None


def _road_tangent_at(roads_json, x, z, max_dist=15.0):
    """Find nearest road edge tangent (ux, uz) and road width at (x,z)."""
    best = None
    for rd in roads_json:
        w = float(rd.get("width_m") or 0.0)
        if w < 4.0 or w > 16.0:
            continue
        pts = rd.get("pts") or []
        for i in range(len(pts) - 1):
            ax, az = pts[i][0], pts[i][2]
            bx, bz = pts[i + 1][0], pts[i + 1][2]
            dx, dz = bx - ax, bz - az
            L2 = dx * dx + dz * dz
            if L2 < 1e-6:
                continue
            t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / L2))
            px, pz = ax + dx * t, az + dz * t
            d = math.hypot(x - px, z - pz)
            if d <= max(w * 0.85, max_dist) and (best is None or (d - w * 0.5) < best[0]):
                L = math.sqrt(L2)
                best = (d - w * 0.5, dx / L, dz / L, w)
    return best


def _stop_lines(sc, sx, sz, roads_json):
    """Adaptive white lane stop lines flanking a zebra crossing at +/-2.1..2.8 m along traffic."""
    rt = _road_tangent_at(roads_json, sx, sz, max_dist=14.0)
    if rt is None:
        return 0
    off, tux, tuz, rw = rt
    px, pz = -tuz, tux
    half = min(rw * 0.5 + 0.35, 7.0)
    if half < 1.8:
        return 0
    placed = 0
    for dist in (2.1, 2.4, 2.8):
        for sgn in (-1.0, 1.0):
            cx0 = sx + tux * dist * sgn
            cz0 = sz + tuz * dist * sgn
            found = None
            for sw in (0.22, 0.18):
                for frac0, frac1 in ((0.12, 0.86), (0.15, 0.78), (0.18, 0.70), (0.22, 0.62), (0.26, 0.55), (0.30, 0.50)):
                    for lside in (-1.0, 1.0):
                        a0 = lside * frac0 * half
                        a1 = lside * frac1 * half
                        corners = [(cx0 + tux * dt + px * da, cz0 + tuz * dt + pz * da)
                                   for dt, da in ((-sw, a0), (-sw, a1), (sw, a1), (sw, a0))]
                        mids = []
                        for dt in (-sw, 0.0, sw):
                            for da in ((a0 + a1) * 0.5, a0, a1):
                                mids.append((cx0 + tux * dt + px * da, cz0 + tuz * dt + pz * da))
                        if all(FSB.has_asphalt(qx, qz) for qx, qz in corners + mids):
                            found = corners
                            break
                    if found is not None:
                        break
                if found is not None:
                    break
            if found is not None:
                pts = [(qx, _asph_y_exact(qx, qz) + 0.020, qz) for qx, qz in found]
                _add_quad_w(sc, pts[0], pts[1], pts[2], pts[3], "RM_WhiteStripeDE", (0, 1, 0))
                placed += 1
                break
    return placed


def add_extra_zebras(sc, srect, sites, roads_json, obbs=None):
    """Place zebra crossings + stop lines + Z350 signs at verified junction sites."""
    rx0, rx1, rz0, rz1 = srect
    used = []
    total = 0
    stops = 0
    for (sx, sz) in sites:
        rt = _road_tangent_at(roads_json, sx, sz, max_dist=14.0)
        if rt is None:
            continue
        off, tux, tuz, rw = rt
        px, pz = -tuz, tux
        half = min(rw * 0.5 + 0.35, 7.0)
        if half < 2.2:
            continue
        best = None
        for shift in (0.0, -0.5, 0.5, -1.0, 1.0, -1.5, 1.5, -2.0, 2.0, -2.5, 2.5):
            cx = sx + px * shift
            cz = sz + pz * shift
            if not (rx0 + 1.0 <= cx <= rx1 - 1.0 and rz0 + 1.0 <= cz <= rz1 - 1.0):
                continue
            if any(math.hypot(cx - ux_, cz - uz_) < 12.0 for ux_, uz_ in used):
                continue
            if not FSB.has_asphalt(cx, cz):
                continue
            p0 = (cx - px * half, cz - pz * half)
            p1 = (cx + px * half, cz + pz * half)
            dx, dz = p1[0] - p0[0], p1[1] - p0[1]
            Ld = math.hypot(dx, dz)
            ux_, uz_ = dx / Ld, dz / Ld
            vx_, vz_ = -uz_, ux_
            margin = max(0.25, (Ld - 5.0) * 0.12)
            usable = Ld - 2.0 * margin
            if usable < 1.6:
                continue
            nbars = max(2, int(usable / 1.0))
            pitch = usable / nbars
            cnt = 0
            for b in range(nbars):
                uc = margin + (b + 0.5) * pitch
                u0, u1 = uc - 0.25, uc + 0.25
                good = True
                for vi in range(3):
                    va = -1.5 + 1.0 * vi
                    vb = va + 1.0
                    corners = [(p0[0] + ux_ * u0 + vx_ * va, p0[1] + uz_ * u0 + vz_ * va),
                               (p0[0] + ux_ * u0 + vx_ * vb, p0[1] + uz_ * u0 + vz_ * vb),
                               (p0[0] + ux_ * u1 + vx_ * vb, p0[1] + uz_ * u1 + vz_ * vb),
                               (p0[0] + ux_ * u1 + vx_ * va, p0[1] + uz_ * u1 + vz_ * va)]
                    chk = corners + [(0.5 * (corners[0][0] + corners[2][0]), 0.5 * (corners[0][1] + corners[2][1]))]
                    if not all(FSB.has_asphalt(qx, qz) for qx, qz in chk):
                        good = False
                if good:
                    cnt += 1
            if cnt >= 2 and (best is None or cnt > best[0]):
                best = (cnt, cx, cz, p0, p1)
        if best is None:
            continue
        cnt, cx, cz, p0, p1 = best
        npl = _zebra(sc, p0, p1, width=3.0)
        if npl >= 2:
            used.append((cx, cz))
            total += 1
            stops += _stop_lines(sc, cx, cz, roads_json)
            if obbs is not None:
                for (ex, ez), sgn_ in ((p0, -1.0), (p1, 1.0)):
                    qx = ex + px * 0.9 * sgn_
                    qz = ez + pz * 0.9 * sgn_
                    sp = safe_spot(sc, qx, qz, foot=0.4, pad=0.22, obbs=obbs, margin=1.2, srect=srect)
                    if sp is not None:
                        _stvo(sc, sp[0], sp[1], math.degrees(math.atan2(-tux, -tuz)) + (180.0 if sgn_ > 0 else 0.0), code="Z350")
    return total, stops


def add_zebras_osm(sc, srect, crossings, roads_json, max_cw=3):
    """Place RM_* zebra crossings aligned to exact OSM crossing coords & nearest road tangent."""
    rx0, rx1, rz0, rz1 = srect
    total = 0
    used = []
    # rank: zebra-ref / controlled first, then unmarked/marked
    scored = []
    for c in (crossings or []):
        wx, wz = c.get("wx"), c.get("wz")
        if wx is None or wz is None:
            continue
        wx, wz = float(wx), float(wz)
        if not (rx0 - 0.5 <= wx <= rx1 + 0.5 and rz0 - 0.5 <= wz <= rz1 + 0.5):
            continue
        tags = c.get("tags") or {}
        is_z = (str(tags.get("crossing_ref") or "").lower() == "zebra"
                or c.get("crossing") == "uncontrolled")
        scored.append((0 if is_z else 1, c["id"], wx, wz))
    scored.sort()
    for _, cid, wx, wz in scored:
        if total >= max_cw:
            break
        sn = _snap_to_asphalt(wx, wz, max_r=6.5)
        if sn is None:
            continue
        sx, sz, _ = sn
        if any(math.hypot(sx - ux_, sz - uz_) < 12.0 for ux_, uz_ in used):
            continue
        rt = _road_tangent_at(roads_json, sx, sz, max_dist=14.0)
        if rt is None:
            continue
        _, tux, tuz, rw = rt
        px_, pz_ = -tuz, tux
        half = min(rw * 0.5 + 0.35, 7.0)
        if half < 2.2:
            continue
        p0 = (sx - px_ * half, sz - pz_ * half)
        p1 = (sx + px_ * half, sz + pz_ * half)
        if not FSB.has_asphalt(sx, sz):
            continue
        npl = _zebra(sc, p0, p1, width=3.0)
        if npl >= 2:
            used.append((sx, sz))
            total += 1
            _stop_lines(sc, sx, sz, roads_json)
    return total


def add_zebras_auto(sc, srect, roads_json, max_cw=3, seed=0):
    rx0, rx1, rz0, rz1 = srect
    total = 0
    # pick roads overlapping this block with reasonable width
    cands = []
    for rd in roads_json:
        w = float(rd.get("width_m") or 0.0)
        if w < 5.0 or w > 15.0:
            continue
        pts = rd.get("pts") or []
        if len(pts) < 2:
            continue
        xs = [p[0] for p in pts]
        zs = [p[2] for p in pts]
        cx, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs))
        if not (rx0 + 4 <= cx <= rx1 - 4 and rz0 + 4 <= cz <= rz1 - 4):
            continue
        L = float(rd.get("length_m") or 0.0)
        if L < 16.0:
            continue
        cands.append((w, L, rd))
    cands.sort(key=lambda t: -t[0] * min(t[1], 80.0))
    used_centers = []
    for w, L, rd in cands:
        if total >= max_cw:
            break
        pts = rd["pts"]
        for frac in (0.35 + 0.07 * seed, 0.62 - 0.05 * seed, 0.48, 0.25, 0.75):
            if total >= max_cw:
                break
            # arc-length interpolate
            cum = [0.0]
            for i in range(len(pts) - 1):
                cum.append(cum[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][2] - pts[i][2]))
            if cum[-1] < 5.0:
                continue
            tgt = frac * cum[-1]
            idx = 0
            for i in range(len(cum) - 1):
                if cum[i] <= tgt <= cum[i + 1]:
                    idx = i
                    break
            segL = max(1e-6, cum[idx + 1] - cum[idx])
            tt = (tgt - cum[idx]) / segL
            cxp = pts[idx][0] + (pts[idx + 1][0] - pts[idx][0]) * tt
            czp = pts[idx][2] + (pts[idx + 1][2] - pts[idx][2]) * tt
            if not (rx0 + 5 <= cxp <= rx1 - 5 and rz0 + 5 <= czp <= rz1 - 5):
                continue
            if any(math.hypot(cxp - ux_, czp - uz_) < 28.0 for ux_, uz_ in used_centers):
                continue
            dx = pts[idx + 1][0] - pts[idx][0]
            dz = pts[idx + 1][2] - pts[idx][2]
            Ld = math.hypot(dx, dz)
            if Ld < 1.0:
                continue
            ux_, uz_ = dx / Ld, dz / Ld
            px_, pz_ = -uz_, ux_
            half = min(w * 0.5 + 0.4, 7.5)
            p0 = (cxp - px_ * half, czp - pz_ * half)
            p1 = (cxp + px_ * half, czp + pz_ * half)
            if not FSB.has_asphalt(cxp, czp):
                continue
            npl = _zebra(sc, p0, p1, width=3.0)
            if npl >= 3:
                used_centers.append((cxp, czp))
                total += 1
                _stop_lines(sc, cxp, czp, roads_json)
                break
    return total


# Cycle 6: steer placed tree canopies clear of the calibrated street-view camera sightlines
# (populated in main() from refs/sv_camera_truth.json; emptied by default).
SV_CAM_KEEPOUT = []


def _sv_cam_blocks_tree(tx, tz):
    for (cx, cz, fx, fz, clen, half_w) in SV_CAM_KEEPOUT:
        dx, dz = tx - cx, tz - cz
        if dx * dx + dz * dz < 9.0:
            return True
        along = dx * fx + dz * fz
        if 0.5 < along < clen:
            lat = abs(dx * fz - dz * fx)
            if lat < half_w * (0.45 + 0.55 * along / clen):
                return True
    return False


def add_trees_safe(sc, candidates, obbs, srect, placed_trees, species_cycle=("linden", "linden", "oak", "birch"), max_new=None):
    rx0, rx1, rz0, rz1 = srect
    count = 0
    for k, (tx, tz) in enumerate(candidates):
        if max_new is not None and count >= max_new:
            break
        if not (rx0 + 2.2 <= tx <= rx1 - 2.2 and rz0 + 2.2 <= tz <= rz1 - 2.2):
            continue
        if _sv_cam_blocks_tree(tx, tz):
            continue
        if not _fast_clear(tx, tz, 2):
            continue
        if FSB.has_asphalt_pad(tx, tz, pad=1.1):
            continue
        if obb_blocked(obbs, tx, tz, margin=1.7):
            continue
        if any(math.hypot(tx - px, tz - pz) < 7.4 for px, pz in placed_trees):
            continue
        sp = species_cycle[k % len(species_cycle)]
        try:
            sc.add_tree((tx, tz), species=sp, scale=0.82 + 0.04 * (k % 5), yaw_deg=(k * 73 + 19) % 360.0)
            if sc.tree_instances:
                sc.tree_instances[-1]["species"] = sp
            placed_trees.append((tx, tz))
            count += 1
        except Exception as exc:
            print("  [warn] tree fail:", exc, flush=True)
    return count


def _add_hedge_lean(sc, pts_xz, height=1.15, width=0.82, seed=42):
    rng = random.Random(seed)
    # dense along polyline every 0.8 m
    samples = [pts_xz[0]]
    for i in range(len(pts_xz) - 1):
        a, b = pts_xz[i], pts_xz[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(math.ceil(L / 0.8)))
        for k in range(1, n + 1):
            t = k / n
            samples.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    n = len(samples)
    if n < 2:
        return
    norms = []
    for i in range(n):
        i0, i1 = max(0, i - 1), min(n - 1, i + 1)
        dx, dz = samples[i1][0] - samples[i0][0], samples[i1][1] - samples[i0][1]
        L = math.hypot(dx, dz) or 1.0
        norms.append((-dz / L, dx / L))
    cw = width * 0.27
    gys = [float(sc.ground_y(p[0], p[1])) for p in samples]
    for i in range(n - 1):
        x0, z0 = samples[i]
        x1, z1 = samples[i + 1]
        nx0, nz0 = norms[i]
        nx1, nz1 = norms[i + 1]
        g0, g1 = gys[i], gys[i + 1]
        yb0, yb1 = g0 - 0.30, g1 - 0.30
        yt0, yt1 = g0 + height * 0.80, g1 + height * 0.80
        # core left/right/top
        a0 = (x0 + nx0 * cw, z0 + nz0 * cw)
        b0 = (x0 - nx0 * cw, z0 - nz0 * cw)
        a1 = (x1 + nx1 * cw, z1 + nz1 * cw)
        b1 = (x1 - nx1 * cw, z1 - nz1 * cw)
        _add_quad_w(sc, (a0[0], yb0, a0[1]), (a1[0], yb1, a1[1]), (a1[0], yt1, a1[1]), (a0[0], yt0, a0[1]),
                    "BotanicalLeafDarkDE", (nx0, 0.1, nz0))
        _add_quad_w(sc, (b0[0], yb0, b0[1]), (b1[0], yb1, b1[1]), (b1[0], yt1, b1[1]), (b0[0], yt0, b0[1]),
                    "BotanicalLeafDarkDE", (-nx0, 0.1, -nz0))
        _add_quad_w(sc, (b0[0], yt0, b0[1]), (b1[0], yt1, b1[1]), (a1[0], yt1, a1[1]), (a0[0], yt0, a0[1]),
                    "BotanicalLeafDarkDE", (0, 1, 0))
        # leaf cards
        for idx_ in (i,):
            wx_, wz_ = samples[idx_]
            gy_ = gys[idx_]
            nx_, nz_ = norms[idx_]
            for k in range(2):
                ang = rng.uniform(-0.8, 0.8)
                # card plane: tangent-ish horizontal axis rotated by ang, vertical axis tilted
                hx = (math.cos(ang) * (-nz_) + math.sin(ang) * nx_) * width * 0.62
                hz = (math.cos(ang) * nx_ + math.sin(ang) * nz_) * width * 0.62
                yb = gy_ - 0.30
                yt = gy_ + height * rng.uniform(0.85, 1.05)
                cx_ = wx_ + nx_ * rng.uniform(-width * 0.22, width * 0.22)
                cz_ = wz_ + nz_ * rng.uniform(-width * 0.22, width * 0.22)
                tl = rng.uniform(-0.35, 0.35)
                p0 = (cx_ - hx, yb, cz_ - hz)
                p1 = (cx_ + hx, yb, cz_ + hz)
                p2 = (cx_ + hx * 0.85 + tl * 0.2, yt, cz_ + hz * 0.85)
                p3 = (cx_ - hx * 0.85 + tl * 0.2, yt, cz_ - hz * 0.85)
                idxs = [sc.mesh.add_vert(*sc.to_local(*q)) for q in (p0, p1, p2, p3)]
                sc.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def add_hedges_from_runs(sc, runs, obbs, srect, max_hedges=3):
    rx0, rx1, rz0, rz1 = srect
    placed = 0
    for run in runs:
        if placed >= max_hedges:
            break
        pts, norms = run["pts"], run["norms"]
        if len(pts) < 7:
            continue
        # pts are already at run["offset"] (curbside); paver edge is +0.18+1.85 outward; place hedge 0.72 m outside paver
        out_d = 0.18 + 1.82 + 0.72
        for start in (len(pts) // 2 - 2, 2, max(2, len(pts) - 6)):
            if placed >= max_hedges or start < 1 or start + 4 >= len(pts):
                continue
            hp = []
            ok = True
            for i in range(start, start + 4):
                x = pts[i][0] + norms[i][0] * out_d
                z = pts[i][1] + norms[i][1] * out_d
                if not (rx0 + 2.0 <= x <= rx1 - 2.0 and rz0 + 2.0 <= z <= rz1 - 2.0):
                    ok = False
                    break
                if not _fast_clear(x, z, 1) or FSB.has_asphalt_pad(x, z, pad=0.35):
                    ok = False
                    break
                if obb_blocked(obbs, x, z, margin=0.85):
                    ok = False
                    break
                hp.append((x, z))
            if ok and len(hp) >= 3:
                _add_hedge_lean(sc, hp, height=1.12, width=0.80, seed=101 + placed + len(run["name"]))
                placed += 1
                break
    return placed


def _add_lamp_lean(sc, wx, wz, yaw=0.0, height=7.8):
    if not sc.register_lamp(wx, wz, min_dedup_m=15.0):
        return False
    gmin = float(FSB.hgt_at(wx, wz)) - 0.05
    yb = gmin - 0.35
    add_cyl_w(sc, wx, wz, yb, gmin + 0.55, 0.12, "plinth_dark_de", segs=8, cap_top=True)
    add_cyl_w(sc, wx, wz, gmin + 0.35, gmin + height, 0.06, "GalvSteelDE", segs=8, cap_top=True)
    ca, sa = math.cos(yaw), math.sin(yaw)
    ax, az = wx + ca * 0.85, wz + sa * 0.85
    add_obox_w(sc, ax, gmin + height - 0.04, az, 1.75, 0.075, 0.075, yaw, "GalvSteelDE")
    hx, hz = wx + ca * 1.65, wz + sa * 1.65
    add_obox_w(sc, hx, gmin + height - 0.06, hz, 0.66, 0.26, 0.18, yaw, "plinth_dark_de")
    add_obox_w(sc, hx, gmin + height - 0.17, hz, 0.48, 0.18, 0.04, yaw, "SpandrelPanelDE")
    return True


def add_lamps_from_runs(sc, runs, srect, obbs, spacing=36.0):
    rx0, rx1, rz0, rz1 = srect
    placed = 0
    for run in runs:
        pts, norms = run["pts"], run["norms"]
        acc = spacing * 0.5
        for i in range(1, len(pts) - 1):
            ds = math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
            acc += ds
            if acc < spacing:
                continue
            acc = 0.0
            # lamp offset just outside paver outer edge
            off = run["offset"] + 0.18 + 2.2 + 0.55
            # relative to street centerline: use run point + norm*(paver_width+0.55)
            wx = pts[i][0] + norms[i][0] * 2.75
            wz = pts[i][1] + norms[i][1] * 2.75
            if not (rx0 + 2.0 <= wx <= rx1 - 2.0 and rz0 + 2.0 <= wz <= rz1 - 2.0):
                continue
            if not _fast_clear(wx, wz, 1) or FSB.has_asphalt_pad(wx, wz, pad=0.45):
                continue
            if obb_blocked(obbs, wx, wz, margin=0.7):
                continue
            yaw = math.atan2(-norms[i][1], -norms[i][0])  # arm pointing toward road
            if _add_lamp_lean(sc, wx, wz, yaw=yaw, height=7.8):
                placed += 1
    return placed


def add_shelter_exact(sc, wx, wz, yaw_deg, obbs, srect):
    """Place an auto-grounded glass bus shelter after verifying its roof footprint is clear."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def tp(lx, ly):
        return (wx + lx * ca - ly * sa, wz - (lx * sa + ly * ca))

    pts = [tp(lx, ly) for lx in (-2.95, -1.45, 0.0, 1.45, 2.95) for ly in (-1.45, 0.0, 1.25)]
    for k in range(11):
        a = -2.95 + 5.9 * k / 10.0
        pts += [tp(a, -1.45), tp(a, 1.25)]
    for k in range(7):
        b = -1.45 + 2.7 * k / 6.0
        pts += [tp(-2.95, b), tp(2.95, b)]
    for (x, z) in pts:
        if not (srect[0] + 0.10 <= x <= srect[1] - 0.10 and srect[2] + 0.10 <= z <= srect[3] - 0.10):
            return None
        if FSB.has_asphalt_pad(x, z, pad=0.12) or not _fast_clear(x, z, 1):
            return None
        if obb_blocked(obbs, x, z, margin=0.15):
            return None
    try:
        res = sc.add_bus_shelter((wx, wz), float(yaw_deg), bays=2, style="de_glass_dark")
        n_sh = 0
        for cb in sc.collision_boxes:
            if cb.get("kind") == "bus_shelter":
                n_sh += 1
                cb["id"] = f"{sc.name}_bus_shelter_{n_sh}"
        return res
    except Exception as exc:
        print("  [warn] shelter exact:", exc, flush=True)
        return None


def add_lamps_extra(sc, spots, srect, obbs, avoid_fn=None):
    """Place verified street lamps at explicit clear spots (footprint + OBB + asphalt checked)."""
    placed = 0
    rx0, rx1, rz0, rz1 = srect
    for sp in spots:
        wx, wz = float(sp[0]), float(sp[1])
        yaw = float(sp[2]) if len(sp) > 2 else 0.0
        if not (rx0 + 2.0 <= wx <= rx1 - 2.0 and rz0 + 2.0 <= wz <= rz1 - 2.0):
            continue
        if avoid_fn is not None and avoid_fn(wx, wz):
            continue
        if not _fast_clear(wx, wz, 2) or FSB.has_asphalt_pad(wx, wz, pad=0.45):
            continue
        ok = True
        for k in range(8):
            a = math.tau * k / 8.0
            qx, qz = wx + 0.5 * math.cos(a), wz + 0.5 * math.sin(a)
            if FSB.has_asphalt_pad(qx, qz, pad=0.27) or not _fast_clear(qx, qz, 1):
                ok = False
                break
        if not ok:
            continue
        if obb_blocked(obbs, wx, wz, margin=0.75):
            continue
        if _add_lamp_lean(sc, wx, wz, yaw=yaw, height=7.8):
            placed += 1
    return placed


def safe_spot(sc, wx, wz, foot=0.6, pad=0.25, obbs=None, margin=1.2, srect=None, max_r=8.0):
    def ok(x, z):
        if srect is not None:
            if not (srect[0] + margin <= x <= srect[1] - margin and srect[2] + margin <= z <= srect[3] - margin):
                return False
        if not _fast_clear(x, z, 2 if (foot + pad) > 0.55 else 1):
            return False
        if FSB.has_asphalt_pad(x, z, pad=pad):
            return False
        for k in range(8):
            a = math.tau * k / 8.0
            if FSB.has_asphalt_pad(x + math.cos(a) * foot, z + math.sin(a) * foot, pad=pad * 0.6):
                return False
        if obbs is not None and obb_blocked(obbs, x, z, margin=foot + 0.25):
            return False
        return True

    if ok(wx, wz):
        return (wx, wz)
    for rad in (0.8, 1.4, 2.0, 2.8, 3.6, 4.6, 5.8, 7.0, max_r):
        for k in range(12):
            a = math.tau * k / 12.0
            tx, tz = wx + rad * math.cos(a), wz + rad * math.sin(a)
            if ok(tx, tz):
                return (tx, tz)
    return None


def _base_y_for(sc, wx, wz, r=0.6):
    ys = []
    for dx in (-r, 0.0, r):
        for dz in (-r, 0.0, r):
            try:
                ys.append(float(sc.fsb.surface_y(wx + dx, wz + dz, mode="max_ground")))
            except Exception:
                ys.append(float(sc.fsb.hgt_at(wx + dx, wz + dz)))
    return min(ys) - 0.08


def _bench_lean(sc, wx, wz, yaw, mat="FurnDE_Timber"):
    y = _base_y_for(sc, wx, wz, r=0.9)
    c, s_ = math.cos(yaw), math.sin(yaw)
    # two legs + seat slab + back rest
    for lx in (-0.72, 0.72):
        px = wx + lx * c
        pz = wz + lx * s_
        add_obox_w(sc, px, y + 0.22, pz, 0.10, 0.46, 0.44, yaw, "GalvSteelDE")
    add_obox_w(sc, wx, y + 0.47, wz, 1.85, 0.46, 0.07, yaw, mat)
    bx = wx - 0.21 * s_
    bz = wz + 0.21 * c
    add_obox_w(sc, bx, y + 0.78, bz, 1.85, 0.07, 0.50, yaw, mat)


def _bike_rack_lean(sc, wx, wz, yaw_deg=0.0):
    """Cycle 7: 2-hoop galvanized bike rack stand (lean, grounded via min ground)."""
    y = _base_y_for(sc, wx, wz, r=0.55)
    yaw = math.radians(yaw_deg)
    ca, sa = math.cos(yaw), math.sin(yaw)
    for lx in (-0.62, 0.62):
        px, pz = wx + lx * ca, wz + lx * sa
        for lz in (-0.25, 0.25):
            add_obox_w(sc, px - lz * sa, y + 0.43, pz + lz * ca, 0.052, 0.052, 0.88, yaw, "GalvSteelDE", skip_bottom=True)
        add_obox_w(sc, px, y + 0.86, pz, 0.052, 0.55, 0.052, yaw, "GalvSteelDE", skip_bottom=True)


def _bollard_lean(sc, wx, wz):
    gy = float(FSB.hgt_at(wx, wz))
    add_cyl_w(sc, wx, wz, gy - 0.30, gy + 0.92, 0.055, "plinth_dark_de", segs=6, cap_top=True)
    add_cyl_w(sc, wx, wz, gy + 0.86, gy + 0.96, 0.068, "ReflectiveStripeDE" if False else "GalvSteelDE", segs=6, cap_top=True)


def _recycle_lean(sc, wx, wz, yaw):
    y = _base_y_for(sc, wx, wz, r=1.3)
    c, s_ = math.cos(yaw), math.sin(yaw)
    cols = ["RecycleWhiteDE", "RecycleGreenDE", "RecycleBrownDE"]
    for k, m in enumerate(cols):
        lx = (k - 1) * 1.02
        px = wx + lx * c
        pz = wz + lx * s_
        add_obox_w(sc, px, y + 0.72, pz, 0.94, 0.82, 1.36, yaw, m, skip_bottom=True)
        add_obox_w(sc, px, y + 1.44, pz, 0.98, 0.86, 0.10, yaw, "GalvSteelDE")
        # drop slot (dark)
        add_obox_w(sc, px, y + 1.05, pz + 0.0, 0.70, 0.80, 0.16, yaw, "plinth_dark_de")


def _nvv_pylon(sc, wx, wz, yaw_deg=0.0):
    by = _base_y_for(sc, wx, wz, r=0.35)
    try:
        furniture_de.add_nvv_stop_pylon(sc, (wx, wz), yaw=math.radians(yaw_deg), base_y=by, with_timetable=True, with_bin=True, add_collider=False)
        return True
    except Exception as exc:
        print("  [warn] nvv pylon:", exc, flush=True)
        return False


def _postbox(sc, wx, wz, yaw_deg=0.0):
    by = _base_y_for(sc, wx, wz, r=0.35)
    try:
        furniture_de.add_deutsche_post_box(sc, (wx, wz), yaw=math.radians(yaw_deg), base_y=by, add_collider=False)
        return True
    except Exception as exc:
        print("  [warn] postbox:", exc, flush=True)
        return False


def _planter(sc, wx, wz, seed=0):
    by = _base_y_for(sc, wx, wz, r=0.75)
    try:
        furniture_de.add_hex_concrete_planter(sc, (wx, wz), yaw=0.0, base_y=by, with_shrub=True, seed=seed, add_collider=False)
        return True
    except Exception as exc:
        print("  [warn] planter:", exc, flush=True)
        return False


STVO_UV = {
    "Z205": (0.00, 0.50, 0.25, 1.00), "Z215": (0.25, 0.50, 0.50, 1.00),
    "Z274-30": (0.50, 0.50, 0.75, 1.00), "Z283": (0.75, 0.50, 1.00, 1.00),
    "Z350": (0.00, 0.00, 0.25, 0.50), "H": (0.25, 0.00, 0.50, 0.50),
    "Z101": (0.50, 0.00, 0.75, 0.50), "Z286": (0.75, 0.00, 1.00, 0.50),
}


def _stvo(sc, wx, wz, yaw_deg, code="Z274-30"):
    """Grounded StVO sign (galvanized pole + double-sided atlas plate), fixed for high-altitude anchors."""
    try:
        gmin = float(FSB.hgt_at(wx, wz))
        gy = gmin - 0.02
        height = 2.15
        add_cyl_w(sc, wx, wz, gmin - 0.35, gmin + height + 0.05, 0.034, "GalvSteelDE", segs=6, cap_top=True)
        rad = math.radians(yaw_deg)
        fx, fz = math.cos(rad), -math.sin(rad)       # world facing normal
        rx, rz = -fz, fx                             # plate tangent
        pw, ph = (0.76, 0.68) if code in ("Z205", "Z101") else (0.62, 0.62) if code == "Z350" else (0.66, 0.66)
        hw, hh = pw * 0.5, ph * 0.5
        cy = gmin + height - 0.40
        # front face (atlas) slightly proud of pole, back face reversed
        pfl = [(wx + fx * 0.026 - rx * hw, cy - hh, wz + fz * 0.026 - rz * hw),
               (wx + fx * 0.026 + rx * hw, cy - hh, wz + fz * 0.026 + rz * hw),
               (wx + fx * 0.026 + rx * hw, cy + hh, wz + fz * 0.026 + rz * hw),
               (wx + fx * 0.026 - rx * hw, cy + hh, wz + fz * 0.026 - rz * hw)]
        _add_quad_w(sc, pfl[0], pfl[1], pfl[2], pfl[3], "StvoSignsAtlasDE", (fx, 0, fz),
                    uv_rect=STVO_UV.get(code, STVO_UV["Z274-30"]))
        pbl = [(p[0] - fx * 0.028, p[1], p[2] - fz * 0.028) for p in pfl]
        _add_quad_w(sc, pbl[3], pbl[2], pbl[1], pbl[0], "SignBackDE", (-fx, 0, -fz))
        return True
    except Exception as exc:
        print("  [warn] stvo:", exc, flush=True)
        return False


# Cycle 5: verified curbside parking bays (all sit on paved/verge FSB surface, clear of
# GM_ASPHALT, building collision boxes and block borders; checked with full pad + mirror extents).
CURBSIDE_BAYS = {
    "ks028_nw_weinberg": [(5104.7, -6447.0, 75.0), (5146.4, -6455.6, 75.0), (5327.9, -6448.6, 30.0)],
    "ks028_nw_weinberg_c": [(5311.6, -6391.5, 70.8), (5323.4, -6399.2, 74.3), (5223.9, -6413.2, 0.0), (5333.4, -6393.8, 0.0)],
    "ks028_nw_weinberg_ne": [(5218.5, -6329.7, -8.5), (5140.9, -6325.2, 80.5), (5325.4, -6324.1, -8.5), (5179.7, -6331.5, 78.5), (5303.4, -6328.9, 0.0), (5120.4, -6331.9, 0.0)],
    "ks028_nw_mitte_w": [(5281.0, -6185.8, -11.5), (5197.4, -6192.9, 0.0), (5211.9, -6206.9, 79.4), (5216.4, -6172.4, 77.8)],
    "ks028_nw_mitte_e": [(5343.1, -6310.6, -11.5), (5320.0, -6314.6, -8.5), (5393.2, -6299.2, -15.9), (5404.8, -6296.0, -15.9)],
    "ks028_sw_hecker_w": [(5222.9, -6090.4, -17.9), (5206.0, -6088.7, -17.9), (5182.8, -6051.6, 80.0), (5111.4, -6151.9, 0.0), (5175.9, -6105.4, 0.0)],
    "ks028_sw_hecker_e": [(5261.3, -6070.8, -17.9), (5256.1, -6079.7, -17.9)],
    "ks028_ne_schlangenweg_w": [(5435.4, -6286.7, -15.9), (5460.6, -6288.8, -22.2), (5543.6, -6475.4, -164.2)],
    "ks028_ne_schlangenweg_m": [(5564.0, -6288.6, 9.5), (5575.6, -6290.6, 9.5), (5599.5, -6289.4, 9.5), (5614.6, -6290.3, -0.5)],
    "ks028_ne_schlangenweg_e": [(5666.8, -6288.4, -20.1), (5664.9, -6415.8, -14.4)],
    "ks028_zentrum_west": [(5543.2, -6251.7, -25.5), (5564.2, -6241.6, -25.5)],
    "ks028_zentrum_ost": [(5595.7, -6215.9, -24.3), (5610.6, -6220.4, -24.3), (5638.6, -6196.6, -24.3), (5679.8, -6181.5, -16.9)],
    "ks028_se_w": [(5531.3, -6008.2, 74.3), (5526.7, -6017.4, 74.3), (5529.8, -6028.4, 74.3), (5539.5, -6037.5, 74.3), (5540.0, -6030.0, 40.0)],
    "ks028_se_e": [(5735.6, -6026.7, 84.6), (5738.6, -6050.4, 79.4), (5742.8, -6073.1, 79.4), (5640.4, -6033.0, 72.1), (5712.7, -6088.5, -7.6)],
}
# Exact convex hull of parked-car vertices per style (local lx forward, ly left) extracted from
# mapkit.props.add_parked_car with our lean 10-segment wheels; used to keep cars off GM_ASPHALT.
CAR_HULL = {
    'sedan': [(-2.22, -0.78), (-1.98, -0.86), (-1.559, -0.905), (0.61, -1.04), (0.75, -1.04), (1.619, -0.905), (2.22, -0.75), (2.22, 0.75), (1.619, 0.905), (0.75, 1.04), (0.61, 1.04), (-1.559, 0.905), (-1.98, 0.86), (-2.22, 0.78)],
    'wagon': [(-2.3, -0.8), (-2.08, -0.86), (-1.608, -0.915), (0.65, -1.05), (0.79, -1.05), (1.668, -0.915), (2.3, -0.76), (2.3, 0.76), (1.668, 0.915), (0.79, 1.05), (0.65, 1.05), (-1.608, 0.915), (-2.08, 0.86), (-2.3, 0.8)],
    'van': [(-2.46, -0.86), (-2.28, -0.93), (-1.826, -0.97), (1.01, -1.11), (1.15, -1.11), (1.826, -0.97), (2.42, -0.82), (2.43, -0.794), (2.435, -0.691), (2.435, 0.691), (2.43, 0.794), (2.42, 0.82), (1.826, 0.97), (1.15, 1.11), (1.01, 1.11), (-1.826, 0.97), (-2.28, 0.93), (-2.46, 0.86)],
}
CURBSIDE_CAR_COLORS = [
    (192, 195, 198), (34, 38, 44), (134, 36, 34), (36, 68, 122), (212, 208, 196),
    (64, 72, 84), (148, 142, 132), (28, 84, 62), (112, 44, 36), (86, 94, 104),
    (232, 234, 236), (18, 20, 24), (58, 74, 96), (96, 44, 84), (168, 120, 54),
    (44, 54, 48), (176, 186, 196), (120, 28, 32),
]


def add_curbside_bays(sc, blk, obbs, seed=0, placed_trees=None):
    """Stamp leveled concrete parking pads on verified paved roadside bays + park grounded cars.
    Each pad is a skirted 5.0 x 2.15 m slab whose top sits just above the local FSB paving
    surface (max_ground), so cars sit flush; pad bottom is buried ~0.45 m into terrain so pad
    and car components pass levitation; pads are OBB-registered so street runs/trees/lamps avoid them."""
    bid = blk["id"]
    spots = CURBSIDE_BAYS.get(bid) or []
    if not spots:
        return 0
    mr = blk["mrect"]
    placed = 0
    # Cycle 8: per-block/street car colour family (2/3 of cars drawn from a 4-colour cluster,
    # 1/3 from the wider palette) so parked rows read as a coherent neighbourhood palette
    cluster_base = (seed * 7 + len(bid) * 3 + int(round(spots[0][0] * 2.0 + spots[0][1] * 3.0))) % len(CURBSIDE_CAR_COLORS)
    for k, (cx, cz, yaw) in enumerate(spots):
        rad = math.radians(yaw)
        c, sn = math.cos(rad), math.sin(rad)

        def W(lx, ly):
            return (cx + lx * c - ly * sn, cz - (lx * sn + ly * c))

        # pad half extents (2.32 x 0.98); dense boundary + interior grid checked against
        # GM_ASPHALT, building OBBs, placed trees and lamps
        corners = [W(-2.32, -0.98), W(2.32, -0.98), W(2.32, 0.98), W(-2.32, 0.98)]
        pad_grid = []
        for i in range(17):
            lx_ = -2.32 + 4.64 * i / 16.0
            pad_grid.append((lx_, -0.98))
            pad_grid.append((lx_, 0.98))
        for j in range(1, 8):
            ly_ = -0.98 + 1.96 * j / 8.0
            pad_grid.append((-2.32, ly_))
            pad_grid.append((2.32, ly_))
        for lx_ in (-1.16, 0.0, 1.16):
            for ly_ in (-0.49, 0.0, 0.49):
                pad_grid.append((lx_, ly_))
        grid = [W(lx_, ly_) for lx_, ly_ in pad_grid]
        ok = True
        for px, pz in grid:
            if not (mr[0] + 0.15 <= px <= mr[1] - 0.15 and mr[2] + 0.15 <= pz <= mr[3] - 0.15):
                ok = False
                break
            if FSB.has_asphalt(px, pz):
                ok = False
                break
            if obb_blocked(obbs, px, pz, margin=0.12):
                ok = False
                break
            if placed_trees:
                for (tx_, tz_) in placed_trees:
                    if math.hypot(px - tx_, pz - tz_) < 2.4:
                        ok = False
                        break
                if not ok:
                    break
            for (lx_, lz_) in getattr(sc, "lamp_positions", []) or []:
                if math.hypot(px - lx_, pz - lz_) < 2.2:
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        # Choose a car style whose exact vertex hull stays completely clear of GM_ASPHALT
        pref = [
            ("sedan", "wagon", "van"), ("wagon", "sedan", "van"), ("van", "wagon", "sedan"),
            ("wagon", "van", "sedan"), ("sedan", "van", "wagon"), ("van", "sedan", "wagon"),
        ][(seed * 3 + k + len(bid)) % 6]
        style = None
        for st_ in pref:
            hull = CAR_HULL.get(st_) or []
            hit_a = False
            for lx_, ly_ in hull:
                qx_, qz_ = W(lx_, ly_)
                if FSB.has_asphalt(qx_, qz_):
                    hit_a = True
                    break
            if not hit_a:
                style = st_
                break
        if style is None:
            continue
        ys = [float(FSB.surface_y(px, pz, mode="max_ground")) for px, pz in grid]
        ys_h = [float(FSB.hgt_at(px, pz)) for px, pz in grid]
        pad_top = max(ys) + 0.016
        pad_bot = min(min(ys_h), min(ys)) - 0.45
        # slab top
        _add_quad_w(sc, (corners[0][0], pad_top, corners[0][1]), (corners[1][0], pad_top, corners[1][1]),
                    (corners[2][0], pad_top, corners[2][1]), (corners[3][0], pad_top, corners[3][1]),
                    "concrete_block_de", (0, 1, 0), uv_scale=0.5)
        # skirted sides with dark granite kerb edge (buried below all local ground)
        for ki in range(4):
            a = corners[ki]
            b = corners[(ki + 1) % 4]
            mx, mz = 0.5 * (a[0] + b[0]) - cx, 0.5 * (a[1] + b[1]) - cz
            _add_quad_w(sc, (a[0], pad_bot, a[1]), (b[0], pad_bot, b[1]),
                        (b[0], pad_top, b[1]), (a[0], pad_top, a[1]),
                        "granite_de", (mx, 0.0, mz))
        # register OBB so later street runs / trees / lamps / hedges avoid the bay
        ob = rect_obb(corners)
        ob["hL"] += 0.10
        ob["hW"] += 0.10
        obbs.append(ob)
        # parked car flush on the leveled pad
        base_y = pad_top + 0.001
        if (k + seed) % 3 != 2:
            col_idx = (cluster_base + (k % 4)) % len(CURBSIDE_CAR_COLORS)
        else:
            col_idx = (cluster_base + 7 + k * 3) % len(CURBSIDE_CAR_COLORS)
        col = CURBSIDE_CAR_COLORS[col_idx]
        yaw_car = yaw
        try:
            sc.add_parked_car((cx, cz), yaw_car, style=style, color=col, base_y_override=base_y)
            if sc.collision_boxes:
                cb = sc.collision_boxes[-1]
                if cb.get("kind") == "vehicle":
                    cb["yawDeg"] = round(-yaw_car, 2)
                    hl, hw_ = 2.35, 1.05
                    rx_ = hl * abs(c) + hw_ * abs(sn)
                    rz_ = hl * abs(sn) + hw_ * abs(c)
                    cb["aabb"] = [round(cx - rx_, 2), round(cx + rx_, 2), round(cz - rz_, 2), round(cz + rz_, 2)]
            placed += 1
        except Exception as exc:
            print(f"  [warn] curbside car {bid} #{k}: {exc}", flush=True)
    return placed


# ==============================================================================
# Block configuration (7 strictly disjoint sub-block GLBs, <= 2.20 MiB each)
# ==============================================================================
BLOCKS = [
    {
        "id": "ks028_nw_weinberg",
        "name": "KS-028 NW Weinberg South & Sophienstrasse 1",
        "anchor": (5265.0, -6450.5),
        "srect": (5100.60, 5429.70, -6479.40, -6421.70),
        "mrect": (5100.45, 5429.85, -6479.55, -6421.55),
        "streets": ["Emilienstraße", "Adolfstraße", "Pfannkuchstraße", "Tischbeinstraße"],
        "cap": 40, "max_runs": 6, "max_slope": 0.135, "max_hedges": 3, "lamp_sp": 32.0, "zebra_max": 2,
        "split_excess_min": 1.20, "split_area_rule": False,
        "recessed_all": True,
        "use_heroes": ["sophie1"],
    },
    {
        "id": "ks028_nw_weinberg_c",
        "name": "KS-028 NW Weinberg Central (Emilienstr / Wichernweg)",
        "anchor": (5265.0, -6403.4),
        "srect": (5100.60, 5429.70, -6421.10, -6385.60),
        "mrect": (5100.45, 5429.85, -6421.25, -6385.45),
        "streets": ["Emilienstraße", "Pfannkuchstraße", "Wichernweg", "Adolfstraße", "Tischbeinstraße"],
        "cap": 44, "max_runs": 6, "max_hedges": 3, "lamp_sp": 32.0, "zebra_max": 2,
        "split_excess_min": 1.20, "split_area_rule": False,
        "max_slope": 0.135,
        "recessed_all": True,
        "use_heroes": [],
    },
    {
        "id": "ks028_nw_weinberg_ne",
        "name": "KS-028 NW Weinberg North & VCP Bundeszentrale",
        "anchor": (5265.0, -6352.5),
        "srect": (5100.60, 5429.70, -6385.00, -6320.30),
        "mrect": (5100.45, 5429.85, -6384.85, -6320.15),
        "streets": ["Pfannkuchstraße", "Schlangenweg", "Tischbeinstraße", "Adolfstraße", "Wichernweg"],
        "cap": 44, "max_runs": 6, "max_hedges": 3, "lamp_sp": 32.0, "zebra_max": 2,
        "split_excess_min": 1.20, "split_area_rule": False,
        "recessed_all": True,
        "use_heroes": ["vcp"],
    },
    {
        "id": "ks028_nw_mitte_w",
        "name": "KS-028 NW Mitte West (Behringstr / Esmarchstr)",
        "anchor": (5197.6, -6240.0),
        "srect": (5100.60, 5294.70, -6319.70, -6160.30),
        "mrect": (5100.45, 5294.85, -6319.85, -6160.15),
        "streets": ["Behringstraße", "Heckerstraße", "Esmarchstraße", "Adolfstraße", "Langenbeckstraße"],
        "cap": 54, "max_runs": 5, "max_hedges": 3, "lamp_sp": 32.0, "zebra_max": 2,
        "recessed_all": True,
        "use_heroes": [],
    },
    {
        "id": "ks028_nw_mitte_e",
        "name": "KS-028 NW Mitte East (Langenbeckstr / Tischbein)",
        "anchor": (5362.5, -6240.0),
        "srect": (5295.30, 5429.70, -6319.70, -6160.30),
        "mrect": (5295.15, 5429.85, -6319.85, -6160.15),
        "streets": ["Behringstraße", "Heckerstraße", "Langenbeckstraße", "Tischbeinstraße", "Esmarchstraße"],
        "cap": 42, "max_runs": 6, "max_hedges": 3, "lamp_sp": 32.0, "zebra_max": 2,
        "recessed_all": True,
        "use_heroes": [],
    },
    {
        "id": "ks028_sw_hecker_w",
        "name": "KS-028 SW Heckerstrasse West / Esmarchstrasse",
        "anchor": (5175.1, -6080.1),
        "srect": (5100.60, 5249.70, -6159.70, -6000.60),
        "mrect": (5100.45, 5249.85, -6159.85, -6000.45),
        "streets": ["Heinrich-Heine-Straße", "Esmarchstraße", "Hellmut-von-Gerlach-Straße", "Heckerstraße"],
        "cap": 46, "max_runs": 6, "max_hedges": 3, "lamp_sp": 32.0, "zebra_max": 2,
        "recessed_all": True,
        "use_heroes": [],
    },
    {
        "id": "ks028_sw_hecker_e",
        "name": "KS-028 SW Heckerstrasse East / Heinrich-Heine",
        "anchor": (5340.0, -6080.1),
        "srect": (5250.30, 5429.70, -6159.70, -6000.60),
        "mrect": (5250.15, 5429.85, -6159.85, -6000.45),
        "streets": ["Heinrich-Heine-Straße", "Hellmut-von-Gerlach-Straße", "Langenbeckstraße", "Heckerstraße", "Esmarchstraße"],
        "cap": 50, "max_runs": 5, "max_hedges": 3, "lamp_sp": 32.0, "zebra_max": 2,
        "recessed_all": True,
        "use_heroes": [],
    },
    {
        "id": "ks028_ne_schlangenweg_w",
        "name": "KS-028 NE Schlangenweg West & Galerie Melchior",
        "anchor": (5490.0, -6382.0),
        "srect": (5430.30, 5549.70, -6479.40, -6284.70),
        "mrect": (5430.15, 5549.85, -6479.55, -6284.55),
        "streets": ["Schlangenweg", "Terrasse", "Sophienstraße", "Humboldtstraße", "Amalienstraße", "Philosophenweg"],
        "cap": 36, "max_runs": 6, "max_hedges": 2, "lamp_sp": 32.0, "zebra_max": 2,
        "split_excess_min": 1.30, "split_area_rule": False,
        "recessed_all": True,
        "use_heroes": ["galerie"],
    },
    {
        "id": "ks028_ne_schlangenweg_m",
        "name": "KS-028 NE Schlangenweg Central (Terrasse / Sophienstr)",
        "anchor": (5605.0, -6382.0),
        "srect": (5550.30, 5659.70, -6479.40, -6284.70),
        "mrect": (5550.15, 5659.85, -6479.55, -6284.55),
        "streets": ["Schlangenweg", "Terrasse", "Sophienstraße", "Humboldtstraße", "Amalienstraße", "Philosophenweg"],
        "cap": 36, "max_runs": 6, "max_hedges": 2, "lamp_sp": 32.0, "zebra_max": 2,
        "split_excess_min": 1.30, "split_area_rule": False,
        "recessed_all": True,
        "use_heroes": [],
    },
    {
        "id": "ks028_ne_schlangenweg_e",
        "name": "KS-028 NE Schlangenweg East, Block 182 & Parkhaus 191",
        "anchor": (5709.8, -6382.0),
        "srect": (5660.30, 5759.40, -6479.40, -6284.70),
        "mrect": (5660.15, 5759.55, -6479.55, -6284.55),
        "streets": ["Schlangenweg", "Terrasse", "Sophienstraße", "Humboldtstraße", "Amalienstraße", "Philosophenweg"],
        "cap": 34, "max_runs": 6, "max_hedges": 2, "lamp_sp": 32.0, "zebra_max": 2,
        "split_excess_min": 1.30, "split_area_rule": False,
        "recessed_all": True,
        "use_heroes": ["block182", "parkhaus191"],
    },
    {
        "id": "ks028_zentrum_west",
        "name": "KS-028 Zentrum West, St. Michaelis & LDS Kirche",
        "anchor": (5510.0, -6222.0),
        "srect": (5430.30, 5589.70, -6284.70, -6160.30),
        "mrect": (5430.15, 5589.85, -6284.85, -6160.15),
        "streets": ["Tischbeinstraße", "Philosophenweg", "Stillingstraße", "Pfannkuchstraße", "Heckerstraße"],
        "cap": 30, "max_runs": 6, "max_hedges": 3, "lamp_sp": 34.0, "zebra_max": 3,
        "max_slope": 0.125,
        "center": True,
        "use_heroes": ["st_michaelis", "lds", "netto"],
    },
    {
        "id": "ks028_zentrum_ost",
        "name": "KS-028 Zentrum Ost, Pruefungsamt & Dialog-Institut",
        "anchor": (5675.0, -6222.0),
        "srect": (5590.30, 5759.40, -6284.70, -6160.30),
        "mrect": (5590.15, 5759.55, -6284.85, -6160.15),
        "streets": ["Tischbeinstraße", "Philosophenweg", "Stillingstraße", "Heckerstraße"],
        "cap": 30, "max_runs": 7, "max_hedges": 3, "lamp_sp": 34.0, "zebra_max": 2,
        "max_slope": 0.125,
        "center": True,
        "use_heroes": ["pruefungsamt", "dialog", "ruemenapp", "east856", "kiosk"],
    },
    {
        "id": "ks028_se_w",
        "name": "KS-028 SE West Heckerstr / Stillingstr / Carport",
        "anchor": (5512.5, -6080.1),
        "srect": (5430.30, 5594.70, -6159.70, -6000.60),
        "mrect": (5430.15, 5594.85, -6159.85, -6000.45),
        "streets": ["Heckerstraße", "Stillingstraße", "Rubensstraße", "Rembrandtstraße", "Frans-Hals-Straße", "Heinrich-Heine-Straße"],
        "cap": 48, "max_runs": 6, "max_hedges": 3, "lamp_sp": 32.0, "zebra_max": 2,
        "split_excess_min": 1.17, "split_area_rule": False,
        "recessed_all": True,
        "use_heroes": ["carport"],
    },
    {
        "id": "ks028_se_e",
        "name": "KS-028 SE East Heckerstr / Rubensstr",
        "anchor": (5677.3, -6080.1),
        "srect": (5595.30, 5759.40, -6159.70, -6000.60),
        "mrect": (5595.15, 5759.55, -6159.85, -6000.45),
        "streets": ["Heckerstraße", "Stillingstraße", "Rubensstraße", "Rembrandtstraße", "Frans-Hals-Straße", "Heinrich-Heine-Straße"],
        "cap": 48, "max_runs": 6, "max_hedges": 3, "lamp_sp": 32.0, "zebra_max": 2,
        "split_excess_min": 1.17, "split_area_rule": False,
        "recessed_all": True,
        "use_heroes": [],
    },
]


def _streets_near_ids(gt, srect, street_names, max_dist=24.0):
    """Generic building IDs whose centroid lies within max_dist of a named street."""
    lines = []
    for st in gt["osm"].get("streets") or []:
        if (st.get("name") or "") not in street_names:
            continue
        geom = st.get("geometry_world") or []
        for i in range(len(geom) - 1):
            lines.append((geom[i], geom[i + 1]))
    out = []
    for b in gt["buildings"]:
        cx, cz = float(b["cx"]), float(b["cz"])
        if not (srect[0] <= cx <= srect[1] and srect[2] <= cz <= srect[3]):
            continue
        ar = float(b.get("area_m2") or 0)
        h = float(b.get("height_m") or 0)
        t = str(b.get("building_type") or "").lower()
        if ar < 110 or h < 7.5 or t in ("garage", "garages", "carport", "shed", "church"):
            continue
        dmin = 1e9
        for a, c in lines:
            dx, dz = c[0] - a[0], c[1] - a[1]
            L2 = dx * dx + dz * dz
            if L2 < 1e-6:
                continue
            tt = max(0.0, min(1.0, ((cx - a[0]) * dx + (cz - a[1]) * dz) / L2))
            px, pz = a[0] + dx * tt, a[1] + dz * tt
            d = math.hypot(cx - px, cz - pz)
            if d < dmin:
                dmin = d
        if dmin <= max_dist:
            out.append((dmin, b["id"]))
    out.sort()
    return [bid for _, bid in out]


def build_block(sc, blk, gt, blds, roads_json, seed):
    srect = blk["srect"]
    mrect = blk["mrect"]
    brect = (5100.60, 5759.40, -6479.40, -6000.60)  # full-sector rect for building footprint clipping
    obbs = []
    placed_trees = []
    info = {"id": blk["id"], "built": 0, "heroes": []}

    # ---- Heroes first ----
    def add_hero(label, fn, *args):
        try:
            r = fn(sc, brect, obbs, *args)
            info["heroes"].append(label)
            return r
        except Exception as exc:
            import traceback
            print(f"  [warn] hero {label} failed: {exc}", flush=True)
            traceback.print_exc()
            return None

    for hlabel in blk.get("use_heroes") or []:
        if hlabel == "vcp":
            add_hero("vcp", build_vcp)
        elif hlabel == "sophie1":
            add_hero("sophie1", build_sophie1)
        elif hlabel == "galerie":
            add_hero("galerie", build_galerie)
        elif hlabel == "block182":
            add_hero("block182", build_block182)
        elif hlabel == "parkhaus191":
            add_hero("parkhaus191", build_parkhaus191)
        elif hlabel == "st_michaelis":
            add_hero("st_michaelis", build_st_michaelis)
        elif hlabel == "lds":
            add_hero("lds", build_lds)
        elif hlabel == "netto":
            add_hero("netto", build_netto)
        elif hlabel == "pruefungsamt":
            add_hero("pruefungsamt", build_office_hero, "ks028_pruefungsamt_rechnungshof",
                     [(5712.4, -6213.0), (5696.1, -6217.6), (5702.2, -6239.8), (5718.6, -6235.2)],
                     5, 3.65, "plaster_cream_de", "concrete_conc", "PRUEFUNGSAMT", (26, 32, 44), (26, 32, 44), True, 200.0)
        elif hlabel == "dialog":
            add_hero("dialog", build_office_hero, "ks028_dialog_institut",
                     [(5710.1, -6202.9), (5705.5, -6187.4), (5659.0, -6201.0), (5663.6, -6216.6)],
                     3, 3.15, "ConcreteLightDE", "concrete_conc", "DIALOG-INSTITUT", (22, 44, 74), (22, 44, 74), True, 400.0)
        elif hlabel == "ruemenapp":
            add_hero("ruemenapp", build_office_hero, "ks028_ruemenapp_tischbein55",
                     [(5589.0, -6199.0), (5593.9, -6208.9), (5611.7, -6200.3), (5606.9, -6190.3)],
                     3, 3.10, "plaster_warm_de", "concrete_conc", "RUEMENAPP", (26, 56, 96), (26, 56, 96), False, 110.0)
        elif hlabel == "east856":
            # L-shaped east office block (way/186496856) -> two true wings
            add_hero("east856", build_office_hero, "ks028_tischbein_office_east_a",
                     [(5725.4, -6183.3), (5728.7, -6196.5), (5758.0, -6189.1), (5754.6, -6175.9)],
                     3, 3.85, "plaster_grey_de", "roof_metal_de", None, (38, 44, 52), None, True, 350.0)
            add_hero("east856_b", build_office_hero, "ks028_tischbein_office_east_b",
                     [(5728.7, -6196.5), (5733.3, -6214.7), (5746.0, -6211.5), (5741.4, -6193.3)],
                     3, 3.55, "plaster_grey_de", "roof_metal_de", None, (38, 44, 52), None, True, 180.0)
        elif hlabel == "kiosk":
            add_hero("kiosk", build_kiosk_kw)
        elif hlabel == "carport":
            try:
                build_carport_sw(sc, brect, obbs)
                info["heroes"].append("carport")
            except Exception as exc:
                print("  [warn] carport:", exc, flush=True)

    # ---- Buildings ----
    shop_ids_all = _streets_near_ids(gt, srect, set(blk["streets"]), max_dist=26.0)
    shop_ids = set(shop_ids_all[:10])
    cands = []
    for b in blds:
        if b["id"] in SKIP_GENERIC:
            continue
        cands.append(b)

    def score(b):
        pri = 0 if b["id"] in PRIORITY_IDS else 1
        nm = 0 if b.get("name") else 1
        return (pri, nm, -(float(b.get("height_m") or 0.0) * math.sqrt(max(1.0, float(b.get("area_m2") or 0.0)))))
    cands.sort(key=score)
    built = 0
    skipped = 0
    for i, b in enumerate(cands):
        try:
            bh = build_generic(sc, b, i, srect, obbs, shop_ids, seed_block=seed,
                               split_excess_min=blk.get("split_excess_min", 1.16),
                               split_area_rule=blk.get("split_area_rule", True),
                               center=bool(blk.get("center", False)),
                               recessed_all=bool(blk.get("recessed_all", False)))
        except Exception as exc:
            print(f"  [warn] generic {b['id']} failed: {exc}", flush=True)
            bh = None
        if bh is not None:
            built += 1
        else:
            skipped += 1
    info["built"] = built
    info["skipped"] = skipped

    # ---- Cycle 5: curbside parking bays + grounded parked cars (verified clear pads) ----
    # placed after buildings & before street runs so runs/hedges/lamps/fences/trees all avoid them
    try:
        cb_n = add_curbside_bays(sc, blk, obbs, seed=seed, placed_trees=placed_trees)
    except Exception as exc:
        import traceback
        print("  [warn] curbside bays:", exc, flush=True)
        traceback.print_exc()
        cb_n = 0
    info["curbside_cars"] = cb_n

    # ---- Street runs (curbs + sidewalks), OBB-aware AFTER buildings ----
    runs = add_street_runs(sc, mrect, gt["osm"].get("streets") or [], blk["streets"],
                           max_runs=blk.get("max_runs", 6), max_len=175.0, obbs=obbs,
                           max_slope=blk.get("max_slope", 0.105))
    info["runs"] = [(r["name"], round(r["len"], 1)) for r in runs]
    info["run_len"] = round(sum(r["len"] for r in runs), 1)

    # ---- Philosophenweg bus shelters (verified clear poses; Cycle 3 restored) ----
    shelters_placed = []
    if blk["id"] == "ks028_zentrum_west":
        for (sx_, sz_, syaw_) in ((5536.31, -6243.89, 154.5), (5481.04, -6282.16, -22.2)):
            if add_shelter_exact(sc, sx_, sz_, syaw_, obbs, mrect) is not None:
                rad_ = math.radians(syaw_)
                fa_, sa_ = math.cos(rad_), math.sin(rad_)
                corners_ = []
                for lx_, ly_ in ((-2.95, -1.45), (2.95, -1.45), (2.95, 1.25), (-2.95, 1.25)):
                    corners_.append((sx_ + lx_ * fa_ - ly_ * sa_, sz_ - (lx_ * sa_ + ly_ * fa_)))
                ob_ = rect_obb(corners_)
                ob_["hL"] += 0.35
                ob_["hW"] += 0.35
                obbs.append(ob_)
                shelters_placed.append((sx_, sz_, syaw_))
    info["shelters"] = len(shelters_placed)

    # ---- Zebra crossings aligned to real OSM crossing coords ----
    try:
        nz = add_zebras_osm(sc, mrect, gt["osm"].get("crossings") or [], roads_json,
                            max_cw=blk.get("zebra_max", 2))
        if nz == 0:
            nz = add_zebras_auto(sc, mrect, roads_json, max_cw=1, seed=seed)
    except Exception as exc:
        print("  [warn] zebra:", exc, flush=True)
        nz = 0
    info["zebras"] = nz
    info["stop_lines"] = 0

    # ---- Additional junction zebras + stop lines (sw_hecker, zentrum_ost, se_nord) ----
    extra_zebra_sites = {
        "ks028_sw_hecker_w": [(5194.1, -6096.1), (5245.9, -6079.4)],
        "ks028_sw_hecker_e": [(5245.9, -6079.4)],
        "ks028_zentrum_ost": [(5733.6, -6260.1), (5709.8, -6178.5)],
        "ks028_se_w": [(5478.7, -6144.5), (5556.2, -6129.1), (5649.8, -6051.0)],
        "ks028_se_e": [(5659.6, -6111.8), (5694.9, -6106.1), (5750.8, -6097.1)],
    }
    if blk["id"] in extra_zebra_sites:
        try:
            nx, ns_ = add_extra_zebras(sc, mrect, extra_zebra_sites[blk["id"]], roads_json, obbs=obbs)
            info["zebras"] += nx
            info["stop_lines"] += ns_
        except Exception as exc:
            print("  [warn] extra zebra:", exc, flush=True)

    # ---- Hedges along runs ----
    try:
        info["hedges"] = add_hedges_from_runs(sc, runs, obbs, mrect, max_hedges=blk.get("max_hedges", 3))
    except Exception as exc:
        print("  [warn] hedge:", exc, flush=True)
        info["hedges"] = 0
    explicit_hedges = {
        "ks028_zentrum_ost": [
            [(5594.0, -6232.0), (5594.0, -6230.55), (5594.0, -6229.45), (5594.0, -6228.0)],
            [(5592.0, -6216.0), (5593.45, -6216.0), (5594.55, -6216.0), (5596.0, -6216.0)],
        ],
        "ks028_zentrum_west": [
            [(5520.0, -6246.0), (5524.5, -6244.2), (5529.0, -6242.4), (5533.5, -6240.6)],
        ],
        "ks028_nw_weinberg": [
            [(5112.0, -6456.0), (5116.0, -6458.0), (5120.0, -6460.0), (5124.0, -6462.0)],
            [(5228.0, -6468.5), (5232.0, -6468.0), (5236.0, -6467.5), (5240.0, -6467.0)],
        ],
        "ks028_nw_weinberg_c": [
            [(5316.1, -6404.7), (5314.5, -6404.9), (5312.9, -6405.1), (5311.3, -6405.3)],
            [(5237.6, -6411.3), (5236.0, -6411.4), (5234.4, -6411.5), (5232.8, -6411.6)],
            [(5261.6, -6410.3), (5260.0, -6410.4), (5258.4, -6410.6), (5256.8, -6410.7)],
        ],
        "ks028_ne_schlangenweg_m": [
            [(5578.8, -6351.5), (5584.0, -6351.6), (5589.2, -6351.7), (5594.4, -6351.7)],
            [(5627.2, -6402.5), (5632.0, -6403.5), (5636.8, -6404.5), (5641.5, -6405.5)],
        ],
        "ks028_se_w": [
            [(5469.6, -6142.4), (5467.0, -6134.2), (5464.4, -6126.0), (5461.9, -6117.8)],
        ],
        "ks028_se_e": [
            [(5600.0, -6038.0), (5604.0, -6039.5), (5608.0, -6041.0), (5612.0, -6042.5)],
        ],
    }
    for k_h, hpoly in enumerate(explicit_hedges.get(blk["id"], [])):
        okh = True
        for ii in range(len(hpoly) - 1):
            ax, az = hpoly[ii]
            bx, bz = hpoly[ii + 1]
            Lh = math.hypot(bx - ax, bz - az)
            nh = max(1, int(math.ceil(Lh / 0.8)))
            for q in range(nh + 1):
                t = q / nh
                hx = ax + (bx - ax) * t
                hz = az + (bz - az) * t
                if not (mrect[0] + 2.0 <= hx <= mrect[1] - 2.0 and mrect[2] + 2.0 <= hz <= mrect[3] - 2.0):
                    okh = False
                    break
                if not _fast_clear(hx, hz, 1) or FSB.has_asphalt_pad(hx, hz, pad=0.42) or obb_blocked(obbs, hx, hz, margin=0.85):
                    okh = False
                    break
            if not okh:
                break
        if okh:
            _add_hedge_lean(sc, hpoly, height=1.05, width=0.78, seed=211 + k_h)
            info["hedges"] = info.get("hedges", 0) + 1

    # ---- Lamps ----
    try:
        info["lamps"] = add_lamps_from_runs(sc, runs, mrect, obbs, spacing=blk.get("lamp_sp", 32.0))
    except Exception as exc:
        print("  [warn] lamps:", exc, flush=True)
        info["lamps"] = 0
    # ---- Extra lamps at verified clear spots in zentrum_west / zentrum_ost ----
    extra_lamp_spots = []
    if blk["id"] == "ks028_zentrum_west":
        extra_lamp_spots = [
            (5482.0, -6198.0), (5546.0, -6214.0), (5452.0, -6240.0), (5512.0, -6276.0),
            (5480.0, -6264.0), (5574.0, -6234.0), (5500.0, -6190.0), (5470.0, -6220.0),
        ]
    elif blk["id"] == "ks028_zentrum_ost":
        extra_lamp_spots = [
            (5608.0, -6204.0), (5664.0, -6184.0), (5734.0, -6206.0),
            (5616.0, -6268.0), (5678.0, -6246.0), (5630.0, -6258.0),
        ]
    elif blk["id"] == "ks028_nw_weinberg":
        extra_lamp_spots = [
            (5140.0, -6435.0), (5330.0, -6465.0), (5330.0, -6455.0),
            (5340.0, -6445.0), (5200.0, -6427.0), (5290.0, -6426.0),
        ]
    elif blk["id"] == "ks028_nw_weinberg_c":
        extra_lamp_spots = [
            (5305.2, -6409.1), (5256.9, -6412.3), (5238.9, -6413.6),
            (5177.5, -6419.1), (5330.5, -6406.7), (5160.0, -6419.0),
        ]
    elif blk["id"] in ("ks028_se_w", "ks028_se_e"):
        extra_lamp_spots = ([(5480.0, -6130.0), (5512.0, -6040.0)] if blk["id"] == "ks028_se_w"
                            else [(5660.0, -6040.0), (5710.0, -6110.0)])
    if extra_lamp_spots:
        spots2 = []
        for (wx_, wz_) in extra_lamp_spots:
            yaw_r_ = 0.0
            rt_ = _road_tangent_at(roads_json, wx_, wz_, max_dist=22.0)
            if rt_ is not None:
                _, tux_, tuz_, _ = rt_
                px_, pz_ = -tuz_, tux_
                c1 = (wx_ + px_ * 2.5, wz_ + pz_ * 2.5)
                c2 = (wx_ - px_ * 2.5, wz_ - pz_ * 2.5)
                if FSB.has_asphalt(*c1) and not FSB.has_asphalt(*c2):
                    yaw_r_ = math.atan2(pz_, px_)
                elif FSB.has_asphalt(*c2) and not FSB.has_asphalt(*c1):
                    yaw_r_ = math.atan2(-pz_, -px_)
                elif rt_[0] < 3.0:
                    yaw_r_ = math.atan2(pz_, px_)
            spots2.append((wx_, wz_, yaw_r_))

        def _lamp_avoid(x, z):
            if blk["id"] == "ks028_zentrum_west":
                dx_, dz_ = x - 5558.1, z + 6167.4
                t_ = dx_ * 0.36373 - dz_ * 0.93150
                d_ = dx_ * 0.93150 + dz_ * 0.36373
                if -1.0 <= t_ <= 57.0 and -1.0 <= d_ <= 17.0:
                    return True
                for (sx_, sz_, _) in shelters_placed:
                    if math.hypot(x - sx_, z - sz_) < 4.6:
                        return True
            return False
        try:
            info["lamps"] += add_lamps_extra(sc, spots2, mrect, obbs, avoid_fn=_lamp_avoid)
        except Exception as exc:
            print("  [warn] extra lamps:", exc, flush=True)

    # ---- Cycle 4: heritage wrought-iron courtyard fences along Philosophenweg / Heinrich-Heine ----
    fence_count = 0
    fence_len = 0.0
    if blk["id"] in ("ks028_ne_schlangenweg_w", "ks028_ne_schlangenweg_m", "ks028_ne_schlangenweg_e",
                     "ks028_sw_hecker_w", "ks028_sw_hecker_e",
                     "ks028_zentrum_west", "ks028_zentrum_ost", "ks028_nw_weinberg", "ks028_nw_weinberg_c",
                     "ks028_nw_weinberg_ne", "ks028_nw_mitte_w", "ks028_nw_mitte_e",
                     "ks028_se_w", "ks028_se_e"):
        fence_max = 2 if blk["id"] not in ("ks028_nw_weinberg", "ks028_se_e") else 2
        if blk["id"] == "ks028_se_e":
            fence_streets = ("Heinrich-Heine-Straße", "Heckerstraße", "Rembrandtstraße")
        elif blk["id"] in ("ks028_nw_weinberg", "ks028_nw_weinberg_ne", "ks028_nw_mitte_w", "ks028_nw_mitte_e"):
            fence_streets = ("Tischbeinstraße", "Schlangenweg", "Pfannkuchstraße", "Emilienstraße", "Adolfstraße", "Heckerstraße")
        elif blk["id"].startswith(("ks028_zentrum", "ks028_nw_weinberg_c", "ks028_ne_schlangenweg_m", "ks028_se")):
            fence_streets = ("Philosophenweg", "Heinrich-Heine-Straße", "Tischbeinstraße",
                             "Stillingstraße", "Schlangenweg", "Emilienstraße")
        else:
            fence_streets = ("Philosophenweg", "Heinrich-Heine-Straße")
        for st in sorted((gt["osm"].get("streets") or []),
                         key=lambda s_: fence_streets.index(s_.get("name") or "")
                         if (s_.get("name") or "") in fence_streets else 99):
            nm_st = st.get("name") or ""
            if nm_st not in fence_streets:
                continue
            geom = st.get("geometry_world") or []
            for a_, b_ in zip(geom[:-1], geom[1:]):
                Lg = math.hypot(b_[0] - a_[0], b_[1] - a_[1])
                if Lg < 9.0:
                    continue
                ux_g, uz_g = (b_[0] - a_[0]) / Lg, (b_[1] - a_[1]) / Lg
                for side_g in (1, -1):
                    nx_g, nz_g = -uz_g * side_g, ux_g * side_g
                    run_pts = []
                    runs_f = []
                    for off_g in (8.2, 7.2, 6.4, 5.6):
                        nseg = max(2, int(round(Lg / 1.5)))
                        run_pts = []
                        runs_f = []
                        for k in range(nseg + 1):
                            t_ = k / nseg
                            x_ = a_[0] + (b_[0] - a_[0]) * t_ + nx_g * off_g
                            z_ = a_[1] + (b_[1] - a_[1]) * t_ + nz_g * off_g
                            okp = (mrect[0] + 1.5 <= x_ <= mrect[1] - 1.5 and mrect[2] + 1.5 <= z_ <= mrect[3] - 1.5)
                            if okp:
                                okp = (not FSB.has_asphalt_pad(x_, z_, pad=0.40) and not obb_blocked(obbs, x_, z_, margin=0.45)
                                       and _fast_clear(x_, z_, 1))
                                for (tx_, tz_) in placed_trees:
                                    if math.hypot(x_ - tx_, z_ - tz_) < 0.95:
                                        okp = False
                                        break
                            if okp:
                                run_pts.append((x_, z_))
                            else:
                                if len(run_pts) >= 8:
                                    runs_f.append(run_pts)
                                run_pts = []
                        if len(run_pts) >= 8:
                            runs_f.append(run_pts)
                        if runs_f:
                            break
                    for rf in runs_f:
                        if fence_count >= fence_max:
                            break
                        fl = sum(math.hypot(rf[i + 1][0] - rf[i][0], rf[i + 1][1] - rf[i][1]) for i in range(len(rf) - 1))
                        if fl < 11.0 or fence_count >= fence_max:
                            continue
                        # Downsample to 2.4 m posts, conforming to terrain
                        m_pts = [rf[0]]
                        for p_ in rf[1:]:
                            if math.hypot(p_[0] - m_pts[-1][0], p_[1] - m_pts[-1][1]) >= 2.9:
                                m_pts.append(p_)
                        if math.hypot(rf[-1][0] - m_pts[-1][0], rf[-1][1] - m_pts[-1][1]) > 0.6:
                            m_pts.append(rf[-1])
                        if len(m_pts) < 4:
                            continue
                        iron = "plinth_dark_de"

                        def _pier_ex(px_, pz_, y0_):
                            # 4 side quads + cap (5 quads = 20 verts) in world axis-aligned small square
                            hw_ = 0.17
                            c_ = [(px_ - hw_, pz_ - hw_), (px_ + hw_, pz_ - hw_),
                                  (px_ + hw_, pz_ + hw_), (px_ - hw_, pz_ + hw_)]
                            ns_ = [(-1, 0), (0, -1), (1, 0), (0, 1)]
                            for k_ in range(4):
                                A_, B_ = c_[k_], c_[(k_ + 1) % 4]
                                _add_quad_w(sc, (A_[0], y0_, A_[1]), (B_[0], y0_, B_[1]),
                                            (B_[0], y0_ + 1.42, B_[1]), (A_[0], y0_ + 1.42, A_[1]),
                                            "SandstoneTrimDE", (ns_[k_][0], 0.0, ns_[k_][1]))
                            _add_quad_w(sc, (c_[0][0] - 0.04, y0_ + 1.46, c_[0][1] - 0.04),
                                        (c_[1][0] + 0.04, y0_ + 1.46, c_[1][1] - 0.04),
                                        (c_[2][0] + 0.04, y0_ + 1.46, c_[2][1] + 0.04),
                                        (c_[3][0] - 0.04, y0_ + 1.46, c_[3][1] + 0.04),
                                        "SandstoneTrimDE", (0, 1, 0))

                        for i_ in range(len(m_pts) - 1):
                            pA, pB = m_pts[i_], m_pts[i_ + 1]
                            yA = float(FSB.hgt_at(pA[0], pA[1]))
                            yB = float(FSB.hgt_at(pB[0], pB[1]))
                            segL = math.hypot(pB[0] - pA[0], pB[1] - pA[1])
                            if segL < 0.2:
                                continue
                            yaw_s = math.atan2(pB[1] - pA[1], pB[0] - pA[0])
                            # sandstone pier at each bay joint (lean 5-quad box, no bottom)
                            _pier_ex(pA[0], pA[1], yA)
                            # wrought-iron rails (top + mid + bottom) as 2-quad strips following terrain
                            sdx, sdz = (pB[0] - pA[0]) / segL, (pB[1] - pA[1]) / segL
                            snx, snz = -sdz, sdx
                            for frac_h, ry_ in ((1.10, 0.05), (0.72, 0.035), (0.22, 0.035)):
                                ya_r = yA + frac_h
                                yb_r = yB + frac_h
                                for sgn_ in (1.0, -1.0):
                                    ox_, oz_ = snx * 0.028 * sgn_, snz * 0.028 * sgn_
                                    _add_quad_w(sc, (pA[0] + ox_, ya_r, pA[1] + oz_),
                                                (pB[0] + ox_, yb_r, pB[1] + oz_),
                                                (pB[0] + ox_, yb_r + ry_, pB[1] + oz_),
                                                (pA[0] + ox_, ya_r + ry_, pA[1] + oz_),
                                                iron, (snx * sgn_, 0.0, snz * sgn_))
                            # vertical pickets every ~0.46 m, double-sided single quads
                            npk = max(2, int(round(segL / 0.58)))
                            for kp in range(1, npk):
                                tp = kp / npk
                                pxk = pA[0] + (pB[0] - pA[0]) * tp
                                pzk = pA[1] + (pB[1] - pA[1]) * tp
                                yk = yA + (yB - yA) * tp
                                for sgn_ in (1.0, -1.0):
                                    ox_, oz_ = snx * 0.022 * sgn_, snz * 0.022 * sgn_
                                    _add_quad_w(sc, (pxk + ox_ - sdx * 0.024, yk + 0.22, pzk + oz_ - sdz * 0.024),
                                                (pxk + ox_ + sdx * 0.024, yk + 0.22, pzk + oz_ + sdz * 0.024),
                                                (pxk + ox_ + sdx * 0.024, yk + 1.14, pzk + oz_ + sdz * 0.024),
                                                (pxk + ox_ - sdx * 0.024, yk + 1.14, pzk + oz_ - sdz * 0.024),
                                                iron, (snx * sgn_, 0.0, snz * sgn_))
                            # decorative diamond finial mid-bay (2 tris, double-sided)
                            mcx, mcz = 0.5 * (pA[0] + pB[0]) + snx * 0.02, 0.5 * (pA[1] + pB[1]) + snz * 0.02
                            ymid = 0.5 * (yA + yB) + 1.26
                            _add_tri_w(sc, (mcx - sdx * 0.10, ymid, mcz - sdz * 0.10),
                                       (mcx + sdx * 0.10, ymid, mcz + sdz * 0.10),
                                       (mcx, ymid + 0.19, mcz), iron, (snx, 0.0, snz))
                            _add_tri_w(sc, (mcx + sdx * 0.10, ymid, mcz + sdz * 0.10),
                                       (mcx - sdx * 0.10, ymid, mcz - sdz * 0.10),
                                       (mcx, ymid + 0.19, mcz), iron, (-snx, 0.0, -snz))
                        yend = float(FSB.hgt_at(m_pts[-1][0], m_pts[-1][1]))
                        _pier_ex(m_pts[-1][0], m_pts[-1][1], yend)
                        fence_count += 1
                        fence_len += fl
                        # register thin obstacle so later trees/hedges keep clear of the fence
                        fA, fB_ = rf[0], rf[-1]
                        Lf_ = math.hypot(fB_[0] - fA[0], fB_[1] - fA[1]) or 1.0
                        fux, fuz = (fB_[0] - fA[0]) / Lf_, (fB_[1] - fA[1]) / Lf_
                        fnx, fnz = -fuz * 0.30, fux * 0.30
                        fc_ = [(fA[0] + fnx, fA[1] + fnz), (fB_[0] + fnx, fB_[1] + fnz),
                               (fB_[0] - fnx, fB_[1] - fnz), (fA[0] - fnx, fA[1] - fnz)]
                        obbs.append(rect_obb(fc_))
    info["fences"] = fence_count
    info["fence_len"] = round(fence_len, 1)

    # ---- Trees: continuous named-street avenue rows + run rows + scatter ----
    rx0, rx1, rz0, rz1 = mrect
    major_streets = ("Tischbeinstraße", "Philosophenweg", "Schlangenweg", "Heckerstraße",
                     "Heinrich-Heine-Straße", "Emilienstraße", "Pfannkuchstraße")
    ordered_names = [nm for nm in major_streets if nm in blk["streets"]]
    ordered_names += [nm for nm in blk["streets"] if nm not in ordered_names]
    ave_cands = []
    streets_all = gt["osm"].get("streets") or []
    for nm in ordered_names:
        for st in streets_all:
            if (st.get("name") or "") != nm:
                continue
            geom = st.get("geometry_world") or []
            for ii in range(len(geom) - 1):
                ax, az = float(geom[ii][0]), float(geom[ii][1])
                bx, bz = float(geom[ii + 1][0]), float(geom[ii + 1][1])
                ddx, ddz = bx - ax, bz - az
                Ls = math.hypot(ddx, ddz)
                if Ls < 5.0:
                    continue
                ux_, uz_ = ddx / Ls, ddz / Ls
                for sgn in (1, -1):
                    nx_, nz_ = -uz_ * sgn, ux_ * sgn
                    tt = 2.5
                    while tt < Ls - 1.5:
                        for off in (6.8, 8.4, 10.0, 5.6, 12.0):
                            x_ = ax + ux_ * tt + nx_ * off
                            z_ = az + uz_ * tt + nz_ * off
                            if not (rx0 + 3.0 <= x_ <= rx1 - 3.0 and rz0 + 3.0 <= z_ <= rz1 - 3.0):
                                continue
                            if not _fast_clear(x_, z_, 2) or FSB.has_asphalt_pad(x_, z_, pad=1.1):
                                continue
                            if obb_blocked(obbs, x_, z_, margin=1.8):
                                continue
                            ave_cands.append((x_, z_))
                            break
                        tt += 10.2
    tree_cands = []
    for run in runs:
        pts, norms = run["pts"], run["norms"]
        acc = 4.0
        for i in range(1, len(pts) - 1):
            acc += math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
            if acc < 11.5:
                continue
            acc = 0.0
            tree_cands.append((pts[i][0] + norms[i][0] * 3.2, pts[i][1] + norms[i][1] * 3.2))
            tree_cands.append((pts[i][0] - norms[i][0] * 3.2, pts[i][1] - norms[i][1] * 3.2))
    rng = random.Random(seed * 131 + 7)
    for _ in range(45):
        tree_cands.append((rng.uniform(rx0 + 4, rx1 - 4), rng.uniform(rz0 + 4, rz1 - 4)))
    tree_cands = ave_cands + tree_cands
    if blk["id"] == "ks028_zentrum_west":
        def _in_netto_zone(x, z):
            dx_, dz_ = x - 5558.1, z + 6167.4
            t_ = dx_ * 0.36373 - dz_ * 0.93150
            d_ = dx_ * 0.93150 + dz_ * 0.36373
            return (-1.5 <= t_ <= 57.5 and -1.5 <= d_ <= 17.5)
        tree_cands = [p for p in tree_cands if not _in_netto_zone(p[0], p[1])]
    tree_cap = {"ks028_nw_weinberg": 38, "ks028_nw_weinberg_c": 34, "ks028_nw_weinberg_ne": 40,
                "ks028_nw_mitte_w": 44, "ks028_nw_mitte_e": 34,
                "ks028_sw_hecker_w": 36, "ks028_sw_hecker_e": 42,
                "ks028_ne_schlangenweg_w": 34, "ks028_ne_schlangenweg_m": 34,
                "ks028_ne_schlangenweg_e": 34,
                "ks028_zentrum_west": 44,
                "ks028_zentrum_ost": 44,
                "ks028_se_w": 44, "ks028_se_e": 44}.get(blk["id"], 60)
    try:
        nt = add_trees_safe(sc, tree_cands, obbs, mrect, placed_trees,
                            species_cycle=("linden", "linden", "linden", "oak", "birch"),
                            max_new=max(0, tree_cap - len(placed_trees)))
    except Exception as exc:
        print("  [warn] trees:", exc, flush=True)
        nt = 0
    info["trees"] = nt

    # ---- Furniture & signs ----
    props_added = []

    def place(kind, wx, wz, foot=0.6, pad=0.3, **kw):
        sp = safe_spot(sc, wx, wz, foot=foot, pad=pad, obbs=obbs, margin=1.4, srect=mrect)
        if sp is None:
            return None
        try:
            if kind == "planter":
                if _planter(sc, sp[0], sp[1], kw.get("seed", 1)):
                    props_added.append(kind)
            elif kind == "pylon":
                if _nvv_pylon(sc, sp[0], sp[1], kw.get("yaw", 0.0)):
                    props_added.append(kind)
            elif kind == "postbox":
                if _postbox(sc, sp[0], sp[1], kw.get("yaw", 0.0)):
                    props_added.append(kind)
            elif kind == "bench":
                _bench_lean(sc, sp[0], sp[1], math.radians(kw.get("yaw", 0.0)))
                props_added.append(kind)
            elif kind == "bikerack":
                _bike_rack_lean(sc, sp[0], sp[1], kw.get("yaw", 0.0))
                props_added.append(kind)
            elif kind == "bollard":
                _bollard_lean(sc, sp[0], sp[1])
                props_added.append(kind)
            elif kind == "recycle":
                _recycle_lean(sc, sp[0], sp[1], math.radians(kw.get("yaw", 0.0)))
                props_added.append(kind)
            elif kind == "stvo":
                if _stvo(sc, sp[0], sp[1], kw.get("yaw", 0.0), kw.get("code", "Z274-30")):
                    props_added.append(kind)
            elif kind == "shelter":
                r_s = 2.9
                ok = True
                for k in range(8):
                    a = math.tau * k / 8.0
                    if FSB.has_asphalt_pad(sp[0] + math.cos(a) * r_s, sp[1] + math.sin(a) * r_s, pad=0.35):
                        ok = False
                        break
                if ok and not obb_blocked(obbs, sp[0], sp[1], margin=r_s):
                    sc.add_bus_shelter((sp[0], sp[1]), math.radians(kw.get("yaw", 0.0)), bays=2, style="de_glass_dark")
                    props_added.append(kind)
            return sp
        except Exception as exc:
            print(f"  [warn] prop {kind}: {exc}", flush=True)
            return None

    bid = blk["id"]
    if bid == "ks028_nw_weinberg":
        # South Weinberg / Sophienstrasse 1 quadrant
        place("planter", 5140.0, -6428.0, 0.9, seed=4)
        place("planter", 5240.0, -6450.0, 0.9, seed=6)
        place("bench", 5143.0, -6431.0, 0.9, yaw=110.0)
        place("bench", 5412.0, -6425.0, 0.9, yaw=25.0)
        place("bollard", 5108.0, -6450.0, 0.3)
        place("bollard", 5380.0, -6452.0, 0.3)
        place("stvo", 5300.0, -6432.0, 0.4, yaw=200.0, code="Z274-30")
        place("stvo", 5118.0, -6445.0, 0.4, yaw=80.0, code="Z205")
        place("recycle", 5330.0, -6428.0, 1.7, yaw=12.0)
    elif bid == "ks028_nw_weinberg_c":
        # Central Weinberg strip (Emilienstr / Wichernweg / Pfannkuchstrasse)
        place("planter", 5190.0, -6400.0, 0.9, seed=7)
        place("planter", 5330.0, -6408.0, 0.9, seed=8)
        place("bench", 5193.0, -6398.0, 0.9, yaw=20.0)
        place("bench", 5333.0, -6406.0, 0.9, yaw=-20.0)
        place("bollard", 5320.0, -6418.0, 0.3)
        place("bollard", 5326.0, -6416.0, 0.3)
        place("stvo", 5312.0, -6412.0, 0.4, yaw=200.0, code="Z274-30")
        place("stvo", 5222.0, -6396.0, 0.4, yaw=160.0, code="Z205")
        place("recycle", 5126.0, -6408.0, 1.7, yaw=12.0)
        # Cycle 10: secondary-street furniture along Emilienstrasse
        place("planter", 5204.45, -6415.25, 0.9, seed=71)
        place("planter", 5226.45, -6415.25, 0.9, seed=72)
        place("bench", 5208.6, -6415.25, 0.9, yaw=0.0)
    elif bid == "ks028_nw_weinberg_ne":
        # North Weinberg / VCP quadrant
        place("planter", 5268.0, -6362.0, 0.9, seed=5)
        place("planter", 5330.0, -6372.0, 0.9, seed=3)
        place("planter", 5270.0, -6330.0, 0.9, seed=9)
        place("bench", 5271.0, -6360.0, 0.9, yaw=35.0)
        place("bench", 5333.0, -6370.0, 0.9, yaw=-20.0)
        place("stvo", 5312.0, -6375.0, 0.4, yaw=200.0, code="Z274-30")
        place("stvo", 5222.0, -6352.0, 0.4, yaw=160.0, code="Z205")
        place("recycle", 5372.0, -6380.0, 1.7, yaw=12.0)
        place("postbox", 5300.0, -6340.0, 0.55, yaw=20.0)
        # Cycle 10: Tischbeinstraße secondary-street furniture
        place("planter", 5116.45, -6358.85, 0.9, seed=73)
        place("bench", 5122.45, -6342.85, 0.9, yaw=90.0)
    elif bid == "ks028_nw_mitte_w":
        place("planter", 5200.0, -6262.0, 0.9, seed=41)
        place("planter", 5288.0, -6245.0, 0.9, seed=42)
        place("bench", 5203.0, -6260.0, 0.9, yaw=10.0)
        place("bench", 5291.0, -6243.0, 0.9, yaw=-40.0)
        place("bollard", 5260.0, -6254.0, 0.3)
        place("bollard", 5264.0, -6252.0, 0.3)
        place("stvo", 5256.0, -6258.0, 0.4, yaw=210.0, code="Z205")
        place("stvo", 5150.0, -6268.0, 0.4, yaw=180.0, code="Z205")
        place("recycle", 5136.0, -6230.0, 1.7, yaw=15.0)
    elif bid == "ks028_nw_mitte_e":
        place("planter", 5370.0, -6228.0, 0.9, seed=43)
        place("planter", 5330.0, -6270.0, 0.9, seed=44)
        place("postbox", 5332.0, -6248.0, 0.55, yaw=30.0)
        place("bench", 5373.0, -6226.0, 0.9, yaw=20.0)
        place("stvo", 5376.0, -6226.0, 0.4, yaw=95.0, code="Z274-30")
        place("recycle", 5318.0, -6210.0, 1.7, yaw=15.0)
    elif bid == "ks028_sw_hecker_w":
        place("postbox", 5187.6, -6016.5, 0.55, yaw=60.0)
        place("planter", 5140.0, -6040.0, 0.9, seed=21)
        place("planter", 5210.0, -6110.0, 0.9, seed=22)
        place("bench", 5143.0, -6043.0, 0.9, yaw=20.0)
        place("bench", 5213.0, -6112.0, 0.9, yaw=-35.0)
        place("bollard", 5205.0, -6010.0, 0.3)
        place("bollard", 5209.0, -6011.0, 0.3)
        place("stvo", 5150.0, -6030.0, 0.4, yaw=210.0, code="Z205")
        place("stvo", 5215.0, -6135.0, 0.4, yaw=100.0, code="Z274-30")
        place("recycle", 5230.0, -6018.0, 1.7, yaw=-18.0)
    elif bid == "ks028_sw_hecker_e":
        place("planter", 5315.1, -6040.6, 0.9, seed=23)
        place("planter", 5272.0, -6016.0, 0.9, seed=24)
        place("planter", 5385.0, -6110.0, 0.9, seed=25)
        place("bench", 5275.0, -6018.0, 0.9, yaw=5.0)
        place("bench", 5388.0, -6112.0, 0.9, yaw=20.0)
        place("bollard", 5320.0, -6058.0, 0.3)
        place("bollard", 5324.0, -6054.0, 0.3)
        place("bollard", 5432.0, -6152.0, 0.3)
        place("stvo", 5318.0, -6054.0, 0.4, yaw=210.0, code="Z274-30")
        place("stvo", 5356.0, -6114.0, 0.4, yaw=100.0, code="Z205")
        place("stvo", 5232.0, -6138.0, 0.4, yaw=250.0, code="Z274-30")
        place("recycle", 5315.1, -6040.6, 1.7, yaw=5.0)
    elif bid == "ks028_ne_schlangenweg_w":
        place("postbox", 5534.4, -6290.0, 0.55, yaw=-20.0)
        place("planter", 5516.0, -6346.0, 0.9, seed=11)
        place("planter", 5488.0, -6410.0, 0.9, seed=13)
        place("bench", 5520.0, -6348.0, 0.9, yaw=-15.0)
        place("stvo", 5468.0, -6350.0, 0.4, yaw=-70.0, code="Z205")
        place("stvo", 5510.0, -6305.0, 0.4, yaw=-20.0, code="Z274-30")
        place("recycle", 5436.0, -6452.0, 1.7, yaw=-10.0)
        # Cycle 10: Terrasse / Schlangenweg secondary-street furniture
        place("planter", 5436.15, -6415.55, 0.9, seed=74)
        place("bench", 5436.15, -6385.55, 0.9, yaw=90.0)
        # brass Stolpersteine near Terrasse 13 (5492.8,-6424.5)
        for k, (dx, dz) in enumerate(((-0.2, 0.25), (0.45, -0.15), (-0.75, -0.45))):
            sp = safe_spot(sc, 5492.8 + dx, -6424.5 + dz, foot=0.25, pad=0.18, obbs=obbs, margin=1.4, srect=mrect)
            if sp is not None:
                gy = float(FSB.surface_y(sp[0], sp[1], mode="max_ground"))
                add_box_w(sc, sp[0] - 0.085, sp[0] + 0.085, gy - 0.05, gy + 0.025, sp[1] - 0.085, sp[1] + 0.085,
                          "BrassStolpersteinDE", skip_bottom=True)
                props_added.append("stolperstein")
    elif bid == "ks028_ne_schlangenweg_m":
        place("planter", 5575.0, -6362.0, 0.9, seed=12)
        place("planter", 5648.0, -6396.0, 0.9, seed=14)
        place("bench", 5652.0, -6398.0, 0.9, yaw=20.0)
        place("bench", 5640.0, -6340.0, 0.9, yaw=-10.0)
        for bx, bz in [(5568.0, -6308.0), (5574.0, -6306.0), (5580.0, -6304.0)]:
            place("bollard", bx, bz, 0.3)
        place("stvo", 5560.0, -6314.0, 0.4, yaw=-20.0, code="Z274-30")
        place("stvo", 5630.0, -6386.0, 0.4, yaw=110.0, code="Z205")
        place("recycle", 5650.0, -6318.0, 1.7, yaw=10.0)
    elif bid == "ks028_ne_schlangenweg_e":
        place("planter", 5700.0, -6340.0, 0.9, seed=15)
        place("bench", 5704.0, -6342.0, 0.9, yaw=15.0)
        place("stvo", 5690.0, -6370.0, 0.4, yaw=150.0, code="Z205")
        place("recycle", 5690.6, -6407.1, 1.7, yaw=25.0)
        place("recycle", 5668.0, -6308.0, 1.7, yaw=10.0)
        # Cycle 10: Schlangenweg secondary-street furniture
        place("planter", 5666.15, -6381.55, 0.9, seed=75)
        place("bench", 5666.15, -6371.55, 0.9, yaw=90.0)
    elif bid == "ks028_zentrum_west":
        # bus stops on Philosophenweg (OSM: 5536.31,-6243.89 and 5480.54,-6282.66) aligned to road tangent
        place("pylon", 5533.2, -6244.3, 0.55, yaw=154.5)
        place("pylon", 5477.1, -6283.4, 0.55, yaw=-22.2)
        place("planter", 5488.0, -6206.0, 0.9, seed=31)
        place("planter", 5522.0, -6232.0, 0.9, seed=32)
        place("planter", 5568.0, -6216.0, 0.9, seed=33)
        place("bench", 5492.0, -6209.0, 0.9, yaw=70.0)
        place("bench", 5572.0, -6213.0, 0.9, yaw=20.0)
        place("bench", 5536.0, -6250.0, 0.9, yaw=-25.0)
        place("bollard", 5444.0, -6226.0, 0.3)
        place("bollard", 5448.0, -6234.0, 0.3)
        place("stvo", 5584.0, -6219.0, 0.4, yaw=115.0, code="Z274-30")
        place("stvo", 5448.0, -6228.0, 0.4, yaw=20.0, code="Z205")
        place("stvo", 5534.0, -6240.0, 0.4, yaw=-70.0, code="Z205")
        place("stvo", 5482.0, -6286.0, 0.4, yaw=-70.0, code="Z205")
        place("recycle", 5574.0, -6248.0, 1.7, yaw=35.0)
        # Cycle 7: central planters, bike racks & benches along Tischbein / Stilling / Philosophenweg
        for (px_, pz_, sd_) in ((5458.0, -6278.0, 61), (5476.0, -6268.0, 62), (5484.0, -6200.0, 63), (5486.0, -6190.0, 64)):
            place("planter", px_, pz_, 0.9, seed=sd_)
        for (bx_, bz_, by_) in ((5482.0, -6166.0, 95.0), (5476.0, -6170.0, 5.0), (5466.0, -6272.0, 75.0), (5486.0, -6262.0, 85.0)):
            place("bikerack", bx_, bz_, 1.0, yaw=by_)
        place("bench", 5472.0, -6274.0, 0.9, yaw=20.0)
        place("bench", 5478.0, -6162.0, 0.9, yaw=10.0)
    elif bid == "ks028_zentrum_ost":
        place("planter", 5612.0, -6206.0, 0.9, seed=34)
        place("planter", 5668.0, -6182.0, 0.9, seed=35)
        place("planter", 5718.0, -6178.0, 0.9, seed=36)
        place("bench", 5664.0, -6179.0, 0.9, yaw=-60.0)
        place("bench", 5616.0, -6203.0, 0.9, yaw=15.0)
        place("bollard", 5596.0, -6212.0, 0.3)
        place("bollard", 5602.0, -6210.0, 0.3)
        place("bollard", 5608.0, -6208.0, 0.3)
        place("stvo", 5688.0, -6188.0, 0.4, yaw=70.0, code="Z205")
        place("stvo", 5732.0, -6182.0, 0.4, yaw=160.0, code="Z274-30")
        place("stvo", 5656.0, -6186.0, 0.4, yaw=-30.0, code="Z205")
        place("recycle", 5720.0, -6224.0, 1.7, yaw=15.0)
        # Cycle 11: extra planters & bike racks on Tischbeinstraße / Stillingstraße edges
        place("planter", 5628.15, -6230.85, 0.9, seed=81)
        place("planter", 5638.15, -6242.85, 0.9, seed=82)
        place("bikerack", 5618.15, -6228.85, 1.0, yaw=10.0)
        place("bikerack", 5650.15, -6238.85, 1.0, yaw=80.0)
    elif bid == "ks028_se_w":
        place("planter", 5500.0, -6135.0, 0.9, seed=51)
        place("planter", 5568.0, -6124.0, 0.9, seed=52)
        place("bench", 5564.0, -6126.0, 0.9, yaw=15.0)
        place("postbox", 5542.0, -6112.0, 0.55, yaw=10.0)
        place("bollard", 5532.0, -6148.0, 0.3)
        place("bollard", 5536.0, -6148.0, 0.3)
        place("stvo", 5540.0, -6140.0, 0.4, yaw=110.0, code="Z205")
        place("recycle", 5520.0, -6120.0, 1.7, yaw=60.0)
        # Cycle 11: extra planter & bike racks on Rubensstraße / Heckerstraße
        place("planter", 5498.15, -6021.85, 0.9, seed=83)
        place("bikerack", 5522.15, -6053.85, 1.0, yaw=70.0)
        place("bikerack", 5544.15, -6121.85, 1.0, yaw=10.0)
    elif bid == "ks028_se_e":
        place("planter", 5640.0, -6122.0, 0.9, seed=53)
        place("planter", 5716.0, -6128.0, 0.9, seed=54)
        place("bench", 5636.0, -6124.0, 0.9, yaw=-25.0)
        place("bench", 5712.0, -6130.0, 0.9, yaw=10.0)
        place("stvo", 5600.0, -6112.0, 0.4, yaw=20.0, code="Z274-30")
        place("stvo", 5698.0, -6114.0, 0.4, yaw=-40.0, code="Z274-30")
        place("recycle", 5612.2, -6110.4, 1.7, yaw=60.0)
        place("recycle", 5702.5, -6095.5, 1.7, yaw=-30.0)
    info["props"] = {k: props_added.count(k) for k in sorted(set(props_added))}

    # ---- Export ----
    glb_path = os.path.join(OUT_DIR, f"{blk['id']}.glb")
    manifest_path = os.path.join(SDIR, "build", f"{blk['id']}_manifest.json")
    ok, rep = sc.build_and_verify(glb_path, max_mib=2.35, out_manifest_json=manifest_path, raise_on_fail=False)
    sz = os.path.getsize(glb_path) / 1048576.0 if os.path.exists(glb_path) else 0.0
    print(f"[{blk['id']}] ok={ok} built={built}/{len(cands)} heroes={info['heroes']} "
          f"size={sz:.3f}MiB verts={len(sc.mesh.verts)} tris={sc.mesh.triangle_count()} "
          f"runs={info['runs']} zebras={info.get('zebras')} trees={info.get('trees')} "
          f"lamps={info.get('lamps')} hedges={info.get('hedges')} props={info.get('props')} "
          f"road_hits={rep.get('road_hits')} masks={len(rep.get('masks', []))} "
          f"errors={rep.get('errors')}", flush=True)
    if not ok:
        print(f"  [FAIL] {blk['id']} mapkit errors: {rep.get('errors')}", flush=True)
    return {"scene": sc, "id": blk["id"], "name": blk["name"], "glb": glb_path, "report": rep}, info


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    # Cycle 6: load calibrated street-view camera poses for tree-sightline keepout cones
    SV_CAM_KEEPOUT.clear()
    try:
        sv_p = os.path.join(SDIR, "refs", "sv_camera_truth.json")
        if os.path.exists(sv_p):
            for sh in json.load(open(sv_p, "r", encoding="utf-8")).get("shots", []):
                if sh.get("wx") is None or sh.get("headingDeg") is None:
                    continue
                if str(sh.get("id", "")).startswith(("commons_01", "commons_02", "commons_03",
                                                      "commons_04", "commons_05", "commons_06", "commons_07")):
                    hd_ = math.radians(float(sh["headingDeg"]))
                    SV_CAM_KEEPOUT.append((float(sh["wx"]), float(sh["wz"]),
                                           math.sin(hd_), -math.cos(hd_), 26.0, 5.0))
        print(f"[KS-028] SV camera tree keepout cones: {len(SV_CAM_KEEPOUT)}", flush=True)
    except Exception as exc:
        print("  [warn] sv camera keepout:", exc, flush=True)
    blds_raw = gt["buildings"]
    # Deduplicate LoD2 building-part records sharing one identical footprint polygon: the GT
    # stores separate 3D part records for the same OSM building (identical polygon, different
    # height/area_m2). Keep the hero / tallest / largest canonical record per building.
    import collections
    _groups = collections.OrderedDict()
    for b in blds_raw:
        p = b.get("polygon_world") or []
        if len(p) < 3:
            key = ("nopoly", b["id"])
        else:
            key = tuple(sorted((round(float(x), 1), round(float(z), 1)) for x, z in p))
        _groups.setdefault(key, []).append(b)
    blds = []
    for _key, g in _groups.items():
        g2 = sorted(g, key=lambda b: (0 if b["id"] in HERO_IDS else 1,
                                      -float(b.get("height_m") or 0.0),
                                      -float(b.get("area_m2") or 0.0)))
        blds.append(g2[0])
    print(f"[KS-028] Deduplicated GT footprints: {len(blds_raw)} records -> {len(blds)} unique", flush=True)
    gt["buildings"] = blds
    fsb_j = json.load(open(os.path.join(SDIR, "build", "fsb_sector.json"), "r", encoding="utf-8"))
    roads_json = fsb_j.get("roads") or []
    specs = []
    infos = []
    print(f"[KS-028] Buildings in GT: {len(blds)}; roads: {len(roads_json)}", flush=True)
    for seed, blk in enumerate(BLOCKS):
        x0, x1, z0, z1 = blk["srect"]
        # strict disjoint spatial assignment by centroid
        sub = [b for b in blds if x0 <= float(b["cx"]) <= x1 and z0 <= float(b["cz"]) <= z1]
        print(f"\n=== {blk['id']} ({len(sub)} candidate buildings) ===", flush=True)
        sc = MapScene(name=blk["id"], tiles=TILES, anchor_xz=blk["anchor"], radius=200.0)
        for mn, (rgb, rough, metal, spec_) in EXTRA_SOLIDS.items():
            sc.mat_bank.register_solid_mat(mn, rgb, roughness=rough, metallic=metal, spec=spec_)
        _register_variant_mats(sc)
        spec, info = build_block(sc, blk, gt, sub, roads_json, seed)
        specs.append(spec)
        infos.append(info)
    print(f"\n[KS-028] Registering {len(specs)} sub-block scenes + native trees atomically...", flush=True)
    res = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=gt["sector"]["existing_landmark_ids"])
    if isinstance(res, dict):
        print("[KS-028] register result:", {k: v for k, v in res.items() if k in ("registered", "count", "total_entries", "superseded", "errors")}, flush=True)
    else:
        print("[KS-028] register result:", res, flush=True)
    with open(os.path.join(SDIR, "build", "cycle6_summary.json"), "w", encoding="utf-8") as f:
        json.dump(infos, f, indent=1, ensure_ascii=True)


if __name__ == "__main__":
    main()
