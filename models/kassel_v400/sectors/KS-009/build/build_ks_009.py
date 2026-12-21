#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-009 - Karlsaue West & Hessenkampfbahn (Tier 1 Hero, District: Suedstadt)
Cycle 3 Builder. Exports 4 strictly disjoint sub-block GLBs (<= 3.45 MiB each):
  1. ks009_suedstadt_west_blocks.glb     (x 6350..6485, z -6520..-6100)
  2. ks009_suedstadt_east_kaskade.glb    (x 6486..6635, z -6520..-6100)
  3. ks009_hessenkampfbahn_hero.glb      (x 6636..6794, z -6309..-6100)
  4. ks009_karlsaue_north_park.glb       (x 6636..6794, z -6520..-6310)
Cycle 3 upgrades:
  - Hessenkampfbahn: fine terrain-conforming 44x32 capsule mesh (N_rt=16,
    N_rp=20, lifted +0.095m/+0.086m + buried outer curb skirt -> ZERO terrain
    or path poking through red clay track / turf pitch), slim galvanized light
    masts with angled multi-lamp silver/white floodlight banks, continuous
    hornbeam perimeter hedge loop with zero gaps, dense native backdrop trees.
  - Karlsaue North Baroque parterre: built-in generated natural floral PBR
    carpet textures (burgundy, gold, rose, lavender + dark soil mulch + clipped
    boxwood + speckled lawn), fine terrain-conforming grid tessellation
    (+0.055..0.072m + buried edging so ZERO jagged poking triangles), dense
    continuous low clipped boxwood broderie ribbons (~0.40m tall with leafy
    alpha-MASK cards, zero gaps), footbridge landing paths, 80+ park trees.
  - Hillside/Auedamm: wild slope shrub thickets, weathered basalt outcrops,
    hillside footpaths, mid-slope viewing terrace with benches & lanterns,
    brighter cascade rill/foam/glint strips, enriched Parklokal terrace with
    cafe sets/planters/wall lanterns/menu lectern, Mahnmal footway link.
  - 220+ native mixed parkland trees (tree_*_lod1.glb, 0 baked), live Sierra
    Water 100% uncovered (ZERO opaque water quads over canals/lakes/Fulda).
Strictly ASCII / English.
"""
import PIL  # Preload Blender's Python 3.13 PIL before adding mapkit paths
import PIL.Image
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
import json
import math
import os
import random
import sys

ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
for p in (
    ROOT + "/models/baunatal_redzone_v300",
    ROOT + "/models/baunatal_v300",
    ROOT + "/models/kassel_v400/tools",
):
    if p not in sys.path:
        sys.path.insert(0, p)

import kassel_builder_kit as kbk
from mapkit import MapScene, furniture_de

SDIR = ROOT + "/models/kassel_v400/sectors/KS-009"
BUILD_DIR = SDIR + "/build"
LANDMARK_OUT = ROOT + "/docs/game_assets/landmarks"
TILES = [(412, 386), (412, 387), (413, 386), (413, 387)]


# ---------------------------------------------------------------------------
# Custom solid materials (linear RGB 0..1)
# ---------------------------------------------------------------------------
TEX_CACHE_DIR = BUILD_DIR + "/tex_cache"


def _save_baseline_jpeg(im, path, quality=78):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, format="JPEG", quality=int(quality), progressive=False, subsampling=2)
    return path


def _gen_floral_carpet_tex(name, base_rgb, palette, leaf_rgb, seed, density=1.0, size=320):
    """Generate seamless natural botanical flowerbed / foliage PBR carpet texture (baseline SOF0 JPEG)."""
    path = os.path.join(TEX_CACHE_DIR, f"ks009_{name}.jpg")
    if os.path.exists(path):
        return path
    W = int(size)
    rng = random.Random(int(seed))
    nprng = np.random.default_rng(int(seed))
    # Multi-scale mottled foliage/soil base
    low = nprng.normal(0.0, 1.0, (12, 12))
    low_im = Image.fromarray(np.clip(low * 40 + 128, 0, 255).astype(np.uint8)).resize((W, W), Image.BICUBIC)
    low_a = (np.asarray(low_im, dtype=np.float32) - 128.0) / 40.0
    mid = nprng.normal(0.0, 1.0, (48, 48))
    mid_im = Image.fromarray(np.clip(mid * 40 + 128, 0, 255).astype(np.uint8)).resize((W, W), Image.BICUBIC)
    mid_a = (np.asarray(mid_im, dtype=np.float32) - 128.0) / 40.0
    fine = nprng.normal(0.0, 1.0, (W, W))
    fb = np.array(base_rgb, dtype=np.float32).reshape(1, 1, 3)
    mottle = 0.80 + 0.20 * low_a + 0.14 * mid_a + 0.07 * fine
    arr = np.clip(fb * mottle[:, :, None], 0, 255)
    im = Image.fromarray(arr.astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(im, "RGBA")

    def wrap_ellipse(x, y, rx, ry, fill):
        for ox in (-W, 0, W):
            for oy in (-W, 0, W):
                if -rx <= x + ox <= W + rx and -ry <= y + oy <= W + ry:
                    dr.ellipse([x + ox - rx, y + oy - ry, x + ox + rx, y + oy + ry], fill=fill)

    # Organic dark foliage leaf speckles
    n_leaf = int(1500 * density)
    for _ in range(n_leaf):
        x = rng.uniform(0, W)
        y = rng.uniform(0, W)
        rx = rng.uniform(1.6, 4.0) * W / 320.0
        ry = rx * rng.uniform(0.45, 0.80)
        c = tuple(max(0, min(255, int(leaf_rgb[k] * rng.uniform(0.62, 1.38)))) for k in range(3)) + (220,)
        wrap_ellipse(x, y, rx, ry, c)
    # Clustered floral blossoms in palette (rich layered natural carpet)
    n_bloom = int(2100 * density)
    sc = W / 320.0
    for _ in range(n_bloom):
        x = rng.uniform(0, W)
        y = rng.uniform(0, W)
        col = palette[rng.randrange(len(palette))]
        npet = rng.randint(3, 6)
        for _p in range(npet):
            ox = x + rng.uniform(-13.0, 13.0) * sc
            oy = y + rng.uniform(-13.0, 13.0) * sc
            shade = rng.uniform(0.68, 1.20)
            cr = max(10, min(255, int(col[0] * shade)))
            cg = max(10, min(255, int(col[1] * shade)))
            cb = max(12, min(255, int(col[2] * shade)))
            rad = rng.uniform(1.4, 3.6) * sc
            wrap_ellipse(ox, oy, rad, rad * 0.88, (cr, cg, cb, 236))
            if rng.random() < 0.30:
                wrap_ellipse(ox + rng.uniform(-0.8, 0.8), oy + rng.uniform(-0.8, 0.8),
                             rad * 0.36, rad * 0.36,
                             (min(255, cr + 38), min(255, cg + 32), min(255, cb + 26), 235))
    # Slight organic softening then save baseline JPEG
    im = im.filter(ImageFilter.GaussianBlur(radius=0.45))
    return _save_baseline_jpeg(im, path, quality=76)


def _gen_mulch_tex(name="ParterreSoilMulchDE", seed=9911, size=256):
    path = os.path.join(TEX_CACHE_DIR, f"ks009_{name}.jpg")
    if os.path.exists(path):
        return path
    W = int(size)
    nprng = np.random.default_rng(int(seed))
    low = nprng.normal(0.0, 1.0, (24, 24))
    low_im = Image.fromarray(np.clip(low * 36 + 128, 0, 255).astype(np.uint8)).resize((W, W), Image.BICUBIC)
    low_a = (np.asarray(low_im, dtype=np.float32) - 128.0) / 36.0
    fine = nprng.normal(0.0, 1.0, (W, W))
    base = np.array([48.0, 34.0, 22.0], dtype=np.float32).reshape(1, 1, 3)
    arr = np.clip(base * (0.82 + 0.28 * low_a + 0.16 * fine)[:, :, None], 10, 120)
    im = Image.fromarray(arr.astype(np.uint8), "RGB")
    return _save_baseline_jpeg(im, path, quality=76)


_CUSTOM_TEX_MAT_SPECS = {}


def _ensure_custom_tex_mat(sc, name, img_path, roughness=0.90, metallic=0.0, spec=0.14):
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(img_path, check_existing=True)
    tex.image.colorspace_settings.name = "sRGB"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _install_custom_mat_hook(sc):
    """Wrap sc.mat_bank.get so custom floral/mulch PBR materials survive mapkit's factory reset."""
    mb = sc.mat_bank
    if getattr(mb, "_ks009_hook", False):
        return
    orig_get = mb.get

    def _get_with_custom(name):
        if name in _CUSTOM_TEX_MAT_SPECS:
            path, rough, met, sp = _CUSTOM_TEX_MAT_SPECS[name]
            return _ensure_custom_tex_mat(sc, name, path, roughness=rough, metallic=met, spec=sp)
        return orig_get(name)

    mb.get = _get_with_custom
    mb._ks009_hook = True


def _ensure_veranda_glow_mat():
    """Cycle 7: subtle warm amber emissive cove/lantern core material (bounded emission, survives factory reset)."""
    import bpy
    name = "VerandaWarmGlowDE"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (0.96, 0.76, 0.42, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.42
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (1.0, 0.70, 0.34, 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 1.0
    return mat


def _install_glow_hook(sc):
    mb = sc.mat_bank
    if getattr(mb, "_ks009_glow_hook", False):
        return
    prev_get = mb.get

    def _get_with_glow(name):
        if name == "VerandaWarmGlowDE":
            return _ensure_veranda_glow_mat()
        return prev_get(name)

    mb.get = _get_with_glow
    mb._ks009_glow_hook = True


def _gen_park_map_diagram():
    """Cycle 9: generate crisp simplified Karlsaue park outline diagram (baseline SOF0 JPEG) for the 4 bridge map boards."""
    path = os.path.join(TEX_CACHE_DIR, "ks009_ParkMapDiagramDE.jpg")
    if os.path.exists(path):
        return path
    os.makedirs(TEX_CACHE_DIR, exist_ok=True)
    W, H = 512, 224
    im = Image.new("RGB", (W, H), (222, 208, 174))
    dr = ImageDraw.Draw(im)
    # park lawn tint panels
    dr.rectangle([8, 8, W - 9, H - 9], fill=(196, 204, 160), outline=(88, 72, 46), width=3)
    # canal & lowland water band (soft blue-grey)
    dr.line([(120, 196), (210, 148), (308, 96), (410, 42)], fill=(122, 160, 176), width=12)
    dr.line([(120, 196), (210, 148), (308, 96), (410, 42)], fill=(176, 206, 216), width=5)
    # south lowland basin
    dr.rounded_rectangle([60, 164, 232, 204], radius=10, fill=(128, 164, 178), outline=(76, 96, 104), width=2)
    # parterre compartments (4 rectangles in s/t frame roughly aligned with map)
    for (x0, y0, col) in [(236, 108, (176, 62, 78)), (318, 108, (196, 150, 48)), (236, 154, (196, 150, 48)), (318, 154, (130, 108, 182))]:
        dr.rectangle([x0, y0, x0 + 62, y0 + 36], fill=col, outline=(62, 54, 36), width=2)
        dr.rectangle([x0 + 14, y0 + 8, x0 + 48, y0 + 28], fill=(92, 142, 68), outline=(50, 82, 42), width=1)
    # central fountain roundel + axis
    dr.line([(216, 150), (398, 150)], fill=(228, 214, 180), width=8)
    dr.ellipse([258, 132, 302, 168], fill=(126, 172, 188), outline=(214, 196, 156), width=4)
    # stadium oval (NE)
    dr.ellipse([356, 28, 452, 78], fill=(168, 86, 62), outline=(84, 60, 48), width=3)
    dr.ellipse([372, 40, 436, 66], fill=(92, 148, 66), outline=(50, 92, 42), width=2)
    # pavilion octagon & cascade lines
    oct_pts = [(350 + 12 * math.cos(math.pi * (k / 4.0 + 0.125)), 58 + 12 * math.sin(math.pi * (k / 4.0 + 0.125))) for k in range(8)]
    dr.polygon(oct_pts, fill=(228, 218, 190), outline=(70, 62, 46))
    dr.line([(92, 60), (154, 92), (216, 122)], fill=(242, 232, 204), width=3)
    dr.line([(84, 36), (218, 132)], fill=(200, 86, 46), width=3)
    # bridge ticks
    for (bx, by) in [(262, 126), (334, 82)]:
        dr.line([(bx - 7, by + 6), (bx + 7, by - 6)], fill=(244, 240, 220), width=5)
    # compass arrow + labels (diagram symbols; ASCII short captions)
    dr.polygon([(28, 32), (40, 54), (16, 54)], fill=(46, 58, 46))
    dr.line([(28, 54), (28, 66)], fill=(46, 58, 46), width=3)
    dr.text((20, 16), "N", fill=(36, 48, 40))
    dr.text((22, 70), "FULDA / AUEDAMM", fill=(60, 50, 34))
    dr.text((222, 88), "PARTERRE", fill=(46, 58, 40))
    dr.text((116, 184), "KARLSAUE", fill=(240, 236, 220))
    dr.text((364, 18), "STADION", fill=(46, 44, 36))
    im.save(path, format="JPEG", quality=86, progressive=False, subsampling=2)
    return path


def _ensure_park_map_diagram_mat(sc):
    name = "ParkMapDiagramDE"
    if name not in _CUSTOM_TEX_MAT_SPECS:
        path = _gen_park_map_diagram()
        _CUSTOM_TEX_MAT_SPECS[name] = (path, 0.84, 0.0, 0.16)
    _install_custom_mat_hook(sc)
    path_c, r_c, m_c, sp_c = _CUSTOM_TEX_MAT_SPECS[name]
    _ensure_custom_tex_mat(sc, name, path_c, roughness=r_c, metallic=m_c, spec=sp_c)
    return name


def register_floral_materials(sc):
    """Generate and register bespoke natural floral & foliage PBR materials (baseline JPEG)."""
    os.makedirs(TEX_CACHE_DIR, exist_ok=True)
    specs = [
        ("ParterreFloralBurgundyDE",
         _gen_floral_carpet_tex(
             "ParterreFloralBurgundyDE", (26, 46, 22),
             [(118, 16, 30), (148, 22, 38), (165, 42, 58), (128, 24, 46), (176, 74, 86), (198, 152, 42), (104, 82, 152)],
             (32, 64, 26), 7101, density=1.15),
         0.91, 0.0, 0.11),
        ("ParterreFloralGoldDE",
         _gen_floral_carpet_tex(
             "ParterreFloralGoldDE", (30, 52, 24),
             [(204, 142, 22), (226, 176, 38), (186, 112, 18), (238, 202, 78), (156, 112, 24), (112, 88, 158), (236, 224, 184)],
             (36, 72, 28), 7102, density=1.12),
         0.91, 0.0, 0.11),
        ("ParterreFloralRoseDE",
         _gen_floral_carpet_tex(
             "ParterreFloralRoseDE", (28, 50, 26),
             [(194, 78, 102), (220, 122, 142), (166, 52, 76), (236, 178, 188), (228, 214, 202), (120, 88, 164), (206, 158, 42)],
             (34, 68, 30), 7103, density=1.12),
         0.91, 0.0, 0.11),
        ("ParterreFloralLavenderDE",
         _gen_floral_carpet_tex(
             "ParterreFloralLavenderDE", (24, 46, 28),
             [(86, 66, 158), (112, 92, 184), (142, 118, 196), (162, 142, 212), (72, 54, 132), (196, 182, 224), (210, 184, 66)],
             (30, 62, 34), 7104, density=1.15),
         0.91, 0.0, 0.11),
        ("ParterreBoxwoodDE",
         _gen_floral_carpet_tex(
             "ParterreBoxwoodDE", (20, 48, 16),
             [(34, 78, 26), (48, 98, 34), (26, 62, 20), (58, 114, 40), (22, 52, 18)],
             (38, 84, 28), 7105, density=1.35, size=256),
         0.88, 0.0, 0.14),
        ("ParterreLawnTexDE",
         _gen_floral_carpet_tex(
             "ParterreLawnTexDE", (38, 68, 28),
             [(52, 88, 34), (44, 78, 30), (64, 102, 40), (48, 82, 32), (58, 94, 36)],
             (46, 84, 32), 7106, density=1.05, size=256),
         0.93, 0.0, 0.08),
        ("ParterreSoilMulchDE",
         _gen_mulch_tex("ParterreSoilMulchDE", 9911, 256),
         0.95, 0.0, 0.08),
    ]
    for (name, path, rough, met, spec) in specs:
        _CUSTOM_TEX_MAT_SPECS[name] = (path, rough, met, spec)
    _install_custom_mat_hook(sc)
    for (name, path, rough, met, spec) in specs:
        _ensure_custom_tex_mat(sc, name, path, roughness=rough, metallic=met, spec=spec)


def _downgrade_pbr_to_solid(sc, mat_name, rgb, roughness=0.84, metallic=0.0, spec=0.16):
    """Cycle 6: replace a PBR texture preset with a matching solid material (reclaims redundant map bytes)."""
    mb = sc.mat_bank
    if mat_name in mb._tex_specs:
        mb._tex_specs.pop(mat_name, None)
    mb._solid_specs[mat_name] = (
        (float(rgb[0]), float(rgb[1]), float(rgb[2])),
        float(roughness), float(metallic), float(spec),
    )


def register_materials(sc):
    mb = sc.mat_bank
    mb.register_solid_mat("TrackTerracottaDE", (0.34, 0.070, 0.036), roughness=0.93, metallic=0.0, spec=0.12)
    mb.register_solid_mat("TrackRimStoneDE", (0.36, 0.35, 0.33), roughness=0.88, metallic=0.0, spec=0.15)
    mb.register_solid_mat("TurfPitchDE", (0.068, 0.215, 0.058), roughness=0.92, metallic=0.0, spec=0.10)
    mb.register_solid_mat("TurfPitchStripeDE", (0.088, 0.255, 0.072), roughness=0.92, metallic=0.0, spec=0.10)
    mb.register_solid_mat("PitchLineWhiteDE", (0.86, 0.86, 0.83), roughness=0.84, metallic=0.0, spec=0.15)
    mb.register_solid_mat("ParkGravelDE", (0.46, 0.38, 0.26), roughness=0.95, metallic=0.0, spec=0.10)
    mb.register_solid_mat("ParkGravelWarmDE", (0.52, 0.39, 0.24), roughness=0.95, metallic=0.0, spec=0.10)
    mb.register_solid_mat("BasaltMemorialDE", (0.042, 0.046, 0.050), roughness=0.66, metallic=0.0, spec=0.35)
    mb.register_solid_mat("BasaltCapDE", (0.070, 0.075, 0.082), roughness=0.58, metallic=0.0, spec=0.40)
    mb.register_solid_mat("BoulderBasaltDE", (0.085, 0.090, 0.096), roughness=0.88, metallic=0.0, spec=0.22)
    mb.register_solid_mat("SandstoneTrimDE", (0.56, 0.48, 0.35), roughness=0.82, metallic=0.0, spec=0.22)
    mb.register_solid_mat("BronzePlaqueDE", (0.20, 0.13, 0.052), roughness=0.42, metallic=0.68, spec=0.52)
    mb.register_solid_mat("StepConcreteDE", (0.42, 0.41, 0.39), roughness=0.88, metallic=0.0, spec=0.15)
    mb.register_solid_mat("CascadeWetStoneDE", (0.115, 0.125, 0.128), roughness=0.30, metallic=0.0, spec=0.50)
    mb.register_solid_mat("CascadeWaterDE", (0.62, 0.80, 0.85), roughness=0.04, metallic=0.05, spec=0.95)
    mb.register_solid_mat("CascadeFoamDE", (0.92, 0.96, 0.97), roughness=0.34, metallic=0.0, spec=0.45)
    mb.register_solid_mat("CascadeGlintDE", (0.88, 0.95, 0.97), roughness=0.05, metallic=0.05, spec=0.95)
    mb.register_solid_mat("BasinFloorDE", (0.060, 0.082, 0.086), roughness=0.34, metallic=0.0, spec=0.45)
    mb.register_solid_mat("ParterreFlowerRedDE", (0.46, 0.052, 0.065), roughness=0.90, metallic=0.0, spec=0.10)
    mb.register_solid_mat("ParterreFlowerRoseDE", (0.64, 0.25, 0.27), roughness=0.90, metallic=0.0, spec=0.10)
    mb.register_solid_mat("ParterreFlowerGoldDE", (0.66, 0.43, 0.060), roughness=0.90, metallic=0.0, spec=0.10)
    mb.register_solid_mat("ParterreFlowerVioletDE", (0.24, 0.16, 0.42), roughness=0.90, metallic=0.0, spec=0.10)
    mb.register_solid_mat("ParterreLawnDE", (0.090, 0.215, 0.060), roughness=0.93, metallic=0.0, spec=0.08)
    mb.register_solid_mat("DarkWindowDE", (0.022, 0.035, 0.050), roughness=0.16, metallic=0.05, spec=0.65)
    mb.register_solid_mat("ReedBladeDE", (0.40, 0.45, 0.16), roughness=0.86, metallic=0.0, spec=0.12)
    mb.register_solid_mat("ReedDarkDE", (0.19, 0.30, 0.11), roughness=0.88, metallic=0.0, spec=0.12)
    mb.register_solid_mat("CattailBrownDE", (0.25, 0.14, 0.07), roughness=0.90, metallic=0.0, spec=0.10)
    mb.register_solid_mat("BronzeStatueDE", (0.15, 0.22, 0.16), roughness=0.52, metallic=0.55, spec=0.45)
    mb.register_solid_mat("FloodLampWhiteDE", (0.95, 0.96, 0.97), roughness=0.12, metallic=0.0, spec=0.85)
    mb.register_solid_mat("LanternGlassWarmDE", (0.95, 0.82, 0.52), roughness=0.25, metallic=0.0, spec=0.55)
    mb.register_solid_mat("MenuBoardDarkDE", (0.06, 0.09, 0.08), roughness=0.75, metallic=0.0, spec=0.25)
    # Cycle 4 additions: bridges, street accents, planters, flags
    mb.register_solid_mat("BridgeAshlarDE", (0.50, 0.46, 0.38), roughness=0.90, metallic=0.0, spec=0.16)
    mb.register_solid_mat("BridgeVoussoirDE", (0.60, 0.54, 0.43), roughness=0.86, metallic=0.0, spec=0.20)
    mb.register_solid_mat("LitfassGreenDE", (0.055, 0.155, 0.105), roughness=0.55, metallic=0.20, spec=0.40)
    mb.register_solid_mat("PosterCreamDE", (0.84, 0.79, 0.64), roughness=0.82, metallic=0.0, spec=0.18)
    mb.register_solid_mat("PosterRedDE", (0.52, 0.12, 0.11), roughness=0.82, metallic=0.0, spec=0.18)
    mb.register_solid_mat("PosterTealDE", (0.10, 0.28, 0.30), roughness=0.82, metallic=0.0, spec=0.18)
    mb.register_solid_mat("PlanterSoilDE", (0.10, 0.072, 0.048), roughness=0.96, metallic=0.0, spec=0.07)
    mb.register_solid_mat("BedFlowerRedDE", (0.58, 0.10, 0.13), roughness=0.90, metallic=0.0, spec=0.12)
    mb.register_solid_mat("BedFlowerGoldDE", (0.74, 0.52, 0.08), roughness=0.90, metallic=0.0, spec=0.12)
    mb.register_solid_mat("BedFlowerVioletDE", (0.30, 0.20, 0.52), roughness=0.90, metallic=0.0, spec=0.12)
    mb.register_solid_mat("FlagRedDE", (0.60, 0.048, 0.058), roughness=0.62, metallic=0.0, spec=0.30)
    mb.register_solid_mat("FlagWhiteDE", (0.92, 0.91, 0.88), roughness=0.62, metallic=0.0, spec=0.30)
    # Cycle 5 additions: sculpted flag sheen highlights, compact prop solids, solid replacements for redundant PBR maps
    mb.register_solid_mat("FlagRedHiDE", (0.80, 0.090, 0.100), roughness=0.46, metallic=0.0, spec=0.42)
    mb.register_solid_mat("FlagWhiteHiDE", (0.985, 0.975, 0.945), roughness=0.44, metallic=0.0, spec=0.45)
    mb.register_solid_mat("BenchFootConcreteDE", (0.46, 0.45, 0.43), roughness=0.90, metallic=0.0, spec=0.14)
    mb.register_solid_mat("ChimneyBrickDE", (0.34, 0.105, 0.072), roughness=0.90, metallic=0.0, spec=0.12)
    mb.register_solid_mat("PavilionCreamDE", (0.80, 0.73, 0.60), roughness=0.84, metallic=0.0, spec=0.18)
    mb.register_solid_mat("PlanterConcreteDE", (0.56, 0.55, 0.51), roughness=0.86, metallic=0.0, spec=0.16)
    # Cycle 6 additions
    mb.register_solid_mat("GraniteCapDE", (0.29, 0.29, 0.30), roughness=0.76, metallic=0.02, spec=0.30)
    mb.register_solid_mat("PlinthConcreteDE", (0.43, 0.43, 0.41), roughness=0.86, metallic=0.0, spec=0.15)
    mb.register_solid_mat("BinSteelGreenDE", (0.075, 0.155, 0.095), roughness=0.46, metallic=0.42, spec=0.38)
    _install_glow_hook(sc)


# ---------------------------------------------------------------------------
# World-space mesh helpers (grounded to live .fsb)
# ---------------------------------------------------------------------------
def loc(sc, wx, wy, wz):
    return sc.to_local(wx, wy, wz)


def _dir_local(dx, dy, dz):
    return (dx, -dz, dy)


def quad_facing(sc, wpts, mat, out_w=None, force_up=False, uv_scale=None):
    """Emit a planar polygon (3 or 4 world pts) with normal oriented toward out_w (or +Y up)."""
    pts = [sc.to_local(*p) for p in wpts]
    if len(pts) < 3:
        return
    if len(pts) == 4:
        e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
        e2 = (pts[2][0] - pts[0][0], pts[2][1] - pts[0][1], pts[2][2] - pts[0][2])
    else:
        e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
        e2 = (pts[2][0] - pts[0][0], pts[2][1] - pts[0][1], pts[2][2] - pts[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if force_up or out_w is None:
        want = (0.0, 0.0, 1.0)
    else:
        want = _dir_local(out_w[0], out_w[1], out_w[2])
    if nx * want[0] + ny * want[1] + nz * want[2] < 0.0:
        pts = list(reversed(pts))
    u0 = float(uv_scale) if uv_scale is not None else (1.0 / sc.mesh.uv_meters)
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    uvs = []
    # planar UVs from first edges
    a, b = pts[0], pts[1]
    lu = math.hypot(b[0] - a[0], b[1] - a[1]) * u0
    for k, p in enumerate(pts):
        if k == 0:
            uvs.append((0.0, 0.0))
        elif k == 1:
            uvs.append((lu, 0.0))
        else:
            lv = math.dist(p, a) * u0
            uvs.append((lu if k == 2 else 0.0, lv))
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def add_box_world_xz(sc, wx0, wz0, wx1, wz1, y_bot_world_y, y_top_world_y, mat, uv_scale=None):
    ax, ay, az = wx0, y_bot_world_y, wz0
    bx, by, bz = wx1, y_top_world_y, wz1
    lx0, ly0, lz0 = loc(sc, ax, ay, az)
    lx1, ly1, lz1 = loc(sc, bx, by, bz)
    p_min = (min(lx0, lx1), min(ly0, ly1), min(lz0, lz1))
    p_max = (max(lx0, lx1), max(ly0, ly1), max(lz0, lz1))
    sc.mesh.add_box_world(p_min, p_max, mat, uv_scale=uv_scale)


def add_grounded_box(sc, wx0, wz0, wx1, wz1, top_rel_h, mat, buried=1.2, uv_scale=None):
    cs = [(wx0, wz0), (wx1, wz0), (wx1, wz1), (wx0, wz1)]
    gys = [sc.ground_y(x, z) for x, z in cs]
    add_box_world_xz(sc, wx0, wz0, wx1, wz1, min(gys) - buried, max(gys) + top_rel_h, mat, uv_scale=uv_scale)


def add_oriented_box(sc, cx, cz, ang_deg, s0, s1, q0, q1, y0, y1, mat, skip_bottom=False):
    """Oriented box in local (s,q) frame at world center (cx,cz). y0,y1 absolute world Y."""
    a = math.radians(ang_deg)
    ux, uz = math.cos(a), math.sin(a)
    vx, vz = -uz, ux

    def WP(s, q, y):
        return (cx + s * ux + q * vx, y, cz + s * uz + q * vz)

    def P(s, q, y, so, qo, yo):
        p = WP(s, q, y)
        o = (ux * so + vx * qo, yo, uz * so + vz * qo)
        return p, o

    # top / bottom
    quad_facing(sc, [WP(s0, q0, y1), WP(s1, q0, y1), WP(s1, q1, y1), WP(s0, q1, y1)], mat, force_up=True)
    if not skip_bottom:
        quad_facing(sc, [WP(s0, q0, y0), WP(s1, q0, y0), WP(s1, q1, y0), WP(s0, q1, y0)], mat, out_w=(0, -1, 0))
    # q=q0 side faces outward -v = (-vx, -vz)
    quad_facing(sc, [WP(s0, q0, y0), WP(s1, q0, y0), WP(s1, q0, y1), WP(s0, q0, y1)], mat, out_w=(-vx, 0, -vz))
    # q=q1 side
    quad_facing(sc, [WP(s0, q1, y0), WP(s1, q1, y0), WP(s1, q1, y1), WP(s0, q1, y1)], mat, out_w=(vx, 0, vz))
    # s=s0 side outward -u
    quad_facing(sc, [WP(s0, q0, y0), WP(s0, q1, y0), WP(s0, q1, y1), WP(s0, q0, y1)], mat, out_w=(-ux, 0, -uz))
    # s=s1 side outward +u
    quad_facing(sc, [WP(s1, q0, y0), WP(s1, q1, y0), WP(s1, q1, y1), WP(s1, q0, y1)], mat, out_w=(ux, 0, uz))


def add_beam(sc, p0, p1, w, h, mat):
    """Rectangular prism beam between two world points p0,p1 (cross-section w x h)."""
    ax, ay, az = p0
    bx, by, bz = p1
    dx, dy, dz = bx - ax, by - ay, bz - az
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-4:
        return
    dx /= L; dy /= L; dz /= L
    # side vector = normalize(cross(d, up))
    sx = -dz
    sz = dx
    sl = math.hypot(sx, sz)
    if sl < 1e-5:
        sx, sz = 1.0, 0.0
    else:
        sx /= sl; sz /= sl
    sy = 0.0
    # up2 = cross(side, d)
    ux_ = sy * dz - sz * dy
    uy_ = sz * dx - sx * dz
    uz_ = sx * dy - sy * dx
    ul = math.sqrt(ux_ * ux_ + uy_ * uy_ + uz_ * uz_) or 1.0
    ux_ /= ul; uy_ /= ul; uz_ /= ul

    def corner(p, sgn_s, sgn_u):
        return (p[0] + sx * w * 0.5 * sgn_s + ux_ * h * 0.5 * sgn_u,
                p[1] + sy * w * 0.5 * sgn_s + uy_ * h * 0.5 * sgn_u,
                p[2] + sz * w * 0.5 * sgn_s + uz_ * h * 0.5 * sgn_u)

    c000, c001, c010, c011 = corner(p0, -1, -1), corner(p0, -1, 1), corner(p0, 1, -1), corner(p0, 1, 1)
    c100, c101, c110, c111 = corner(p1, -1, -1), corner(p1, -1, 1), corner(p1, 1, -1), corner(p1, 1, 1)
    quad_facing(sc, [c000, c100, c110, c010], mat, out_w=(ux_, uy_, uz_))
    quad_facing(sc, [c001, c101, c111, c011], mat, out_w=(-ux_, -uy_, -uz_))
    quad_facing(sc, [c000, c100, c101, c001], mat, out_w=(-sx, -sy, -sz))
    quad_facing(sc, [c010, c110, c111, c011], mat, out_w=(sx, sy, sz))
    quad_facing(sc, [c000, c010, c011, c001], mat, out_w=(-dx, -dy, -dz))
    quad_facing(sc, [c100, c110, c111, c101], mat, out_w=(dx, dy, dz))


def add_sign_quad(sc, center_w, right_w, normal_w, width, height, mat):
    cx, cy, cz = center_w
    rx, ry, rz = right_w
    rl = math.sqrt(rx * rx + ry * ry + rz * rz) or 1.0
    rx /= rl; ry /= rl; rz /= rl
    nx, ny, nz = normal_w
    ulx = ry * nz - rz * ny
    uly = rz * nx - rx * nz
    ulz = rx * ny - ry * nx
    hw, hh = width * 0.5, height * 0.5
    p0 = (cx - rx * hw - ulx * hh, cy - ry * hw - uly * hh, cz - rz * hw - ulz * hh)
    p1 = (cx + rx * hw - ulx * hh, cy + ry * hw - uly * hh, cz + rz * hw - ulz * hh)
    p2 = (cx + rx * hw + ulx * hh, cy + ry * hw + uly * hh, cz + rz * hw + ulz * hh)
    p3 = (cx - rx * hw + ulx * hh, cy - ry * hw + uly * hh, cz - rz * hw + ulz * hh)
    pts = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def add_upright_sign(sc, center_w, face_out_w, width, height, mat):
    """Cycle 4: double-sided text sign that reads upright (up=+Y) from both faces; face_out_w = horizontal facing direction."""
    fx, fz = float(face_out_w[0]), float(face_out_w[2] if len(face_out_w) > 2 else face_out_w[1])
    L = math.hypot(fx, fz) or 1.0
    fx /= L
    fz /= L
    # front: right r=(fz,0,-fx), n=-f -> up = cross(r,n) = +Y, geometric face normal = +f
    add_sign_quad(sc, center_w, (fz, 0.0, -fx), (-fx, 0.0, -fz), width, height, mat)
    # back: right -r, n=+f -> up = +Y, geometric face normal = -f
    add_sign_quad(sc, center_w, (-fz, 0.0, fx), (fx, 0.0, fz), width, height, mat)


def add_step_block(sc, cx, cz, ang_deg, hd, hw, y0, y1, mat_side="StepConcreteDE", mat_top="ParkGravelWarmDE"):
    """Lightweight 4-face step tread block (top cap + front/back/2 side skirts, no bottom) to save GLB budget."""
    a = math.radians(ang_deg)
    ux_, uz_ = math.cos(a), math.sin(a)
    vx_, vz_ = -uz_, ux_

    def WP(s, q, y):
        return (cx + s * ux_ + q * vx_, y, cz + s * uz_ + q * vz_)

    quad_facing(sc, [WP(-hd, -hw, y1), WP(hd, -hw, y1), WP(hd, hw, y1), WP(-hd, hw, y1)], mat_top, force_up=True)
    quad_facing(sc, [WP(-hd, -hw, y0), WP(hd, -hw, y0), WP(hd, -hw, y1), WP(-hd, -hw, y1)], mat_side, out_w=(-vx_, 0.0, -vz_))
    quad_facing(sc, [WP(-hd, hw, y0), WP(hd, hw, y0), WP(hd, hw, y1), WP(-hd, hw, y1)], mat_side, out_w=(vx_, 0.0, vz_))
    quad_facing(sc, [WP(-hd, -hw, y0), WP(-hd, hw, y0), WP(-hd, hw, y1), WP(-hd, -hw, y1)], mat_side, out_w=(-ux_, 0.0, -uz_))
    quad_facing(sc, [WP(hd, -hw, y0), WP(hd, hw, y0), WP(hd, hw, y1), WP(hd, -hw, y1)], mat_side, out_w=(ux_, 0.0, uz_))


def add_wild_shrub_band(sc, pts_wxz, height=1.45, width=1.0, seed=0, station=0.50):
    """Cycle 4 budget-efficient wild hillside shrub ribbon: 3 crossed alpha-MASK leaf cards + domed crown card per station."""
    rng = random.Random(int(seed) * 37 + 5)
    samples = []
    for i in range(len(pts_wxz) - 1):
        x0, z0 = pts_wxz[i]
        x1, z1 = pts_wxz[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        if seg < 0.05:
            continue
        n = max(1, int(math.ceil(seg / station)))
        for k in range(n + (1 if i == len(pts_wxz) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, (x1 - x0) / seg, (z1 - z0) / seg))
    for idx, (wx, wz, tx, tz) in enumerate(samples):
        if sc.is_asphalt(wx, wz):
            continue
        gy = sc.ground_y(wx, wz)
        nh = height * (0.82 + 0.28 * (0.5 + 0.5 * math.sin(idx * 0.63 + seed)))
        nw = width * rng.uniform(0.94, 1.08)
        nx, nz = -tz, tx
        # terrain extent under the shrub footprint (steep hillside safe: cards grounded down to lowest skirt ground)
        R = nw * 0.44
        g_samp = [gy]
        for oxf, ozf in ((R, 0.0), (-R, 0.0), (0.0, R), (0.0, -R), (R * 0.65, R * 0.65), (-R * 0.65, R * 0.65), (R * 0.65, -R * 0.65), (-R * 0.65, -R * 0.65)):
            g_samp.append(sc.ground_y(wx + oxf, wz + ozf))
        g_lo, g_hi = min(g_samp), max(g_samp)
        base_y = g_lo - 0.22
        top_y = min(g_hi + nh, base_y + 3.4)
        yc = 0.5 * (base_y + top_y)
        hv = 0.5 * (top_y - base_y)
        c_loc = sc.to_local(wx, yc, wz)
        m1 = "BotanicalLeafMaskDE" if (idx + seed) % 3 else "BotanicalLeafDarkDE"
        m2 = "BotanicalLeafMaskDE" if (idx + seed) % 4 else "BotanicalLeafDarkDE"
        # central cards: along tangent, across normal, and two shifted shoulder skirts
        sc.add_foliage_card(c_loc, (tx, -tz, 0.0), (0.0, 0.0, 1.0), nw * 0.72, hv, mat_name=m1)
        sc.add_foliage_card(c_loc, (nx, -nz, 0.0), (0.0, 0.0, 1.0), nw * 0.70, hv, mat_name=m2)
        if idx % 2 == 0:
            ca, sa = math.cos(0.78 + idx * 0.41), math.sin(0.78 + idx * 0.41)
            sc.add_foliage_card(c_loc, (ca, -sa, 0.0), (0.0, 0.0, 1.0), nw * 0.62, hv * 0.96, mat_name=m1)
        for sgn_s in (-1.0, 1.0):
            sx_ = wx + nx * nw * 0.40 * sgn_s
            sz_ = wz + nz * nw * 0.40 * sgn_s
            g_loc = sc.ground_y(sx_, sz_)
            y0s = min(base_y, g_loc - 0.22)
            y1s = max(g_loc + nh * 0.72, gy + nh * 0.55)
            c_s = sc.to_local(sx_, 0.5 * (y0s + y1s), sz_)
            sc.add_foliage_card(c_s, (tx, -tz, 0.0), (0.0, 0.0, 1.0), nw * 0.65, 0.5 * (y1s - y0s),
                                mat_name=m2 if sgn_s > 0 else m1)
        # domed crown card only on gentle terrain (small gap, stays within grounded-leaf exemption)
        if (g_hi - g_lo) <= 0.62:
            c_top = sc.to_local(wx + rng.uniform(-0.1, 0.1), g_hi + nh * 0.76, wz + rng.uniform(-0.1, 0.1))
            ang = rng.uniform(0.0, math.pi)
            ux_, uz_ = math.cos(ang), math.sin(ang)
            sc.add_foliage_card(c_top, (ux_, -uz_, 0.0), (-uz_, -ux_, 0.0), nw * 0.62, nw * 0.56, mat_name="BotanicalLeafMaskDE")


def emit_face_box(sc, fr, u0, u1, out0, out1, y0, y1, mat, skip_bottom=False):
    """Box attached to a building face frame (from mapkit BuildingHandle.faces)."""
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def WP(u, d, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    quad_facing(sc, [WP(u0, out1, y0), WP(u1, out1, y0), WP(u1, out1, y1), WP(u0, out1, y1)], mat, out_w=(nx, 0, nz))
    quad_facing(sc, [WP(u0, out0, y0), WP(u1, out0, y0), WP(u1, out0, y1), WP(u0, out0, y1)], mat, out_w=(-nx, 0, -nz))
    quad_facing(sc, [WP(u0, out0, y0), WP(u0, out1, y0), WP(u0, out1, y1), WP(u0, out0, y1)], mat, out_w=(-ux, 0, -uz))
    quad_facing(sc, [WP(u1, out0, y0), WP(u1, out1, y0), WP(u1, out1, y1), WP(u1, out0, y1)], mat, out_w=(ux, 0, uz))
    quad_facing(sc, [WP(u0, out0, y1), WP(u1, out0, y1), WP(u1, out1, y1), WP(u0, out1, y1)], mat, force_up=True)
    if not skip_bottom:
        quad_facing(sc, [WP(u0, out0, y0), WP(u1, out0, y0), WP(u1, out1, y0), WP(u0, out1, y0)], mat, out_w=(0, -1, 0))


def add_flat_strip(sc, pts_wxz, width, mat, y_off=0.028, seg_max=4.0, skip_asphalt=True, min_y=None):
    """Drape a flat ribbon mesh onto live terrain along a world XZ polyline."""
    if len(pts_wxz) < 2:
        return
    hw = width * 0.5
    for i in range(len(pts_wxz) - 1):
        x0, z0 = pts_wxz[i]
        x1, z1 = pts_wxz[i + 1]
        seg_len = math.hypot(x1 - x0, z1 - z0)
        if seg_len < 0.05:
            continue
        n_sub = max(1, int(math.ceil(seg_len / seg_max)))
        dx, dz = (x1 - x0) / seg_len, (z1 - z0) / seg_len
        nx, nz = -dz, dx
        for k in range(n_sub):
            t0, t1 = k / float(n_sub), (k + 1) / float(n_sub)
            ax, az = x0 + (x1 - x0) * t0, z0 + (z1 - z0) * t0
            bx, bz = x0 + (x1 - x0) * t1, z0 + (z1 - z0) * t1
            mx, mz = (ax + bx) * 0.5, (az + bz) * 0.5
            if skip_asphalt and sc.is_asphalt(mx, mz):
                continue
            left_pts = [(ax + nx * hw, az + nz * hw), (bx + nx * hw, bz + nz * hw)]
            right_pts = [(bx - nx * hw, bz - nz * hw), (ax - nx * hw, az - nz * hw)]
            if skip_asphalt:
                if any(sc.is_asphalt(px, pz) for px, pz in left_pts + right_pts):
                    continue
            qpts = left_pts + right_pts
            if min_y is not None:
                if any(sc.ground_y(px, pz) < min_y for px, pz in qpts):
                    continue
            p0 = loc(sc, qpts[0][0], sc.ground_y(*qpts[0]) + y_off, qpts[0][1])
            p1 = loc(sc, qpts[1][0], sc.ground_y(*qpts[1]) + y_off, qpts[1][1])
            p2 = loc(sc, qpts[2][0], sc.ground_y(*qpts[2]) + y_off, qpts[2][1])
            p3 = loc(sc, qpts[3][0], sc.ground_y(*qpts[3]) + y_off, qpts[3][1])
            sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, force_up=True)


def add_ground_poly(sc, pts_xz, mat, y_off=0.035):
    """Draped terrain-hugging convex polygon via centroid fan."""
    if len(pts_xz) < 3:
        return
    if any(sc.is_asphalt(x, z) for x, z in pts_xz):
        return
    cx = sum(p[0] for p in pts_xz) / len(pts_xz)
    cz = sum(p[1] for p in pts_xz) / len(pts_xz)
    cy = sc.ground_y(cx, cz) + y_off
    c = loc(sc, cx, cy, cz)
    pts_l = [loc(sc, x, sc.ground_y(x, z) + y_off, z) for x, z in pts_xz]
    n = len(pts_l)
    u0 = 1.0 / sc.mesh.uv_meters
    for i in range(n):
        a = pts_l[i]
        b = pts_l[(i + 1) % n]
        v1 = (a[0] - c[0], a[1] - c[1])
        v2 = (b[0] - c[0], b[1] - c[1])
        cr = v1[0] * v2[1] - v1[1] * v2[0]
        if cr >= 0:
            ia, ib = sc.mesh.add_vert(*a), sc.mesh.add_vert(*b)
            ic = sc.mesh.add_vert(*c)
            sc.mesh.add_face((ic, ia, ib), mat,
                             uvs=[((c[0] * u0) % 1.0, (c[1] * u0) % 1.0),
                                  ((a[0] * u0) % 1.0, (a[1] * u0) % 1.0),
                                  ((b[0] * u0) % 1.0, (b[1] * u0) % 1.0)], smooth=False)
        else:
            ia, ib = sc.mesh.add_vert(*a), sc.mesh.add_vert(*b)
            ic = sc.mesh.add_vert(*c)
            sc.mesh.add_face((ic, ib, ia), mat,
                             uvs=[((c[0] * u0) % 1.0, (c[1] * u0) % 1.0),
                                  ((b[0] * u0) % 1.0, (b[1] * u0) % 1.0),
                                  ((a[0] * u0) % 1.0, (a[1] * u0) % 1.0)], smooth=False)


def add_ground_quad_grid(sc, corners4, mat, y_off=0.035, ns=4, nt=2):
    """Draped rectangular panel given 4 world XZ corners p00,p10,p11,p01."""
    p00, p10, p11, p01 = corners4

    def Pt(i, j):
        fu, fv = i / float(ns), j / float(nt)
        ax = p00[0] + (p10[0] - p00[0]) * fu
        az = p00[1] + (p10[1] - p00[1]) * fu
        bx = p01[0] + (p11[0] - p01[0]) * fu
        bz = p01[1] + (p11[1] - p01[1]) * fu
        return (ax + (bx - ax) * fv, az + (bz - az) * fv)

    for i in range(ns):
        for j in range(nt):
            q = [Pt(i, j), Pt(i + 1, j), Pt(i + 1, j + 1), Pt(i, j + 1)]
            if any(sc.is_asphalt(x, z) for x, z in q):
                continue
            wp = [(x, sc.ground_y(x, z) + y_off, z) for x, z in q]
            quad_facing(sc, wp, mat, force_up=True)


def add_tiled_ground_quad_local(sc, qpts_wxz, mat, y_off=0.05, uv_m=3.2, u_origin=0.0, v_origin=0.0):
    """Terrain-conforming quad with continuous world-space UVs (seamless tiled organic textures)."""
    locs = []
    uvs = []
    for (wx, wz) in qpts_wxz:
        wy = sc.ground_y(wx, wz) + y_off
        locs.append(sc.to_local(wx, wy, wz))
        uvs.append((wx / uv_m + u_origin, wz / uv_m + v_origin))
    # Ensure +Z up winding in Blender local coords
    a, b, c, d = locs
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nz < 0.0:
        locs = [locs[0], locs[3], locs[2], locs[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*p) for p in locs]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def add_tiled_parterre_rect(sc, s0, s1, t0, t1, mat, y_off=0.055, ds=1.0, dt=0.55, uv_m=3.2):
    """Fine terrain-conforming tessellated rectangle in parterre (s,t) frame with continuous UVs."""
    ns = max(1, int(math.ceil((s1 - s0) / ds)))
    nt = max(1, int(math.ceil((t1 - t0) / dt)))
    for i in range(ns):
        sa = s0 + (s1 - s0) * i / ns
        sb = s0 + (s1 - s0) * (i + 1) / ns
        for j in range(nt):
            ta = t0 + (t1 - t0) * j / nt
            tb = t0 + (t1 - t0) * (j + 1) / nt
            q = [PAR(sa, ta), PAR(sb, ta), PAR(sb, tb), PAR(sa, tb)]
            if any(sc.is_asphalt(x, z) for x, z in q):
                continue
            add_tiled_ground_quad_local(sc, q, mat, y_off=y_off, uv_m=uv_m)


def add_tiled_terrain_poly(sc, pts_wxz, mat, y_off=0.06, ds=1.0, dt=0.6, bbox_st=None, uv_m=3.2):
    """Tessellate a star-convex/oval polygon in (s,t) or world bbox onto a fine grid clipped by point-in-poly."""
    # Point-in-polygon helper
    def in_poly(px, pz):
        inside = False
        n = len(pts_wxz)
        j = n - 1
        for i in range(n):
            xi, zi = pts_wxz[i]
            xj, zj = pts_wxz[j]
            if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / (zj - zi + 1e-12) + xi):
                inside = not inside
            j = i
        return inside

    # If bbox_st provided, it is (smin, smax, tmin, tmax) in parterre (s,t) coords
    if bbox_st is not None:
        smin, smax, tmin, tmax = bbox_st
        ns = max(1, int(math.ceil((smax - smin) / ds)))
        nt = max(1, int(math.ceil((tmax - tmin) / dt)))
        for i in range(ns):
            sa = smin + (smax - smin) * i / ns
            sb = smin + (smax - smin) * (i + 1) / ns
            for j in range(nt):
                ta = tmin + (tmax - tmin) * j / nt
                tb = tmin + (tmax - tmin) * (j + 1) / nt
                q = [PAR(sa, ta), PAR(sb, ta), PAR(sb, tb), PAR(sa, tb)]
                if not (in_poly(*q[0]) and in_poly(*q[1]) and in_poly(*q[2]) and in_poly(*q[3])):
                    continue
                if any(sc.is_asphalt(x, z) for x, z in q):
                    continue
                add_tiled_ground_quad_local(sc, q, mat, y_off=y_off, uv_m=uv_m)
    else:
        xs = [p[0] for p in pts_wxz]
        zs = [p[1] for p in pts_wxz]
        xmin, xmax, zmin, zmax = min(xs), max(xs), min(zs), max(zs)
        nx = max(1, int(math.ceil((xmax - xmin) / ds)))
        nz = max(1, int(math.ceil((zmax - zmin) / dt)))
        for i in range(nx):
            xa = xmin + (xmax - xmin) * i / nx
            xb = xmin + (xmax - xmin) * (i + 1) / nx
            for j in range(nz):
                za = zmin + (zmax - zmin) * j / nz
                zb = zmin + (zmax - zmin) * (j + 1) / nz
                q = [(xa, za), (xb, za), (xb, zb), (xa, zb)]
                if not (in_poly(*q[0]) and in_poly(*q[1]) and in_poly(*q[2]) and in_poly(*q[3])):
                    continue
                if any(sc.is_asphalt(x, z) for x, z in q):
                    continue
                add_tiled_ground_quad_local(sc, q, mat, y_off=y_off, uv_m=uv_m)


def add_parterre_box_ribbon(sc, pts_in, height=0.40, width=0.42, seed=7, station=0.38, mat_body="ParterreBoxwoodDE", is_world=False, step=0.48):
    """Crisp continuous low clipped boxwood broderie ribbon: tiled solid core + dense overlapping leafy alpha-MASK cards."""
    rng = random.Random(int(seed))
    # Convert (s,t) polyline to world XZ points unless already world coords
    if is_world:
        pts_wxz = list(pts_in)
    else:
        pts_wxz = [PAR(float(s), float(t)) for (s, t) in pts_in]
    # Resample at fine spacing for continuous box hedge profile
    samples = []
    for i in range(len(pts_wxz) - 1):
        x0, z0 = pts_wxz[i]
        x1, z1 = pts_wxz[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        if seg < 0.05:
            continue
        n = max(1, int(math.ceil(seg / step)))
        for k in range(n + (1 if i == len(pts_wxz) - 2 else 0)):
            fr = k / float(n)
            samples.append((x0 + (x1 - x0) * fr, z0 + (z1 - z0) * fr, (x1 - x0) / seg, (z1 - z0) / seg))
    if len(samples) < 2:
        return
    hw = width * 0.44
    h = float(height)
    # 1) Continuous tiled green boxwood core strip (strongly textured boxwood foliage, zero gaps)
    prev_pair = None
    for idx, (wx, wz, tx, tz) in enumerate(samples):
        gy = sc.ground_y(wx, wz)
        if sc.is_asphalt(wx, wz):
            prev_pair = None
            continue
        nx, nz = -tz, tx
        hh = h * (0.94 + 0.10 * math.sin(idx * 0.7 + seed))
        y0 = gy - 0.08
        y1 = gy + hh
        # Box cross-section corners: left-bot, right-bot, right-top, left-top
        bl = (wx + nx * hw, y0, wz + nz * hw)
        br = (wx - nx * hw, y0, wz - nz * hw)
        tr = (wx - nx * hw * 0.86, y1, wz - nz * hw * 0.86)
        tl = (wx + nx * hw * 0.86, y1, wz + nz * hw * 0.86)
        cur = (bl, br, tr, tl, tx, tz)
        if prev_pair is not None:
            pbl, pbr, ptr, ptl, ptx, ptz = prev_pair
            # Left side strip (bl -> tl), right side strip (br -> tr), top strip (tl -> tr)
            for (a0, b0, a1, b1, out_w) in (
                (pbl, ptl, bl, tl, (nx, 0.0, nz)),
                (pbr, ptr, br, tr, (-nx, 0.0, -nz)),
                (ptl, ptr, tl, tr, (0.0, 1.0, 0.0)),
            ):
                wpts = [a0, a1, b1, b0]
                lpts = [sc.to_local(*p) for p in wpts]
                # Enforce winding toward out_w
                e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
                e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1], lpts[2][2] - lpts[0][2])
                nx_, ny_, nz_ = e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]
                want_l = _dir_local(out_w[0], out_w[1], out_w[2])
                if nx_ * want_l[0] + ny_ * want_l[1] + nz_ * want_l[2] < 0.0:
                    wpts = [wpts[0], wpts[3], wpts[2], wpts[1]]
                    lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
                # Continuous world-space UVs (1 UV unit = 1.4 m boxwood foliage tapestry)
                uvs = [(p[0] / 1.4, (p[2] + p[1] * 0.8) / 1.4) for p in wpts]
                idxs = [sc.mesh.add_vert(*p) for p in lpts]
                sc.mesh.add_face(idxs, mat_body, uvs=uvs, smooth=False)
        prev_pair = cur
        # 2) Dense overlapping crossed leafy alpha-MASK cards for crisp organic botanical silhouette
        if idx % 2 == 0:
            yc = gy + hh * 0.48
            c_loc = sc.to_local(wx, yc, wz)
            hv = hh * 0.62
            hw_c = width * 0.46
            # Along tangent
            sc.add_foliage_card(c_loc, (tx, -tz, 0.0), (0.0, 0.0, 1.0), hw_c * 0.98, hv, mat_name="BotanicalLeafMaskDE")
            # Across normal
            sc.add_foliage_card(c_loc, (nx, -nz, 0.0), (0.0, 0.0, 1.0), hw_c * 0.90, hv, mat_name="BotanicalLeafMaskDE" if idx % 4 else "BotanicalLeafDarkDE")
            # Angled diagonal leaf card for lush braided top
            if idx % 4 == 0:
                ca, sa = math.cos(0.77 + idx * 0.35), math.sin(0.77 + idx * 0.35)
                sc.add_foliage_card(c_loc, (ca, -sa, 0.0), (0.0, 0.0, 1.0), hw_c * 0.85, hv * 1.04, mat_name="BotanicalLeafMaskDE")


st_is_parterre = True


def add_foliage_line(sc, pts_wxz, height=0.55, width=0.55, seed=7, station=0.55,
                     min_y=None, top_every=2, card_scale=0.42):
    """Cheap organic alpha-MASK boxwood border: 2 crossed vertical foliage cards per station."""
    rng = random.Random(int(seed))
    samples = []
    for i in range(len(pts_wxz) - 1):
        x0, z0 = pts_wxz[i]
        x1, z1 = pts_wxz[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        if seg < 0.05:
            continue
        n = max(1, int(math.ceil(seg / station)))
        for k in range(n + (1 if i == len(pts_wxz) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, (x1 - x0) / seg, (z1 - z0) / seg))
    for idx, (wx, wz, tx, tz) in enumerate(samples):
        if sc.is_asphalt(wx, wz):
            continue
        gy = sc.ground_y(wx, wz)
        if min_y is not None and gy < min_y:
            continue
        h = height * rng.uniform(0.90, 1.10)
        w = width * rng.uniform(0.88, 1.12)
        nx, nz = -tz, tx
        mat_v = "BotanicalLeafMaskDE" if (idx % 3 != 0) else "BotanicalLeafDarkDE"
        yc = gy + h * 0.47
        c_loc = sc.to_local(wx, yc, wz)
        hv = h * 0.58
        # card A along tangent: world dir (tx,0,tz) -> local (tx, -tz, 0)
        uA = (tx, -tz, 0.0)
        vA = (0.0, 0.0, 1.0)
        sc.add_foliage_card(c_loc, uA, vA, w * 0.62, hv, mat_name=mat_v)
        # card B along normal (crossed)
        uB = (nx, -nz, 0.0)
        sc.add_foliage_card(c_loc, uB, vA, w * 0.58, hv, mat_name=mat_v)
        # horizontal crown card for full top coverage
        if idx % top_every == 0:
            c_top = sc.to_local(wx, gy + h + 0.05, wz)
            ang = rng.uniform(0.0, math.pi)
            ux_, uz_ = math.cos(ang), math.sin(ang)
            sc.add_foliage_card(c_top, (ux_, -uz_, 0.0), (-uz_, -ux_, 0.0), w * 0.62, w * 0.62, mat_name="BotanicalLeafMaskDE")


def add_reed_clump(sc, wx, wz, rng, mat_choice=0):
    gy = sc.ground_y(wx, wz)
    h = rng.uniform(1.25, 2.05)
    w = rng.uniform(0.055, 0.09)
    rm = ("ReedBladeDE", "ReedDarkDE", "ReedBladeDE")[mat_choice % 3]
    yaw = rng.uniform(0.0, math.pi)
    for d_ang in (0.0, math.pi * 0.5):
        ca, sa = math.cos(yaw + d_ang), math.sin(yaw + d_ang)
        dx_, dz_ = ca * w, sa * w
        qpts = [
            (wx - dx_, gy - 0.55, wz - dz_),
            (wx + dx_, gy - 0.55, wz + dz_),
            (wx + dx_ * 0.62, gy + h, wz + dz_ * 0.62),
            (wx - dx_ * 0.62, gy + h, wz - dz_ * 0.62),
        ]
        quad_facing(sc, qpts, rm, out_w=(-sa, 0.0, ca))
    if mat_choice % 5 == 0:
        lx, ly, lz = loc(sc, wx, gy + h * 0.66, wz)
        sc.mesh.add_cylinder_world(lx, ly, lz, lz + h * 0.26, 0.062, "CattailBrownDE", segs=5, cap_top=True)


# ---------------------------------------------------------------------------
# Shared LoD2 facade enrichment (cornices, chimneys, roof plant)
# ---------------------------------------------------------------------------
def enrich_facade(sc, bh, idx, roof_type="flat", dormers=0, chimneys=2):
    if bh is None:
        return
    eave = float(bh.eave_y)
    rh = float(getattr(bh, "roof_h", 1.2) or 1.2)
    # Cornice band around all edges
    for i in range(int(bh.n_edges)):
        fr = bh.faces.get(str(i))
        if fr is None:
            continue
        L = float(fr["L"])
        if L < 2.5:
            continue
        emit_face_box(sc, fr, 0.0, L, -0.06, 0.30, eave - 0.26, eave + 0.16, "SandstoneTrimDE")
    # Roof chimneys along long axis
    if chimneys > 0:
        fp = bh.footprint
        cx = float(fp[:, 0].mean())
        cz = float(fp[:, 1].mean())
        # approximate longest edge direction
        best_L = 0.0
        bdir = (1.0, 0.0)
        for i in range(int(bh.n_edges)):
            p0 = fp[i]
            p1 = fp[(i + 1) % int(bh.n_edges)]
            L = math.hypot(float(p1[0]) - float(p0[0]), float(p1[1]) - float(p0[1]))
            if L > best_L:
                best_L = L
                bdir = ((float(p1[0]) - float(p0[0])) / L, (float(p1[1]) - float(p0[1])) / L)
        for k in range(chimneys):
            frac = (-0.30 + 0.60 * k / max(1, chimneys - 1)) if chimneys > 1 else 0.0
            px = cx + bdir[0] * best_L * frac
            pz = cz + bdir[1] * best_L * frac
            y_bot = eave + max(0.15, rh * 0.18)
            y_top = eave + rh + 1.05 + 0.22 * (k % 2)
            add_box_world_xz(sc, px - 0.36, pz - 0.36, px + 0.36, pz + 0.36, y_bot, y_top, "ChimneyBrickDE")
            add_box_world_xz(sc, px - 0.46, pz - 0.46, px + 0.46, pz + 0.46, y_top, y_top + 0.15, "SandstoneTrimDE")
    # Flat-roof parapet + rooftop plant boxes
    if roof_type == "flat":
        cx = float(bh.footprint[:, 0].mean())
        cz = float(bh.footprint[:, 1].mean())
        y_roof = eave
        add_box_world_xz(sc, cx - 1.5, cz - 1.0, cx + 0.3, cz + 0.8, y_roof, y_roof + 1.05, "GalvSteelDE")
        add_box_world_xz(sc, cx + 0.9, cz - 0.4, cx + 2.0, cz + 0.7, y_roof, y_roof + 0.65, "StepConcreteDE")
    # Dormers on the two longest edges
    if dormers > 0:
        edges = []
        for i in range(int(bh.n_edges)):
            fr = bh.faces.get(str(i))
            if fr is not None:
                edges.append((float(fr["L"]), i, fr))
        edges.sort(reverse=True)
        for _, i, fr in edges[:2]:
            L = float(fr["L"])
            if L < 6.0:
                continue
            nd = dormers if id not in () else dormers
            for k in range(nd):
                uc = L * (0.22 + 0.56 * k / max(1, nd - 1)) if nd > 1 else L * 0.5
                yb = eave + 0.28
                yt = eave + min(rh * 0.72, 1.55)
                emit_face_box(sc, fr, uc - 0.62, uc + 0.62, -0.10, 0.72, yb, yt, "roof_slate_de")
                emit_face_box(sc, fr, uc - 0.72, uc + 0.72, 0.02, 0.82, yt, yt + 0.12, "SandstoneTrimDE")
                # window pane
                quad_facing(sc, [
                    (fr["p0"][0] + fr["ux"] * (uc - 0.40) + fr["nx"] * 0.735, yb + 0.25, fr["p0"][1] + fr["uz"] * (uc - 0.40) + fr["nz"] * 0.735),
                    (fr["p0"][0] + fr["ux"] * (uc + 0.40) + fr["nx"] * 0.735, yb + 0.25, fr["p0"][1] + fr["uz"] * (uc + 0.40) + fr["nz"] * 0.735),
                    (fr["p0"][0] + fr["ux"] * (uc + 0.40) + fr["nx"] * 0.735, yt - 0.18, fr["p0"][1] + fr["uz"] * (uc + 0.40) + fr["nz"] * 0.735),
                    (fr["p0"][0] + fr["ux"] * (uc - 0.40) + fr["nx"] * 0.735, yt - 0.18, fr["p0"][1] + fr["uz"] * (uc - 0.40) + fr["nz"] * 0.735),
                ], "DarkWindowDE", out_w=(fr["nx"], 0.0, fr["nz"]))


# ---------------------------------------------------------------------------
# Cycle 4 streetscape / park furniture helpers (small standalone props)
# ---------------------------------------------------------------------------
def add_bike_rack_row(sc, cx, cz, yaw_deg, n=4, spacing=0.72):
    """Classic German inverted-U galvanized hoop bike stand row (n hoops)."""
    gy0 = sc.ground_y(cx, cz)
    a = math.radians(yaw_deg)
    ux_, uz_ = math.cos(a), math.sin(a)
    vx_, vz_ = -uz_, ux_
    for k in range(n):
        off = (k - (n - 1) * 0.5) * spacing
        bx = cx + ux_ * off
        bz = cz + uz_ * off
        gy = sc.ground_y(bx, bz)
        # two legs + top bar (galvanized tube approximated by slim beams)
        for sgn in (-1.0, 1.0):
            px = bx + vx_ * 0.30 * sgn
            pz = bz + vz_ * 0.30 * sgn
            add_box_world_xz(sc, px - 0.028, pz - 0.028, px + 0.028, pz + 0.028, gy - 0.25, gy + 0.82, "GalvSteelDE")
        pA = (bx - vx_ * 0.30, gy + 0.82, bz - vz_ * 0.30)
        pB = (bx + vx_ * 0.30, gy + 0.82, bz + vz_ * 0.30)
        add_beam(sc, pA, pB, 0.056, 0.056, "GalvSteelDE")
        # small concrete ground plate under hoop
        add_box_world_xz(sc, bx - vx_ * 0.38 - ux_ * 0.10, bz - vz_ * 0.38 - uz_ * 0.10,
                         bx + vx_ * 0.38 + ux_ * 0.10, bz + vz_ * 0.38 + uz_ * 0.10,
                         gy - 0.22, gy + 0.025, "StepConcreteDE")


def add_wayfinding_sign(sc, wx, wz, main_text="KARLSAUE", bg_rgb=(26, 82, 54), blades=None, post_h=2.85):
    """German park wayfinding steb-pole with directional text blades and small header plate."""
    gy = sc.ground_y(wx, wz)
    # slim graphite post on small footing
    add_box_world_xz(sc, wx - 0.035, wz - 0.035, wx + 0.035, wz + 0.035, gy - 0.3, gy + post_h, "DarkMetalFrameDE")
    add_box_world_xz(sc, wx - 0.11, wz - 0.11, wx + 0.11, wz + 0.11, gy - 0.35, gy + 0.06, "StepConcreteDE")
    # top header cap
    add_box_world_xz(sc, wx - 0.07, wz - 0.07, wx + 0.07, wz + 0.07, gy + post_h, gy + post_h + 0.07, "DarkMetalFrameDE")
    # optional stacked directional blades
    if blades is None:
        blades = [(main_text, 45.0, bg_rgb)]
    yb = gy + post_h - 0.20
    for (txt, yaw_tip, bgc) in blades:
        tex = sc.mat_bank.make_shop_sign_tex(txt, bg_rgb=bgc, fg_rgb=(246, 242, 228))
        ar = math.radians(yaw_tip)
        dx, dz = math.cos(ar), math.sin(ar)   # blade tip direction (world XZ)
        # blade is a thin horizontal panel: right vector along tip direction, normal horizontal perp
        rx, rz = dx, dz
        nx, nz = -dz, dx
        # attach start 0.06 m from post so panel extends 1.55 m toward tip
        c_w = (wx + dx * (0.08 + 0.755), yb, wz + dz * (0.08 + 0.755))
        add_upright_sign(sc, c_w, (nx, 0.0, nz), 1.50, 0.24, tex)
        # thin backing rail under blade
        p0 = (wx + dx * 0.08, yb - 0.145, wz + dz * 0.08)
        p1 = (wx + dx * 1.58, yb - 0.145, wz + dz * 1.58)
        add_beam(sc, p0, p1, 0.045, 0.035, "DarkMetalFrameDE")
        yb -= 0.34
    return gy


def add_litfass_saeule(sc, wx, wz, poster_mats=("PosterCreamDE", "PosterRedDE", "PosterTealDE")):
    """Historic German Litfass advertising column (green cast-iron kiosk with poster panels)."""
    gy = sc.ground_y(wx, wz)
    R = 0.62
    lx, ly, lz = loc(sc, wx, gy - 0.35, wz)
    # stepped octagonal-ish concrete/iron plinth
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.52, R + 0.22, "StepConcreteDE", segs=16, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.52, lz + 0.72, R + 0.10, "LitfassGreenDE", segs=16, cap_top=True)
    # main round kiosk body
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.72, lz + 3.05, R, "LitfassGreenDE", segs=16, cap_top=False)
    # upper cornice rings + domed roof cap + finial
    sc.mesh.add_cylinder_world(lx, ly, lz + 3.05, lz + 3.22, R + 0.14, "LitfassGreenDE", segs=16, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 3.22, lz + 3.42, R * 0.78, "roof_metal_de", segs=16, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 3.42, lz + 3.62, R * 0.32, "roof_metal_de", segs=12, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 3.62, lz + 3.92, 0.05, "LitfassGreenDE", segs=8, cap_top=True)
    # 3 curved poster panels slightly proud of the green body between lower and upper trim bands
    for k in range(3):
        a0 = 2.0 * math.pi * k / 3.0 + 0.35
        a1 = a0 + 0.92
        am = 0.5 * (a0 + a1)
        rp = R + 0.035
        nseg = 3
        mat_p = poster_mats[k % len(poster_mats)]
        for j in range(nseg):
            b0 = a0 + (a1 - a0) * j / nseg
            b1 = a0 + (a1 - a0) * (j + 1) / nseg
            p_lo0 = (wx + rp * math.cos(b0), gy + 1.02, wz + rp * math.sin(b0))
            p_lo1 = (wx + rp * math.cos(b1), gy + 1.02, wz + rp * math.sin(b1))
            p_hi1 = (wx + rp * math.cos(b1), gy + 2.88, wz + rp * math.sin(b1))
            p_hi0 = (wx + rp * math.cos(b0), gy + 2.88, wz + rp * math.sin(b0))
            bm = 0.5 * (b0 + b1)
            quad_facing(sc, [p_lo0, p_lo1, p_hi1, p_hi0], mat_p, out_w=(math.cos(bm), 0.0, math.sin(bm)))
        # slim green divider strip between posters
        ad = a1 + 0.12
        add_box_world_xz(sc, wx + (R - 0.03) * math.cos(ad) - 0.05, wz + (R - 0.03) * math.sin(ad) - 0.05,
                         wx + (R + 0.05) * math.cos(ad) + 0.05, wz + (R + 0.05) * math.sin(ad) + 0.05,
                         gy + 0.74, gy + 3.05, "LitfassGreenDE")
    return gy


def add_compact_park_bench(sc, pos_xz, yaw=0.0, base_y=None, length=1.8, with_armrests=False):
    """Cycle 5: budget-efficient German park bench matching furniture_de yaw convention.
    Galvanized steel side frames + warm timber slats + solid concrete pads (~470 verts vs ~1330)."""
    furniture_de._bind_furniture_materials(sc)
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if base_y is None:
        base_y = sc.ground_y(wx, wz)
    ox, oy, oz = sc.to_local(wx, float(base_y), wz)
    rad = math.radians(float(yaw))
    ca, sa = math.cos(rad), math.sin(rad)

    def TP(x, y, z):
        return (ox + x * ca - y * sa, oy + x * sa + y * ca, oz + z)

    def add_local_quad_out(pts, mat, out_local, uv_scale=1.2):
        p0, p1, p2, p3 = [tuple(map(float, q)) for q in pts]
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * out_local[0] + ny * out_local[1] + nz * out_local[2] < 0.0:
            p0, p1, p2, p3 = p0, p3, p2, p1
        lu = math.hypot(p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]) * uv_scale
        lv = math.hypot(p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2]) * uv_scale
        idxs = [sc.mesh.add_vert(*TP(*p)) for p in (p0, p1, p2, p3)]
        sc.mesh.add_face(idxs, mat, uvs=((0.0, 0.0), (lu, 0.0), (lu, lv), (0.0, lv)), smooth=False)

    def lbox(x0, x1, y0, y1, z0, z1, mat, uv_scale=1.2, skip_bottom=True):
        if x1 < x0: x0, x1 = x1, x0
        if y1 < y0: y0, y1 = y1, y0
        if z1 < z0: z0, z1 = z1, z0
        add_local_quad_out(((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), mat, (0.0, 0.0, 1.0), uv_scale)
        add_local_quad_out(((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)), mat, (0.0, 1.0, 0.0), uv_scale)
        add_local_quad_out(((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)), mat, (0.0, -1.0, 0.0), uv_scale)
        add_local_quad_out(((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)), mat, (1.0, 0.0, 0.0), uv_scale)
        add_local_quad_out(((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)), mat, (-1.0, 0.0, 0.0), uv_scale)
        if not skip_bottom:
            add_local_quad_out(((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)), mat, (0.0, 0.0, -1.0), uv_scale)

    def lslant(x0, x1, y_a, z_a, y_b, z_b, thick, mat, uv_scale=1.2):
        dy, dz = y_b - y_a, z_b - z_a
        ln = math.hypot(dy, dz) or 1.0
        sy, sz = dy / ln, dz / ln
        ny, nz = -sz, sy
        ht = thick * 0.5
        c0 = (y_a - ny * ht, z_a - nz * ht)
        c1 = (y_a + ny * ht, z_a + nz * ht)
        c2 = (y_b + ny * ht, z_b + nz * ht)
        c3 = (y_b - ny * ht, z_b - nz * ht)
        for (ea, eb, out_l) in ((c0, c1, (0.0, -sy, -sz)), (c1, c2, (0.0, ny, nz)), (c2, c3, (0.0, sy, sz)), (c3, c0, (0.0, -ny, -nz))):
            add_local_quad_out(((x0, ea[0], ea[1]), (x1, ea[0], ea[1]), (x1, eb[0], eb[1]), (x0, eb[0], eb[1])), mat, out_l, uv_scale=uv_scale)

    L = float(length)
    hl = L * 0.5
    frame_xs = (-hl + 0.24, hl - 0.24)
    seat_z = 0.455
    # 2 solid concrete ground pads (one per steel end frame)
    for fx in frame_xs:
        lbox(fx - 0.13, fx + 0.13, -0.27, 0.27, -0.04, 0.055, "BenchFootConcreteDE", uv_scale=1.4, skip_bottom=True)
    # steel end frames: 2 square legs + seat rail + armrest + arm post + slanted back upright
    for fx in frame_xs:
        lbox(fx - 0.024, fx + 0.024, -0.222, -0.174, 0.05, seat_z - 0.01, "GalvSteelDE", uv_scale=1.4)
        lbox(fx - 0.024, fx + 0.024, 0.174, 0.222, 0.05, seat_z - 0.01, "GalvSteelDE", uv_scale=1.4)
        lbox(fx - 0.022, fx + 0.022, -0.24, 0.26, seat_z - 0.05, seat_z - 0.008, "GalvSteelDE", uv_scale=1.4)
        lbox(fx - 0.025, fx + 0.025, -0.25, 0.235, 0.615, 0.655, "GalvSteelDE", uv_scale=1.4)
        lbox(fx - 0.020, fx + 0.020, 0.175, 0.215, seat_z - 0.008, 0.618, "GalvSteelDE", uv_scale=1.4)
        lslant(fx - 0.021, fx + 0.021, -0.198, seat_z - 0.03, -0.305, 0.885, 0.042, "GalvSteelDE", uv_scale=1.4)
    # 2 steel under-seat stretchers along X
    for sy_ in (-0.198, 0.198):
        lbox(frame_xs[0], frame_xs[1], sy_ - 0.022, sy_ + 0.022, seat_z - 0.075, seat_z - 0.035, "GalvSteelDE", uv_scale=1.4)
    # 5 warm timber seat slats + 4 slanted timber backrest slats
    for i in range(5):
        y0 = -0.215 + i * 0.0955
        lbox(-hl, hl, y0, y0 + 0.084, seat_z, seat_z + 0.034, "FurnDE_Timber", uv_scale=0.75)
    for k in range(4):
        # positions along slanted back upright line from (-0.198, 0.425) to (-0.305, 0.885)
        f0 = 0.23 + k * 0.215
        f1 = f0 + 0.115
        y_a = -0.198 + (-0.305 + 0.198) * f0 + 0.028
        z_a = 0.425 + (0.885 - 0.425) * f0
        y_b = -0.198 + (-0.305 + 0.198) * f1 + 0.028
        z_b = 0.425 + (0.885 - 0.425) * f1
        # emit as slanted quad prism along X (thickness 0.022 normal to slope)
        dyb, dzb = y_b - y_a, z_b - z_a
        ln = math.hypot(dyb, dzb) or 1.0
        nyb, nzb = -dzb / ln, dyb / ln
        ht = 0.012
        ca_ = (y_a - nyb * ht, z_a - nzb * ht)
        cb_ = (y_a + nyb * ht, z_a + nzb * ht)
        cc_ = (y_b + nyb * ht, z_b + nzb * ht)
        cd_ = (y_b - nyb * ht, z_b - nzb * ht)
        for (ea, eb, out_l) in ((ca_, cb_, (0.0, dyb / ln, dzb / ln)), (cb_, cc_, (0.0, nyb, nzb)), (cc_, cd_, (0.0, -dyb / ln, -dzb / ln)), (cd_, ca_, (0.0, -nyb, -nzb))):
            add_local_quad_out(((-hl, ea[0], ea[1]), (hl, ea[0], ea[1]), (hl, eb[0], eb[1]), (-hl, eb[0], eb[1])), "FurnDE_Timber", out_l, uv_scale=0.75)
    # Cycle 9: optional tubular steel armrests on each end frame (top bar + front & rear posts)
    if with_armrests:
        for fx in frame_xs:
            # armrest top bar (along Y seat depth)
            lbox(fx - 0.021, fx + 0.021, -0.255, 0.235, 0.648, 0.680, "GalvSteelDE", uv_scale=1.4)
            # front arm post + curved front lip
            lbox(fx - 0.018, fx + 0.018, 0.197, 0.233, seat_z - 0.01, 0.658, "GalvSteelDE", uv_scale=1.4)
            lbox(fx - 0.018, fx + 0.018, 0.197, 0.255, 0.612, 0.648, "GalvSteelDE", uv_scale=1.4)
            # rear arm support to slanted back upright
            lslant(fx - 0.018, fx + 0.018, -0.222, 0.560, -0.244, 0.650, 0.034, "GalvSteelDE", uv_scale=1.4)
    if hasattr(sc, "register_collision_box"):
        try:
            sc.register_collision_box(f"{getattr(sc, 'name', 'ks009')}_bench_{len(getattr(sc, 'collision_boxes', [])) + 1:02d}",
                                      "german_park_bench", wx, wz, L, 0.62, float(yaw), float(base_y), 0.94)
        except Exception:
            pass


def add_compact_hex_planter(sc, pos_xz, yaw=0.0, base_y=None, radius=0.55, height=0.62, seed=440):
    """Cycle 5: lightweight precast hexagonal concrete planter (solid mats + existing leaf card, ~90 verts)."""
    furniture_de._bind_furniture_materials(sc)
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if base_y is None:
        base_y = sc.ground_y(wx, wz)
    ox, oy, oz = sc.to_local(wx, float(base_y), wz)
    rad = math.radians(float(yaw))
    ca, sa = math.cos(rad), math.sin(rad)

    def TP(x, y, z):
        return (ox + x * ca - y * sa, oy + x * sa + y * ca, oz + z)

    def add_lq(pts, mat, out_l, uv_scale=1.2):
        p0, p1, p2, p3 = [tuple(map(float, q)) for q in pts]
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * out_l[0] + ny * out_l[1] + nz * out_l[2] < 0.0:
            p0, p1, p2, p3 = p0, p3, p2, p1
        lu = math.hypot(p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]) * uv_scale
        lv = math.hypot(p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2]) * uv_scale
        idxs = [sc.mesh.add_vert(*TP(*p)) for p in (p0, p1, p2, p3)]
        sc.mesh.add_face(idxs, mat, uvs=((0.0, 0.0), (lu, 0.0), (lu, lv), (0.0, lv)), smooth=False)

    rng = random.Random(int(seed) * 17 + 3)
    R, H = float(radius), float(height)
    r_top, r_bot = R, R * 0.78
    r_in = R * 0.80
    angs = [2.0 * math.pi * k / 6.0 + 0.26 for k in range(6)]
    for k in range(6):
        a0, a1 = angs[k], angs[(k + 1) % 6]
        am = 0.5 * (a0 + a1)
        add_lq(((r_bot * math.cos(a0), r_bot * math.sin(a0), 0.0),
                (r_bot * math.cos(a1), r_bot * math.sin(a1), 0.0),
                (r_top * math.cos(a1), r_top * math.sin(a1), H),
                (r_top * math.cos(a0), r_top * math.sin(a0), H)),
               "PlanterConcreteDE", (math.cos(am), math.sin(am), 0.10), uv_scale=1.2)
        add_lq(((r_top * math.cos(a0), r_top * math.sin(a0), H),
                (r_top * math.cos(a1), r_top * math.sin(a1), H),
                (r_in * math.cos(a1), r_in * math.sin(a1), H),
                (r_in * math.cos(a0), r_in * math.sin(a0), H)),
               "PlanterConcreteDE", (0.0, 0.0, 1.0), uv_scale=1.2)
    zs = H - 0.055
    ctr = sc.mesh.add_vert(*TP(0.0, 0.0, zs))
    for k in range(6):
        a0, a1 = angs[k], angs[(k + 1) % 6]
        v0 = sc.mesh.add_vert(*TP(r_in * math.cos(a0), r_in * math.sin(a0), zs))
        v1 = sc.mesh.add_vert(*TP(r_in * math.cos(a1), r_in * math.sin(a1), zs))
        sc.mesh.add_face([ctr, v0, v1], "PlanterSoilDE", uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)
    c_loc = sc.to_local(wx, base_y + H + 0.16, wz)
    a_c = rng.uniform(0.0, math.pi)
    cx_, cz_ = math.cos(a_c), math.sin(a_c)
    sc.add_foliage_card(c_loc, (cx_, -cz_, 0.0), (0.0, 0.0, 1.0), R * 0.62, 0.28, mat_name="BotanicalLeafMaskDE")
    sc.add_foliage_card(c_loc, (-cz_, -cx_, 0.0), (0.0, 0.0, 1.0), R * 0.56, 0.26, mat_name="BotanicalLeafMaskDE")
    lx, ly, lz = loc(sc, wx, base_y + H + 0.04, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.16, R * 0.34, "BedFlowerGoldDE" if int(seed) % 2 else "BedFlowerRedDE", segs=5, cap_top=True)
    if hasattr(sc, "register_collision_box"):
        try:
            sc.register_collision_box(f"{getattr(sc, 'name', 'ks009')}_planter_{len(getattr(sc, 'collision_boxes', [])) + 1:02d}",
                                      "hex_planter", wx, wz, R * 2.0, R * 2.0, float(yaw), float(base_y), H + 0.35)
        except Exception:
            pass


_BED_LABELS = [
    ("SALVIA SPLENDENS", (26, 62, 38)),
    ("TAGETES PATULA", (58, 48, 20)),
    ("BEGONIA SEMPERFLORENS", (44, 30, 58)),
    ("PELARGONIUM ZONALE", (62, 28, 28)),
    ("LAVANDULA ANGUSTIFOLIA", (32, 50, 70)),
    ("CANNA INDICA", (52, 56, 22)),
]


def add_botanical_label_stake(sc, wx, wz, face_xz, text, bg_rgb=(30, 58, 38), gy_override=None):
    """Cycle 5: small botanical/planter label stake with crisp printed plant-name plaque."""
    if sc.is_asphalt(wx, wz):
        return
    gy = float(gy_override) if gy_override is not None else sc.ground_y(wx, wz)
    add_box_world_xz(sc, wx - 0.024, wz - 0.024, wx + 0.024, wz + 0.024, gy - 0.25, gy + 0.43, "DarkMetalFrameDE")
    add_box_world_xz(sc, wx - 0.07, wz - 0.07, wx + 0.07, wz + 0.07, gy - 0.15, gy + 0.045, "StepConcreteDE")
    tex = sc.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=(244, 238, 216))
    fx_, fz_ = float(face_xz[0]), float(face_xz[1])
    fl = math.hypot(fx_, fz_) or 1.0
    add_upright_sign(sc, (wx, gy + 0.405, wz), (fx_ / fl, 0.0, fz_ / fl), 0.44, 0.088, tex)


def add_oriented_plaque(sc, cx, cz, ang_deg, s_center, q_center, y_center, width, height, face_dir_xz, text, bg_rgb=(58, 42, 20), fg_rgb=(242, 218, 152)):
    """Cycle 5: crisp engraved-text plaque placed at a point in an oriented (s,q) frame."""
    a = math.radians(float(ang_deg))
    ux_, uz_ = math.cos(a), math.sin(a)
    vx_, vz_ = -uz_, ux_
    px = cx + s_center * ux_ + q_center * vx_
    pz = cz + s_center * uz_ + q_center * vz_
    tex = sc.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
    add_upright_sign(sc, (px, y_center, pz), (face_dir_xz[0], 0.0, face_dir_xz[1]), width, height, tex)


def add_raised_bed(sc, wx, wz, yaw_deg=135.0, length=2.7, width=1.42, seed=1, flower_mat="BedFlowerRedDE", rim_h=0.34, label=True):
    """Low sandstone kerbed raised planting bed with soil fill, alpha-MASK shrubs and flower domes."""
    rng = random.Random(int(seed) * 131 + 7)
    a = math.radians(yaw_deg)
    ux_, uz_ = math.cos(a), math.sin(a)
    vx_, vz_ = -uz_, ux_
    hl, hw = length * 0.5, width * 0.5
    corner_pts = [(wx + sx * hl * ux_ + sz * hw * vx_, wz + sx * hl * uz_ + sz * hw * vz_) for sx in (-1, 1) for sz in (-1, 1)]
    if any(sc.is_asphalt(x, z) for x, z in corner_pts):
        return False
    gys = [sc.ground_y(x, z) for x, z in corner_pts]
    gy_min, gy_max = min(gys), max(gys)
    y_base = gy_min - 0.45
    # outer sandstone rim walls (4 thin oriented prism boxes, top = local ground + rim_h)
    rim_t = 0.17
    y_top = gy_max + rim_h
    # long sides
    for sgn in (-1.0, 1.0):
        qc = sgn * (hw - rim_t * 0.5)
        add_oriented_box(sc, wx, wz, yaw_deg, -hl, hl, qc - rim_t * 0.5, qc + rim_t * 0.5, y_base, y_top, "SandstoneTrimDE", skip_bottom=True)
    # short ends
    for sgn in (-1.0, 1.0):
        sc_c = sgn * (hl - rim_t * 0.5)
        add_oriented_box(sc, wx, wz, yaw_deg, sc_c - rim_t * 0.5, sc_c + rim_t * 0.5, -hw + rim_t, hw - rim_t, y_base, y_top, "SandstoneTrimDE", skip_bottom=True)
    # dark soil fill inset (draped 2x1 quads)
    soil_pts = [
        (wx - (hl - rim_t) * ux_ - (hw - rim_t) * vx_, wz - (hl - rim_t) * uz_ - (hw - rim_t) * vz_),
        (wx + (hl - rim_t) * ux_ - (hw - rim_t) * vx_, wz + (hl - rim_t) * uz_ - (hw - rim_t) * vz_),
        (wx + (hl - rim_t) * ux_ + (hw - rim_t) * vx_, wz + (hl - rim_t) * uz_ + (hw - rim_t) * vz_),
        (wx - (hl - rim_t) * ux_ + (hw - rim_t) * vx_, wz - (hl - rim_t) * uz_ + (hw - rim_t) * vz_),
    ]
    y_soil = gy_max + rim_h - 0.09
    quad_facing(sc, [(x, y_soil, z) for x, z in soil_pts], "PlanterSoilDE", force_up=True)
    # raised mounded shrub foliage (alpha MASK cards)
    n_cards = 7
    for k in range(n_cards):
        t = (k + 0.5) / n_cards
        su = (-hl + 0.42) + (2 * hl - 0.84) * t + rng.uniform(-0.10, 0.10)
        sv = rng.uniform(-hw * 0.36, hw * 0.36)
        px = wx + su * ux_ + sv * vx_
        pz = wz + su * uz_ + sv * vz_
        hh = rng.uniform(0.42, 0.62)
        hw_c = rng.uniform(0.30, 0.40)
        c_loc = sc.to_local(px, y_soil + hh * 0.42, pz)
        ang_c = rng.uniform(0.0, math.pi)
        cx_, cz_ = math.cos(ang_c), math.sin(ang_c)
        mat_v = "BotanicalLeafMaskDE" if k % 3 else "BotanicalLeafDarkDE"
        sc.add_foliage_card(c_loc, (cx_, -cz_, 0.0), (0.0, 0.0, 1.0), hw_c, hh * 0.62, mat_name=mat_v)
        sc.add_foliage_card(c_loc, (-cz_, -cx_, 0.0), (0.0, 0.0, 1.0), hw_c * 0.9, hh * 0.58, mat_name=mat_v)
    # small flower dome clumps on top of soil
    for k in range(4):
        su = rng.uniform(-hl + 0.5, hl - 0.5)
        sv = rng.uniform(-hw + 0.32, hw - 0.32)
        px = wx + su * ux_ + sv * vx_
        pz = wz + su * uz_ + sv * vz_
        lx, ly, lz = loc(sc, px, y_soil - 0.02, pz)
        fm = flower_mat if k % 2 == 0 else ("BedFlowerGoldDE" if flower_mat != "BedFlowerGoldDE" else "BedFlowerRedDE")
        sc.mesh.add_cylinder_world(lx, ly, lz, lz + rng.uniform(0.10, 0.17), rng.uniform(0.14, 0.22), fm, segs=6, cap_top=True)
    # Cycle 5: small botanical/planter label stake at the short end of the raised bed
    if label:
        ltxt, lbg = _BED_LABELS[(int(seed) - 1) % len(_BED_LABELS)]
        lx_b = wx + (hl + 0.24) * ux_ - 0.18 * vx_
        lz_b = wz + (hl + 0.24) * uz_ - 0.18 * vz_
        add_botanical_label_stake(sc, lx_b, lz_b, (ux_, uz_), ltxt, lbg)
    return True


# ---------------------------------------------------------------------------
# Sub-block 1: Suedstadt West LoD2 blocks
# ---------------------------------------------------------------------------
def build_suedstadt_west(sc, gt):
    register_materials(sc)
    # Cycle 6: brick-building plinth uses solid concrete -> reclaims ~104 KiB redundant concrete_wall_006 maps
    _downgrade_pbr_to_solid(sc, "concrete_conc", (0.43, 0.43, 0.41), 0.86, 0.0, 0.15)
    added = 0
    handles = {}
    for idx, bld in enumerate(gt["buildings"]):
        if bld["cx"] < 6485.5 and bld["cz"] > -6520.5 and bld["cz"] < -6100.0:
            bh = kbk.add_lod2_building(sc, bld, gt["bbox"], idx=idx)
            if bh is not None:
                added += 1
                handles[idx] = (bh, bld)
    # Enrich key West buildings (Neue Galerie idx1, Bellevueschloesschen idx4, retail idx5,
    # towers idx3? idx8, idx13, etc.)
    special = {
        1: ("hip", 2, 3),
        4: ("mansard", 3, 2),
        3: ("flat", 0, 2),
        5: ("flat", 0, 1),
        8: ("flat", 0, 2),
        9: ("hip", 2, 2),
        12: ("flat", 1, 1),
        13: ("hip", 2, 2),
        15: ("gable", 1, 1),
    }
    for idx, (rt, nd, nc) in special.items():
        if idx in handles:
            bh, bld = handles[idx]
            enrich_facade(sc, bh, idx, roof_type=rt, dormers=nd, chimneys=nc)
    # Benches and bollards along plateau promenade
    for i, (bx, bz, yaw) in enumerate([
        (6350.5, -6361.0, 90.0), (6435.0, -6397.0, 135.0), (6418.0, -6326.0, 45.0),
        (6437.0, -6319.0, 45.0), (6362.0, -6266.0, 0.0), (6470.0, -6480.0, 20.0),
    ]):
        if not sc.is_asphalt(bx, bz):
            try:
                add_compact_park_bench(sc, (bx, bz), yaw=yaw, length=1.8)
            except Exception:
                pass
    # Street lamps along Neue Galerie / Schoene Aussicht upper plateau
    try:
        sc.add_lamp_row([(6380.0, -6340.0), (6460.0, -6300.0)], spacing=26.0, style="de_galv_led")
    except Exception:
        pass
    # Low stone edge posts along Schoene Aussicht viewpoint (off asphalt)
    for vx, vz in [(6440.0, -6272.0), (6452.0, -6288.0), (6464.0, -6304.0), (6360.0, -6376.0)]:
        if not sc.is_asphalt(vx, vz):
            gy = sc.ground_y(vx, vz)
            lx, ly, lz = loc(sc, vx, gy - 0.35, vz)
            sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.9, 0.14, "SandstoneTrimDE", segs=8, cap_top=True)

    # ---- Cycle 4: Suedstadt street-life accents (Litfass columns, Granitblock sculpture, bike racks, wayfinding, raised beds) ----
    # Classic German Litfass advertising columns (clear of buildings, asphalt & trees)
    for li, (lwx, lwz) in enumerate([(6448.0, -6383.0), (6402.0, -6360.0)]):
        if not sc.is_asphalt(lwx, lwz):
            gy_l = add_litfass_saeule(sc, lwx, lwz)
            sc.register_collision_box(f"ks009_litfass_{li}", "sign_column", lwx, lwz, 1.0, 1.0, 0.0, gy_l - 0.35, 3.6)
    # Granitblock open-air granite sculpture at real OSM location (6414.16, -6366.89): stacked rough granite monolith + bronze plaque
    g_wx, g_wz = 6414.16, -6366.89
    gy_g = sc.ground_y(g_wx, g_wz)
    add_box_world_xz(sc, g_wx - 1.45, g_wz - 1.45, g_wx + 1.45, g_wz + 1.45, gy_g - 0.35, gy_g + 0.10, "ParkGravelDE")
    lx_g, ly_g, lz_g = loc(sc, g_wx, gy_g, g_wz)
    sc.mesh.add_cylinder_world(lx_g, ly_g, lz_g - 0.3, lz_g + 0.95, 0.86, "granite_de", segs=7, cap_top=True)
    sc.mesh.add_cylinder_world(lx_g + 0.28, ly_g, lz_g + 0.95, lz_g + 1.72, 0.64, "granite_de", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(lx_g - 0.22, ly_g, lz_g + 1.72, lz_g + 2.28, 0.42, "granite_de", segs=6, cap_top=True)
    add_oriented_box(sc, g_wx, g_wz, 25.0, -0.52, 0.52, -0.92, -0.86, gy_g + 0.10, gy_g + 0.62, "BronzePlaqueDE")
    # Cycle 5: crisp engraved bronze basalt plinth + split rock seam + stone interpretive lectern with bronze text plaques
    add_oriented_box(sc, g_wx, g_wz, 25.0, -0.98, 0.98, -0.98, 0.98, gy_g + 0.02, gy_g + 0.20, "BasaltCapDE")
    # shallow split-stone fissure across the monolith (Rueckriem split block feel)
    add_oriented_box(sc, g_wx, g_wz, 25.0, -0.86, 0.86, -0.10, 0.06, gy_g + 0.55, gy_g + 2.02, "BasaltMemorialDE")
    # crisp bronze title plaques mounted on front face of the monolith's bronze panel
    plq_main = sc.mat_bank.make_shop_sign_tex("GRANITBLOCK", bg_rgb=(56, 40, 18), fg_rgb=(244, 222, 158))
    plq_sub = sc.mat_bank.make_shop_sign_tex("ULRICH RUECKRIEM 1982", bg_rgb=(40, 32, 22), fg_rgb=(238, 228, 204))
    add_upright_sign(sc, (g_wx + 0.388, gy_g + 0.50, g_wz - 0.835), (0.423, 0.0, -0.906), 0.86, 0.165, plq_main)
    add_upright_sign(sc, (g_wx + 0.388, gy_g + 0.28, g_wz - 0.835), (0.423, 0.0, -0.906), 0.82, 0.120, plq_sub)
    # stone lectern / interpretive stele on gravel apron edge facing SE approach
    pl_wx, pl_wz = g_wx + 1.46, g_wz + 0.92
    if not sc.is_asphalt(pl_wx, pl_wz):
        gy_p = sc.ground_y(pl_wx, pl_wz)
        add_oriented_box(sc, pl_wx, pl_wz, 25.0, -0.44, 0.44, -0.26, 0.26, gy_p - 0.35, gy_p + 0.20, "BasaltCapDE")
        add_oriented_box(sc, pl_wx, pl_wz, 25.0, -0.34, 0.34, -0.18, 0.18, gy_p + 0.20, gy_p + 0.98, "SandstoneTrimDE")
        add_oriented_box(sc, pl_wx, pl_wz, 25.0, -0.40, 0.40, -0.24, 0.24, gy_p + 0.98, gy_p + 1.06, "BasaltCapDE")
        fdx, fdz = 0.423, -0.906
        add_upright_sign(sc, (pl_wx + fdx * 0.19, gy_p + 0.74, pl_wz + fdz * 0.19), (fdx, 0.0, fdz), 0.60, 0.165, plq_main)
        add_upright_sign(sc, (pl_wx + fdx * 0.19, gy_p + 0.52, pl_wz + fdz * 0.19), (fdx, 0.0, fdz), 0.58, 0.125, plq_sub)
    sc.register_collision_box("ks009_granitblock", "monument", g_wx, g_wz, 1.6, 1.6, 0.0, gy_g - 0.3, 2.4)
    # Inverted-U bike rack rows along Frankfurter Str. / Neue Galerie forecourt (all kerbside, off asphalt)
    for bi_, (bwx, bwz, byaw) in enumerate([
        (6439.0, -6396.7, 45.0), (6436.0, -6379.0, 135.0), (6370.0, -6384.0, 140.0),
        (6405.5, -6389.0, 45.0), (6446.0, -6390.5, 45.0),
    ]):
        add_bike_rack_row(sc, bwx, bwz, byaw, n=4, spacing=0.72)
    # German park wayfinding steles (ASCII sign text)
    for wi, (wwx, wwz, wyaw, wtxt, wbg) in enumerate([
        (6451.5, -6396.5, 225.0, "KARLSAUE", (26, 82, 54)),
        (6420.0, -6446.0, 45.0, "SCHOENE AUSSICHT", (28, 70, 58)),
        (6435.5, -6396.5, 135.0, "NEUE GALERIE", (70, 34, 30)),
        (6395.0, -6404.0, 225.0, "KARLSAUE", (26, 82, 54)),
        (6374.0, -6382.0, 45.0, "NEUE GALERIE", (70, 34, 30)),
        (6445.0, -6390.0, 135.0, "HESSENKAMPFBAHN", (24, 56, 48)),
    ]):
        seg_bg = (wbg[0], wbg[1], wbg[2])
        blades = [(wtxt, wyaw, seg_bg)]
        # second small directional blade
        alt = ("SCHOENE AUSSICHT" if wi % 2 == 0 else "KARLSAUE", (wyaw + 180.0) % 360.0, (28, 70, 58) if wi % 2 == 0 else (26, 82, 54))
        blades.append(alt)
        add_wayfinding_sign(sc, wwx, wwz, main_text=wtxt, bg_rgb=seg_bg, blades=blades)
    # Raised sandstone-kerbed planting beds along Frankfurter Str. / Schoene Aussicht edges
    w_beds = [
        (6453.5, -6387.0, "BedFlowerRedDE"), (6455.0, -6384.0, "BedFlowerGoldDE"), (6452.0, -6380.0, "BedFlowerVioletDE"),
        (6450.0, -6392.0, "BedFlowerGoldDE"), (6417.0, -6374.0, "BedFlowerRedDE"), (6421.0, -6370.0, "BedFlowerVioletDE"),
        (6368.0, -6372.0, "BedFlowerGoldDE"), (6459.5, -6414.5, "BedFlowerRedDE"), (6426.0, -6474.0, "BedFlowerGoldDE"),
        (6432.0, -6479.0, "BedFlowerVioletDE"), (6424.0, -6376.0, "BedFlowerRedDE"), (6427.0, -6372.0, "BedFlowerGoldDE"),
    ]
    for bi_, (bwx, bwz, bfm) in enumerate(w_beds):
        try:
            add_raised_bed(sc, bwx, bwz, yaw_deg=135.0, length=2.7, width=1.42, seed=bi_ + 1, flower_mat=bfm)
        except Exception:
            pass

    # Native trees along plateau street borders & courtyard
    tree_pts = [
        (6354.0, -6348.0, "linden"), (6354.0, -6338.0, "linden"),
        (6376.0, -6410.0, "oak"), (6392.0, -6424.0, "oak"),
        (6412.0, -6378.0, "linden"), (6458.0, -6420.0, "linden"),
        (6462.0, -6402.0, "birch"), (6462.0, -6382.0, "birch"),
        (6445.0, -6445.0, "linden"), (6458.0, -6465.0, "oak"),
        (6450.0, -6495.0, "linden"), (6464.0, -6508.0, "linden"),
        (6380.0, -6488.0, "linden"), (6358.0, -6485.0, "oak"),
        (6358.0, -6510.0, "linden"), (6392.0, -6512.0, "linden"),
        (6405.0, -6335.0, "linden"), (6428.0, -6305.0, "oak"),
        (6374.0, -6392.0, "linden"), (6396.0, -6452.0, "oak"), (6412.0, -6472.0, "linden"),
        (6438.0, -6488.0, "birch"), (6440.0, -6508.0, "oak"), (6368.0, -6504.0, "linden"),
        (6412.0, -6498.0, "linden"), (6422.0, -6358.0, "oak"), (6384.0, -6340.0, "linden"),
        (6366.0, -6424.0, "oak"), (6384.0, -6448.0, "birch"), (6402.0, -6460.0, "linden"),
        # Cycle 4: infill native trees filling open west plateau green corners
        (6358.0, -6308.0, "linden"), (6392.0, -6332.0, "oak"), (6410.0, -6308.0, "linden"),
        (6428.0, -6330.0, "oak"), (6448.0, -6342.0, "linden"), (6452.0, -6366.0, "oak"),
        (6408.0, -6450.0, "linden"), (6388.0, -6508.0, "oak"), (6368.0, -6438.0, "linden"),
        (6446.0, -6376.0, "birch"), (6480.0, -6412.0, "oak"), (6480.0, -6395.0, "linden"),
    ]
    placed = []
    for ti, (tx, tz, sp) in enumerate(tree_pts):
        if sc.is_asphalt(tx, tz):
            continue
        if any(math.hypot(tx - px, tz - pz) < 6.8 for px, pz in placed):
            continue
        placed.append((tx, tz))
        sc.add_tree((tx, tz), species=sp, scale=0.88 + 0.06 * (ti % 3), yaw_deg=(ti * 67 + 11) % 360, name=f"west_tree_{ti}")
    print(f"[ks009] west block buildings={added} trees={len(placed)}")


# ---------------------------------------------------------------------------
# Sub-block 2 helpers: Parklokal Auedamm, Mahnmal, Cascade
# ---------------------------------------------------------------------------
def build_parklokal(sc):
    """Historic park restaurant / garden lokal on Auedamm with sandstone terrace, veranda, dormers."""
    cx, cz = 6618.0, -6312.0
    ang_deg = 30.0
    ang = math.radians(ang_deg)
    ux, uz = math.cos(ang), math.sin(ang)
    vx, vz = -uz, ux  # +q points southwest (garden side), -q road side
    hl, hw = 7.5, 4.1

    def fp_pt(s, t):
        return (cx + ux * s + vx * t, cz + uz * s + vz * t)

    corners = [fp_pt(-hl, -hw), fp_pt(hl, -hw), fp_pt(hl, hw), fp_pt(-hl, hw)]
    bh = sc.add_building(
        corners, floors=2, floor_h=3.55, roof="hip",
        roof_mat="roof_slate_de", wall_mat="plaster_cream_de",
        plinth_h=0.85, mask=False, collider=True, name="parklokal_auedamm",
    )
    bh.add_window_grid("front", floors=2, bays=5, style="casement_de", recess=0.14, frame_mat="WhiteFrameDE")
    bh.add_window_grid("back", floors=2, bays=5, style="casement_de", recess=0.14, frame_mat="WhiteFrameDE")
    bh.add_window_grid("left", floors=2, bays=2, style="casement_de", recess=0.12, frame_mat="WhiteFrameDE")
    bh.add_window_grid("right", floors=2, bays=2, style="casement_de", recess=0.12, frame_mat="WhiteFrameDE")
    try:
        bh.add_shopfront("back", ground_h=3.55, sign_text="PARKLOKAL AUEDAMM", awning_color=(36, 72, 46), frame_mat="DarkMetalFrameDE")
    except Exception:
        pass
    try:
        bh.add_entry_door("front", width=1.25, height=2.35, with_canopy=True)
    except Exception:
        pass
    # Sandstone quoins, string course and cornice via face boxes
    for i in range(4):
        fr = bh.faces.get(str(i))
        if fr is None:
            continue
        L = float(fr["L"])
        emit_face_box(sc, fr, 0.0, 0.46, -0.04, 0.11, bh.plinth_top_y, bh.eave_y, "SandstoneTrimDE")
        emit_face_box(sc, fr, L - 0.46, L, -0.04, 0.11, bh.plinth_top_y, bh.eave_y, "SandstoneTrimDE")
        emit_face_box(sc, fr, 0.0, L, -0.05, 0.22, bh.eave_y - 0.26, bh.eave_y + 0.14, "SandstoneTrimDE")
        emit_face_box(sc, fr, 0.0, L, -0.03, 0.08, bh.plinth_top_y + 3.45, bh.plinth_top_y + 3.62, "SandstoneTrimDE")
    enrich_facade(sc, bh, 0, roof_type="hip", dormers=3, chimneys=2)

    # Oriented sandstone terrace extending around building (deeper toward road side -q)
    t_s0, t_s1 = -hl - 3.0, hl + 3.0
    t_q0, t_q1 = -hw - 6.2, hw + 2.4
    tcorn = [fp_pt(t_s0, t_q0), fp_pt(t_s1, t_q0), fp_pt(t_s1, t_q1), fp_pt(t_s0, t_q1)]
    gys = [sc.ground_y(x, z) for x, z in tcorn]
    y_terr = max(gys) + 0.16
    y_bot = min(gys) - 1.4
    add_oriented_box(sc, cx, cz, ang_deg, t_s0, t_s1, t_q0, t_q1, y_bot, y_terr, "granite_de")

    # Terrace balustrade: sandstone posts + top rail along outer perimeter (leave stair gap at s [-1.8,1.8] on road edge)
    def balustrade_run(pa, pb, seg=2.6, skip=None):
        ax, az = pa
        bx_, bz_ = pb
        L = math.hypot(bx_ - ax, bz_ - az)
        if L < 0.5:
            return
        n = max(1, int(round(L / seg)))
        prev_top = None
        for k in range(n + 1):
            t = k / float(n)
            px = ax + (bx_ - ax) * t
            pz = az + (bz_ - az) * t
            if skip is not None and skip(px, pz):
                prev_top = None
                continue
            add_box_world_xz(sc, px - 0.11, pz - 0.11, px + 0.11, pz + 0.11,
                             y_terr - 0.25, y_terr + 0.86, "SandstoneTrimDE")
            top = (px, y_terr + 0.82, pz)
            if prev_top is not None:
                add_beam(sc, prev_top, top, 0.10, 0.09, "SandstoneTrimDE")
            prev_top = top

    # gate centre on road side: q = t_q0, s = 0 -> check skip by local frame projection
    def in_stair_gap(px, pz):
        dx_, dz_ = px - cx, pz - cz
        s_loc = dx_ * ux + dz_ * uz
        q_loc = dx_ * vx + dz_ * vz
        return abs(s_loc) < 2.1 and q_loc < 0.0

    corners_terr = [fp_pt(t_s0, t_q0), fp_pt(t_s1, t_q0), fp_pt(t_s1, t_q1), fp_pt(t_s0, t_q1)]
    for i in range(4):
        balustrade_run(corners_terr[i], corners_terr[(i + 1) % 4], skip=in_stair_gap if i == 0 else None)

    # Front entry steps down to road side (-q) at s=0
    for k in range(3):
        qa = t_q0 + 0.42 * k
        qb = t_q0 - 0.55 + 0.42 * k
        add_oriented_box(sc, cx, cz, ang_deg, -2.0 + 0.15 * k, 2.0 - 0.15 * k, qb, qa,
                         min(gys) - 0.8, y_terr - 0.16 * (k + 1), "SandstoneTrimDE")

    # Covered timber veranda along road-facing "back" face
    fr_b = bh.faces.get("back")
    if fr_b is not None:
        Lb = float(fr_b["L"])
        y_v0 = bh.plinth_top_y
        # posts
        for k in range(5):
            uc = 1.2 + (Lb - 2.4) * k / 4.0
            emit_face_box(sc, fr_b, uc - 0.085, uc + 0.085, 1.25, 1.42, y_terr, y_v0 + 3.05, "FurnDE_Timber")
            emit_face_box(sc, fr_b, uc - 0.16, uc + 0.16, 1.20, 1.47, y_terr, y_terr + 0.22, "SandstoneTrimDE")
        # front beam + ledger
        emit_face_box(sc, fr_b, 0.8, Lb - 0.8, 1.22, 1.44, y_v0 + 2.95, y_v0 + 3.16, "FurnDE_Timber")
        emit_face_box(sc, fr_b, 0.8, Lb - 0.8, 0.03, 0.11, y_v0 + 3.30, y_v0 + 3.52, "FurnDE_Timber")
        # sloped slim metal canopy
        quad_facing(sc, [
            (fr_b["p0"][0] + fr_b["ux"] * 0.6 + fr_b["nx"] * 0.05, y_v0 + 3.58, fr_b["p0"][1] + fr_b["uz"] * 0.6 + fr_b["nz"] * 0.05),
            (fr_b["p0"][0] + fr_b["ux"] * (Lb - 0.6) + fr_b["nx"] * 0.05, y_v0 + 3.58, fr_b["p0"][1] + fr_b["uz"] * (Lb - 0.6) + fr_b["nz"] * 0.05),
            (fr_b["p0"][0] + fr_b["ux"] * (Lb - 0.6) + fr_b["nx"] * 2.15, y_v0 + 3.20, fr_b["p0"][1] + fr_b["uz"] * (Lb - 0.6) + fr_b["nz"] * 2.15),
            (fr_b["p0"][0] + fr_b["ux"] * 0.6 + fr_b["nx"] * 2.15, y_v0 + 3.20, fr_b["p0"][1] + fr_b["uz"] * 0.6 + fr_b["nz"] * 2.15),
        ], "roof_metal_de", out_w=(0.0, 1.0, 0.0))
        # rafters
        for k in range(7):
            uc = 0.9 + (Lb - 1.8) * k / 6.0
            pA = (fr_b["p0"][0] + fr_b["ux"] * uc + fr_b["nx"] * 0.10, y_v0 + 3.50, fr_b["p0"][1] + fr_b["uz"] * uc + fr_b["nz"] * 0.10)
            pB = (fr_b["p0"][0] + fr_b["ux"] * uc + fr_b["nx"] * 2.15, y_v0 + 3.16, fr_b["p0"][1] + fr_b["uz"] * uc + fr_b["nz"] * 2.15)
            add_beam(sc, pA, pB, 0.08, 0.12, "FurnDE_Timber")

    # Outdoor terrace tables + chairs + parasols + planter boxes + wall lanterns
    for k, (ts, tq) in enumerate([(-6.5, -hw - 3.2), (-3.2, -hw - 3.4), (0.0, -hw - 3.6), (3.2, -hw - 3.4), (6.5, -hw - 3.2),
                                  (-8.2, -hw - 1.9), (8.2, -hw - 1.9),
                                  (-4.4, hw + 1.0), (4.4, hw + 1.0)]):
        px, pz = fp_pt(ts, tq)
        if sc.is_asphalt(px, pz):
            continue
        lx, ly, lz = loc(sc, px, y_terr, pz)
        # table pedestal + top
        sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.74, 0.055, "DarkMetalFrameDE", segs=6)
        sc.mesh.add_cylinder_world(lx, ly, lz + 0.74, lz + 0.78, 0.48, "FurnDE_Timber", segs=10, cap_top=True)
        # 2-3 bistro chairs around each table (seat, backrest, slim dark metal legs)
        n_ch = 3 if k < 5 else 2
        for ci in range(n_ch):
            ang_c = ang_deg + 180.0 + (ci * 120.0 if n_ch == 3 else (ci * 180.0))
            ca, sa = math.cos(math.radians(ang_c)), math.sin(math.radians(ang_c))
            chx = px + ca * 0.68
            chz = pz + sa * 0.68
            add_oriented_box(sc, chx, chz, ang_c, -0.21, 0.21, -0.21, 0.21, y_terr + 0.42, y_terr + 0.47, "FurnDE_Timber")
            # backrest away from table
            add_oriented_box(sc, chx - ca * 0.20, chz - sa * 0.20, ang_c, -0.21, 0.21, -0.025, 0.025, y_terr + 0.47, y_terr + 0.86, "FurnDE_Timber")
            for lx_off, lz_off in ((-0.17, -0.17), (0.17, -0.17), (-0.17, 0.17), (0.17, 0.17)):
                add_box_world_xz(sc, chx + lx_off - 0.02, chz + lz_off - 0.02, chx + lx_off + 0.02, chz + lz_off + 0.02,
                                 y_terr, y_terr + 0.43, "DarkMetalFrameDE")
        if k in (0, 1, 2, 3, 4):
            sc.mesh.add_cylinder_world(lx, ly, lz, lz + 2.55, 0.045, "DarkMetalFrameDE", segs=6)
            sc.mesh.add_cylinder_world(lx, ly, lz + 2.45, lz + 2.95, 1.42, "plaster_warm_de", segs=10, cap_top=True)
    # Hexagonal concrete planters along terrace edge & veranda corners
    for pl_s, pl_q in [(-9.2, -9.4), (-5.6, -9.8), (5.6, -9.8), (9.2, -9.4), (-8.8, 5.6), (8.8, 5.6)]:
        px, pz = fp_pt(pl_s, pl_q)
        if not sc.is_asphalt(px, pz):
            try:
                add_compact_hex_planter(sc, (px, pz), yaw=ang_deg, base_y=y_terr, radius=0.55, height=0.62, seed=440 + int(abs(pl_s) * 10))
            except Exception:
                add_box_world_xz(sc, px - 0.42, pz - 0.42, px + 0.42, pz + 0.42, y_terr - 0.1, y_terr + 0.58, "StepConcreteDE")
    # Warm wall lanterns mounted on veranda posts & terrace balustrade posts
    for (wl_s, wl_q, wl_h) in [(-7.2, -5.78, 2.55), (-3.6, -5.78, 2.55), (3.6, -5.78, 2.55), (7.2, -5.78, 2.55),
                               (-9.8, -9.95, 1.25), (9.8, -9.95, 1.25)]:
        px, pz = fp_pt(wl_s, wl_q)
        lx, ly, lz = loc(sc, px, y_terr + wl_h, pz)
        sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.42, 0.11, "DarkMetalFrameDE", segs=6, cap_top=True)
        sc.mesh.add_cylinder_world(lx, ly, lz + 0.06, lz + 0.36, 0.08, "LanternGlassWarmDE", segs=6, cap_top=False)
    # Menu lectern at terrace stair entrance
    mlx, mlz = fp_pt(2.5, t_q0 + 1.0)
    add_oriented_box(sc, mlx, mlz, ang_deg, -0.32, 0.32, -0.14, 0.14, y_terr, y_terr + 1.15, "MenuBoardDarkDE")
    add_oriented_box(sc, mlx, mlz, ang_deg, -0.36, 0.36, -0.18, 0.18, y_terr + 1.15, y_terr + 1.24, "SandstoneTrimDE")
    for bi, (bs, bq) in enumerate([(-8.6, -hw - 2.0), (8.6, -hw - 2.0), (-5.5, hw + 1.8), (5.5, hw + 1.8)]):
        px, pz = fp_pt(bs, bq)
        if not sc.is_asphalt(px, pz):
            try:
                add_compact_park_bench(sc, (px, pz), yaw=ang_deg + 180.0, base_y=y_terr, length=1.8)
            except Exception:
                pass
    return bh


def build_mahnmal(sc, wx=6622.0, wz=-6436.0):
    """Mahnmal Karlsaue: monumental basalt stela ensemble with bronze tablets & gravel court."""
    yaw = 60.0
    ang = math.radians(yaw)
    ux, uz = math.cos(ang), math.sin(ang)
    vx, vz = -uz, ux

    def FP(s, t):
        return (wx + s * ux + t * vx, wz + s * uz + t * vz)

    # Draped gravel court 16 x 9.5 m
    court = [FP(-8.0, -4.75), FP(8.0, -4.75), FP(8.0, 4.75), FP(-8.0, 4.75)]
    if not any(sc.is_asphalt(x, z) for x, z in court):
        add_ground_quad_grid(sc, court, "ParkGravelWarmDE", y_off=0.032, ns=6, nt=3)
    # Approach promenade from the park footway (west) + connection to OSM footway street 27
    add_flat_strip(sc, [FP(-16.5, 0.0), FP(-8.0, 0.0)], 2.8, "ParkGravelWarmDE", y_off=0.044, min_y=138.8)
    add_flat_strip(sc, [(6600.5, -6438.0), (6606.0, -6444.0), FP(-16.5, 0.0)], 2.2, "ParkGravelWarmDE", y_off=0.043, seg_max=2.5, min_y=138.8)
    # Low bronze orientation plaque on basalt pedestal near approach
    opx, opz = FP(-14.8, 1.75)
    if not sc.is_asphalt(opx, opz):
        op_gy = sc.ground_y(opx, opz)
        add_oriented_box(sc, opx, opz, yaw, -0.38, 0.38, -0.24, 0.24, op_gy - 0.5, op_gy + 0.72, "BasaltCapDE")
        add_oriented_box(sc, opx, opz, yaw, -0.42, 0.42, -0.28, 0.28, op_gy + 0.72, op_gy + 0.82, "BronzePlaqueDE")

    # Low basalt base plinth strip under the stela ensemble
    xs = [p[0] for p in court]; zs = [p[1] for p in court]
    gmax = max(sc.ground_y(x, z) for x, z in court)

    def stela(s, t, w, thick, h, with_plaque=True):
        px, pz = FP(s, t)
        gy = sc.ground_y(px, pz)
        add_oriented_box(sc, px, pz, yaw, -w * 0.5, w * 0.5, -thick * 0.5, thick * 0.5,
                         gy - 0.55, gy + 0.24, "BasaltCapDE")
        add_oriented_box(sc, px, pz, yaw, -w * 0.5 + 0.05, w * 0.5 - 0.05, -thick * 0.5 + 0.04, thick * 0.5 - 0.04,
                         gy + 0.22, gy + h, "BasaltMemorialDE")
        add_oriented_box(sc, px, pz, yaw, -w * 0.5 - 0.06, w * 0.5 + 0.06, -thick * 0.5 - 0.06, thick * 0.5 + 0.06,
                         gy + h, gy + h + 0.10, "BasaltCapDE")
        if with_plaque:
            # bronze tablet plate on approach-facing (+s? use front +q face toward centre)
            add_oriented_box(sc, px, pz, yaw, -w * 0.34, w * 0.34, thick * 0.5 - 0.01, thick * 0.5 + 0.025,
                             gy + 0.85, gy + min(1.45, h - 0.30), "BronzePlaqueDE")

    # Staggered rows of basalt stelae
    row_specs = [
        (-5.2, -1.9, 0.82, 1.55), (-3.1, -2.1, 0.86, 1.85), (-1.0, -1.9, 0.88, 1.70),
        (1.2, -2.1, 0.84, 1.95), (3.3, -1.9, 0.86, 1.65), (5.4, -2.1, 0.80, 1.50),
        (-4.3, 1.6, 0.84, 1.45), (-2.0, 1.9, 0.86, 1.75), (0.4, 1.6, 0.82, 1.60),
        (2.7, 1.9, 0.86, 1.80), (4.9, 1.7, 0.80, 1.40),
    ]
    for s, t, w, h in row_specs:
        px, pz = FP(s, t)
        if sc.is_asphalt(px, pz):
            continue
        stela(s, t, w, 0.40, h)

    # Central monumental stela + flanking back wall
    stela(0.0, 0.0, 1.15, 0.58, 2.70)
    wall_g = min(sc.ground_y(*FP(-7.2, q)) for q in (-3.0, 0.0, 3.0))
    add_oriented_box(sc, wx, wz, yaw, -7.40, -7.06, -3.10, 3.10, wall_g - 0.7, wall_g + 2.35, "BasaltMemorialDE")
    add_oriented_box(sc, wx, wz, yaw, -7.49, -6.97, -3.19, 3.19, wall_g + 2.35, wall_g + 2.47, "BasaltCapDE")
    # 3 bronze plaques on wall front (+s face)
    for k, tq in enumerate((-1.9, 0.0, 1.9)):
        px, pz = FP(-7.00, tq)
        add_oriented_box(sc, px, pz, yaw, -0.03, 0.035, -0.72, 0.72, wall_g + 0.78, wall_g + 1.78, "BronzePlaqueDE")

    # Paved small forecourt between wall and stelae
    fore = [FP(-7.0, -3.4), FP(-6.4, -3.4), FP(-6.4, 3.4), FP(-7.0, 3.4)]
    add_ground_quad_grid(sc, fore, "granite_de", y_off=0.030, ns=1, nt=3)

    # Clipped boxwood wing borders flanking clearing + benches
    add_foliage_line(sc, [FP(-5.0, -4.4), FP(-1.0, -4.4), FP(3.0, -4.4), FP(6.5, -4.4)], height=0.82, width=0.72, seed=91)
    add_foliage_line(sc, [FP(-5.0, 4.4), FP(0.0, 4.4), FP(6.5, 4.4)], height=0.82, width=0.72, seed=92)
    for bs, bq in [(6.6, -3.9), (6.6, 3.9), (-1.0, 4.7)]:
        px, pz = FP(bs, bq)
        if not sc.is_asphalt(px, pz):
            try:
                add_compact_park_bench(sc, (px, pz), yaw=yaw + 180.0, length=1.8)
            except Exception:
                pass
    # Stone approach piers
    for tq in (-1.8, 1.8):
        px, pz = FP(-15.6, tq)
        if not sc.is_asphalt(px, pz):
            gy = sc.ground_y(px, pz)
            lx, ly, lz = loc(sc, px, gy - 0.5, pz)
            sc.mesh.add_cylinder_world(lx, ly, lz, lz + 1.25, 0.26, "SandstoneTrimDE", segs=8, cap_top=True)
    # Two commemorative oaks behind the clearing
    for tx, tz, sp in [(FP(-10.5, -5.5)[0], FP(-10.5, -5.5)[1], "oak"),
                       (FP(-10.5, 5.5)[0], FP(-10.5, 5.5)[1], "linden")]:
        if 6500.0 <= tx <= 6634.0 and -6510.0 <= tz <= -6300.0 and sc.ground_y(tx, tz) > 138.8 and not sc.is_asphalt(tx, tz):
            sc.add_tree((tx, tz), species=sp, scale=0.95, yaw_deg=40.0, name=f"mahnmal_tree_{sp}")


def build_cascade_steps(sc):
    """Monumental hillside water cascade along the real slope from (6566,-6496) 165.7 m to (6620,-6452) 138.9 m."""
    A = (6566.0, -6496.0)
    B = (6620.0, -6452.0)
    L = math.hypot(B[0] - A[0], B[1] - A[1])
    ux, uz = (B[0] - A[0]) / L, (B[1] - A[1]) / L
    vx, vz = -uz, ux
    yaw = math.degrees(math.atan2(uz, ux))

    def AP(s, q):
        return (A[0] + s * ux + q * vx, A[1] + s * uz + q * vz)

    n_steps = 28
    s_start, s_end = 6.0, 62.8
    ds = (s_end - s_start) / n_steps
    prev_top = None
    for i in range(n_steps):
        s0 = s_start + i * ds
        s1 = s0 + ds
        # sample terrain at upstream edge & corners
        cs = [AP(s0, -2.7), AP(s0, 2.7), AP(s1, -2.7), AP(s1, 2.7), AP((s0 + s1) * 0.5, 0.0)]
        if any(sc.is_asphalt(x, z) for x, z in cs):
            prev_top = None
            continue
        gys = [sc.ground_y(x, z) for x, z in cs]
        y_up = sc.ground_y(*AP(s0, 0.0))
        y_t = y_up + 0.16
        if prev_top is not None:
            y_t = min(y_t, prev_top - 0.55)
        y_bot = min(gys) - 1.5
        # main tread slab across full width
        add_oriented_box(sc, A[0], A[1], yaw, s0 - 0.06, s1 + 0.02, -2.72, 2.72, y_bot, y_t, "StepConcreteDE")
        # outer cheek retaining walls (parapet rise)
        for qc, q_in, q_out in ((-2.95, -2.72, -3.18), (2.95, 2.72, 3.18)):
            y_wall_top = y_t + 0.62
            add_oriented_box(sc, A[0], A[1], yaw, s0 - 0.05, s1 + 0.02, q_in, q_out, y_bot - 0.2, y_wall_top, "SandstoneTrimDE")
        # inner wet-stone basin floor + bright water rill + glints inside q -1.28..1.28
        add_oriented_box(sc, A[0], A[1], yaw, s0 + 0.02, s1 - 0.10, -1.28, 1.28, y_t - 0.02, y_t + 0.055, "CascadeWetStoneDE")
        # bright water rill sheet on channel floor (wider + brighter specular)
        pA, pB = AP(s0 + 0.06, -1.08), AP(s0 + 0.06, 1.08)
        pC, pD = AP(s1 - 0.14, 1.08), AP(s1 - 0.14, -1.08)
        quad_facing(sc, [(pA[0], y_t + 0.068, pA[1]), (pB[0], y_t + 0.068, pB[1]),
                         (pC[0], y_t + 0.068, pC[1]), (pD[0], y_t + 0.068, pD[1])],
                    "CascadeWaterDE", force_up=True)
        # bright central glint stream strip catching sunlight down each step
        gA, gB = AP(s0 + 0.15, -0.44), AP(s0 + 0.15, 0.44)
        gC, gD = AP(s1 - 0.18, 0.44), AP(s1 - 0.18, -0.44)
        quad_facing(sc, [(gA[0], y_t + 0.080, gA[1]), (gB[0], y_t + 0.080, gB[1]),
                         (gC[0], y_t + 0.080, gC[1]), (gD[0], y_t + 0.080, gD[1])],
                    "CascadeGlintDE", force_up=True)
        # tall bright foam lip falling over downstream edge + side splash strips
        pfA, pfB = AP(s1 - 0.05, -1.08), AP(s1 - 0.05, 1.08)
        y_dn = y_t - 0.80
        quad_facing(sc, [(pfA[0], y_t + 0.075, pfA[1]), (pfB[0], y_t + 0.075, pfB[1]),
                         (pfB[0], y_dn, pfB[1]), (pfA[0], y_dn, pfA[1])],
                    "CascadeFoamDE", out_w=(ux, 0.0, uz))
        # flanking white foam edge glints on left/right sides of basin
        for qe in (-1.10, 1.10):
            eA, eB = AP(s0 + 0.08, qe), AP(s1 - 0.08, qe)
            add_beam(sc, (eA[0], y_t + 0.085, eA[1]), (eB[0], y_t + 0.085, eB[1]), 0.10, 0.025, "CascadeFoamDE")
        # balustrade posts every 3 steps on both cheeks
        if i % 3 == 0:
            for qc in (-2.95, 2.95):
                px, pz = AP(s0 + ds * 0.4, qc)
                gy_p = min(sc.ground_y(px, pz), y_t)
                add_box_world_xz(sc, px - 0.20, pz - 0.20, px + 0.20, pz + 0.20,
                                 gy_p - 1.0, y_t + 1.28, "SandstoneTrimDE")
                add_box_world_xz(sc, px - 0.26, pz - 0.26, px + 0.26, pz + 0.26,
                                 y_t + 1.28, y_t + 1.42, "SandstoneTrimDE")
                add_box_world_xz(sc, px - 0.12, pz - 0.12, px + 0.12, pz + 0.12,
                                 y_t + 1.42, y_t + 1.72, "SandstoneTrimDE")
        prev_top = y_t

    # Top basin & portal at s ~ 3..6.5
    tx, tz = AP(4.6, 0.0)
    gy_t = sc.ground_y(tx, tz)
    add_oriented_box(sc, A[0], A[1], yaw, 3.0, 6.2, -3.4, 3.4, gy_t - 1.6, gy_t + 0.42, "StepConcreteDE")
    add_oriented_box(sc, A[0], A[1], yaw, 3.4, 5.8, -2.1, 2.1, gy_t + 0.42, gy_t + 0.50, "CascadeWetStoneDE")
    quad_facing(sc, [(AP(3.7, -1.85)[0], gy_t + 0.515, AP(3.7, -1.85)[1]),
                     (AP(3.7, 1.85)[0], gy_t + 0.515, AP(3.7, 1.85)[1]),
                     (AP(5.5, 1.85)[0], gy_t + 0.515, AP(5.5, 1.85)[1]),
                     (AP(5.5, -1.85)[0], gy_t + 0.515, AP(5.5, -1.85)[1])],
                "CascadeWaterDE", force_up=True)
    for qc in (-3.6, 3.6):
        px, pz = AP(3.2, qc)
        gy_p = sc.ground_y(px, pz)
        add_box_world_xz(sc, px - 0.52, pz - 0.52, px + 0.52, pz + 0.52, gy_p - 1.5, gy_p + 2.7, "SandstoneTrimDE")
        add_box_world_xz(sc, px - 0.64, pz - 0.64, px + 0.64, pz + 0.64, gy_p + 2.7, gy_p + 2.92, "SandstoneTrimDE")
    # Bottom catch basin + piers at foot
    bx_, bz_ = AP(66.0, 0.0)
    gy_b = sc.ground_y(bx_, bz_)
    add_oriented_box(sc, A[0], A[1], yaw, 63.0, 68.8, -3.2, 3.2, gy_b - 1.5, gy_b + 0.30, "StepConcreteDE")
    add_oriented_box(sc, A[0], A[1], yaw, 63.5, 68.3, -2.6, 2.6, gy_b + 0.30, gy_b + 0.39, "CascadeWetStoneDE")
    quad_facing(sc, [(AP(64.1, -2.30)[0], gy_b + 0.405, AP(64.1, -2.30)[1]),
                     (AP(64.1, 2.30)[0], gy_b + 0.405, AP(64.1, 2.30)[1]),
                     (AP(67.7, 2.30)[0], gy_b + 0.405, AP(67.7, 2.30)[1]),
                     (AP(67.7, -2.30)[0], gy_b + 0.405, AP(67.7, -2.30)[1])],
                "CascadeWaterDE", force_up=True)
    for qc in (-3.75, 3.75):
        px, pz = AP(63.3, qc)
        gy_p = sc.ground_y(px, pz)
        add_box_world_xz(sc, px - 0.46, pz - 0.46, px + 0.46, pz + 0.46, gy_p - 1.2, gy_p + 1.55, "SandstoneTrimDE")
        add_box_world_xz(sc, px - 0.56, pz - 0.56, px + 0.56, pz + 0.56, gy_p + 1.55, gy_p + 1.72, "SandstoneTrimDE")
    # bottom terrace benches
    for qc in (-5.6, 5.6):
        px, pz = AP(65.5, qc)
        if not sc.is_asphalt(px, pz) and sc.ground_y(px, pz) > 138.5:
            try:
                add_compact_park_bench(sc, (px, pz), yaw=yaw + 180.0, length=1.8)
            except Exception:
                pass

    # ---- Mid-slope viewing terrace overlooking cascade & Karlsaue (at s=34.5, q=+10.8) ----
    ts_m, tq_m = 34.5, 10.8
    tc_pts = [AP(ts_m + ds, tq_m + dq) for ds in (-3.4, 0.0, 3.4) for dq in (-2.2, 0.0, 2.2)]
    if not any(sc.is_asphalt(x, z) for x, z in tc_pts):
        t_gys = [sc.ground_y(x, z) for x, z in tc_pts]
        t_y_top = max(t_gys) + 0.26
        t_y_bot = min(t_gys) - 1.6
        # stepped stone platform with retaining base
        add_oriented_box(sc, A[0], A[1], yaw, ts_m - 3.2, ts_m + 3.2, tq_m - 2.0, tq_m + 2.0,
                         t_y_bot, t_y_top, "StepConcreteDE")
        add_oriented_box(sc, A[0], A[1], yaw, ts_m - 2.9, ts_m + 2.9, tq_m - 1.7, tq_m + 1.7,
                         t_y_top, t_y_top + 0.08, "ParkGravelDE")
        # sandstone parapet posts + rail along overhang edge (facing cascade, q = tq_m - 2.0)
        prev_tp = None
        for kp in range(4):
            sp_ = ts_m - 3.0 + 6.0 * kp / 3.0
            px, pz = AP(sp_, tq_m - 1.92)
            add_box_world_xz(sc, px - 0.18, pz - 0.18, px + 0.18, pz + 0.18, t_y_top - 0.2, t_y_top + 0.86, "SandstoneTrimDE")
            add_box_world_xz(sc, px - 0.23, pz - 0.23, px + 0.23, pz + 0.23, t_y_top + 0.86, t_y_top + 0.98, "SandstoneTrimDE")
            top_p = (px, t_y_top + 0.80, pz)
            if prev_tp is not None:
                add_beam(sc, prev_tp, top_p, 0.11, 0.10, "SandstoneTrimDE")
            prev_tp = top_p
        # 2 benches on terrace facing cascade + 2 lanterns
        for b_off in (-1.35, 1.35):
            bx_p, bz_p = AP(ts_m + b_off, tq_m + 0.65)
            try:
                add_compact_park_bench(sc, (bx_p, bz_p), yaw=yaw, base_y=t_y_top + 0.08, length=1.8)
            except Exception:
                pass
        for q_off in (-1.7, 1.7):
            lx_p, lz_p = AP(ts_m + q_off, tq_m + 1.55)
            lx, ly, lz = loc(sc, lx_p, t_y_top + 0.08, lz_p)
            sc.mesh.add_cylinder_world(lx, ly, lz, lz + 3.5, 0.06, "DarkMetalFrameDE", segs=8, cap_top=True)
            sc.mesh.add_cylinder_world(lx, ly, lz + 3.30, lz + 3.78, 0.17, "DarkMetalFrameDE", segs=6, cap_top=True)
            sc.mesh.add_cylinder_world(lx, ly, lz + 3.35, lz + 3.72, 0.12, "LanternGlassWarmDE", segs=6, cap_top=False)


# ---------------------------------------------------------------------------
# Cycle 4 hillside: stepped gravel trail + swale garden footbridge + terrace link
# ---------------------------------------------------------------------------
def add_step_flight(sc, pts_wxz, n_steps, width=2.3, mat="StepConcreteDE", cap_mat="ParkGravelWarmDE", embed=0.65):
    """Wide stepped hillside trail flight following a world XZ polyline (steps perpendicular to tangent)."""
    # resample polyline into n_steps equal-arc stations
    segs = []
    total = 0.0
    for i in range(len(pts_wxz) - 1):
        x0, z0 = pts_wxz[i]
        x1, z1 = pts_wxz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        if L > 0.05:
            segs.append((x0, z0, x1, z1, L))
            total += L
    if not segs:
        return

    def at(arc):
        acc = 0.0
        for (x0, z0, x1, z1, L) in segs:
            if arc <= acc + L or (x0, z0, x1, z1, L) == segs[-1]:
                t = max(0.0, min(1.0, (arc - acc) / L))
                tx, tz = (x1 - x0) / L, (z1 - z0) / L
                return (x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, tx, tz)
            acc += L
        return (segs[-1][2], segs[-1][3], 1.0, 0.0)

    dep = total / float(n_steps)
    # sample terrain at station centers to derive monotonic step tops
    ys = []
    for k in range(n_steps):
        cx_, cz_, _, _ = at((k + 0.5) * dep)
        ys.append(sc.ground_y(cx_, cz_))
    prev_top = None
    for k in range(n_steps):
        arc_c = (k + 0.5) * dep
        cx_, cz_, tx, tz = at(arc_c)
        # frame: s along trail tangent, q across (left normal)
        ang = math.degrees(math.atan2(tz, tx))
        y_g = ys[k]
        # step top must stay slightly above terrain and not rise more than ~0.24 m above previous step
        y_top = max(y_g + 0.085, sc.ground_y(cx_ - tx * dep * 0.5, cz_ - tz * dep * 0.5) + 0.12)
        if prev_top is not None:
            y_top = min(y_top, prev_top + 0.235)
            y_top = max(y_top, prev_top - 0.235)
            y_top = max(y_top, y_g + 0.055)
        y_bot = min(y_g - embed, y_top - 0.4)
        add_step_block(sc, cx_, cz_, ang, dep * 0.56, width * 0.5, y_bot, y_top, mat_side=mat, mat_top=cap_mat)
        prev_top = y_top
    # low sandstone cheek kerbs at both sides of flight (segmented every ~5 steps)
    n_seg = max(2, n_steps // 5)
    for si_ in range(n_seg):
        a0 = total * si_ / n_seg
        a1 = total * (si_ + 1) / n_seg
        px0, pz0, tx0, tz0 = at(a0)
        px1, pz1, _, _ = at(a1)
        mx_, mz_ = 0.5 * (px0 + px1), 0.5 * (pz0 + pz1)
        Lseg = math.hypot(px1 - px0, pz1 - pz0)
        ang_s = math.degrees(math.atan2(pz1 - pz0, px1 - px0))
        yg0 = sc.ground_y(px0, pz0)
        yg1 = sc.ground_y(px1, pz1)
        yt = max(yg0, yg1) + 0.34
        for sgnq in (-1.0, 1.0):
            qc = sgnq * (width * 0.5 + 0.10)
            nx_, nz_ = -tz0, tx0
            cx_q = mx_ + nx_ * qc
            cz_q = mz_ + nz_ * qc
            add_oriented_box(sc, cx_q, cz_q, ang_s, -Lseg * 0.5 - 0.05, Lseg * 0.5 + 0.05, -0.14, 0.14,
                             min(yg0, yg1) - embed * 0.8, yt, "SandstoneTrimDE", skip_bottom=True)


def build_hillside_trail_and_swale(sc):
    """Cycle 4: wide stepped gravel hillside trail linking Parklokal -> swale footbridge -> cascade viewing terrace -> upper Schoene Aussicht plateau."""
    # ---- 1. Swale garden footbridge (ashlar stone deck, low stone parapet) spanning the low swale ----
    W = (6612.2, -6326.4)
    E = (6601.3, -6340.3)
    bcx, bcz = 0.5 * (W[0] + E[0]), 0.5 * (W[1] + E[1])
    bdx, bdz = E[0] - W[0], E[1] - W[1]
    bL = math.hypot(bdx, bdz)
    bux, buz = bdx / bL, bdz / bL
    bvx, bvz = -buz, bux
    b_ang = math.degrees(math.atan2(buz, bux))
    bhl = bL * 0.5
    bw = 2.25

    def BP(s, q):
        return (bcx + s * bux + q * bvx, bcz + s * buz + q * bvz)

    end_gs = []
    for sgn in (-1.0, 1.0):
        gs = [sc.ground_y(*BP(sgn * bhl, q)) for q in (-bw * 0.55, 0.0, bw * 0.55)]
        end_gs.append(max(gs))
    y_deck = max(end_gs) + 0.36
    y_bot = min(sc.ground_y(*BP(0.0, 0.0)), *[sc.ground_y(*BP(-bhl, 0.0)), sc.ground_y(*BP(bhl, 0.0))]) - 0.9
    # deck slab + ashlar fascia side walls
    add_oriented_box(sc, bcx, bcz, b_ang, -bhl, bhl, -bw * 0.5, bw * 0.5, y_deck - 0.30, y_deck, "BridgeAshlarDE")
    for qc in (-bw * 0.5 + 0.10, bw * 0.5 - 0.10):
        add_oriented_box(sc, bcx, bcz, b_ang, -bhl, bhl, qc - 0.11, qc + 0.11, y_deck - 0.46, y_deck + 0.07, "SandstoneTrimDE")
    # abutment walls & gravel/stone landing pads at both ends
    for sgn in (-1.0, 1.0):
        s_a, s_b = sgn * bhl, sgn * (bhl - 1.3)
        y_eg = sc.ground_y(*BP(sgn * bhl, 0.0))
        add_oriented_box(sc, bcx, bcz, b_ang, min(s_a, s_b) - 0.15, max(s_a, s_b) + 0.15,
                         -bw * 0.5 - 0.28, bw * 0.5 + 0.28, y_bot - 0.2, min(y_deck - 0.04, y_eg + 0.26), "BridgeAshlarDE")
        pad_s = sgn * (bhl + 1.0)
        add_oriented_box(sc, bcx, bcz, b_ang, pad_s - 1.15, pad_s + 1.15, -bw * 0.5 - 0.45, bw * 0.5 + 0.45,
                         y_eg - 1.0, y_eg + 0.24, "SandstoneTrimDE")
    # low parapet posts (4 per side) + stone cap rails
    n_post = 4
    for qsign in (-1.0, 1.0):
        qp = qsign * (bw * 0.5 - 0.15)
        prev = None
        for k in range(n_post + 1):
            s_ = -bhl + 0.45 + (2 * bhl - 0.9) * k / n_post
            px, pz = BP(s_, qp)
            add_box_world_xz(sc, px - 0.13, pz - 0.13, px + 0.13, pz + 0.13, y_deck - 0.05, y_deck + 0.88, "SandstoneTrimDE")
            add_box_world_xz(sc, px - 0.18, pz - 0.18, px + 0.18, pz + 0.18, y_deck + 0.88, y_deck + 0.99, "SandstoneTrimDE")
            top = (px, y_deck + 0.76, pz)
            if prev is not None:
                add_beam(sc, prev, top, 0.12, 0.12, "SandstoneTrimDE")
            prev = top
    # carved voussoir accent blocks on deck sides (shallow dressed stones under fascia)
    for k in range(5):
        s_ = -bhl + 1.6 + (2 * bhl - 3.2) * k / 4.0
        for qsign in (-1.0, 1.0):
            px, pz = BP(s_, qsign * (bw * 0.5 + 0.02))
            ang_q = b_ang + (90.0 if qsign > 0 else -90.0)
            # slim projecting ashlar block proud of side fascia, pointing outward
            add_oriented_box(sc, px, pz, b_ang, -0.66, 0.66, -0.06, 0.08, y_deck - 0.44, y_deck - 0.12,
                             "BridgeVoussoirDE" if k % 2 == 0 else "BridgeAshlarDE")

    # ---- 2. Stone step flight descending from Parklokal SW terrace corner to bridge west pad ----
    # Terrace outer edge near fp(-10.5,-8.4) ~ (6613.1,-6324.5); y_terr (max terrace corner 139.60 + 0.16) = 139.76
    terr_top = 139.60 + 0.16
    st_pts = [(6613.15, -6324.55), (6612.2, -6326.4)]
    a_ang = math.degrees(math.atan2(st_pts[1][1] - st_pts[0][1], st_pts[1][0] - st_pts[0][0]))
    st_len = math.hypot(st_pts[1][0] - st_pts[0][0], st_pts[1][1] - st_pts[0][1])
    n_st = 7
    dep_st = st_len / n_st
    for k in range(n_st):
        t_c = (k + 0.5) / n_st
        sx = st_pts[0][0] + (st_pts[1][0] - st_pts[0][0]) * t_c
        sz = st_pts[0][1] + (st_pts[1][1] - st_pts[0][1]) * t_c
        y_top = terr_top - 0.10 - (terr_top - 0.10 - 138.15) * (k / float(n_st - 1)) * 0.92
        add_oriented_box(sc, sx, sz, a_ang, -dep_st * 0.58, dep_st * 0.58, -1.25, 1.25,
                         min(sc.ground_y(sx, sz) - 0.6, y_top - 0.55), y_top, "SandstoneTrimDE", skip_bottom=True)

    # ---- 3. Wide gravel hillside trail (shelf + plateau link; steep middle sections are stepped flights) ----
    shelf_pts = [(6600.8, -6341.0), (6600.5, -6348.0), (6599.0, -6354.0), (6597.5, -6368.0), (6596.5, -6384.0),
                 (6595.5, -6400.0), (6592.5, -6414.0), (6589.5, -6424.0), (6586.5, -6432.0), (6585.0, -6438.0)]
    add_flat_strip(sc, shelf_pts, 2.45, "ParkGravelWarmDE", y_off=0.046, seg_max=2.2, skip_asphalt=True, min_y=138.6)
    # stepped flight S3: (6585.0,-6438.0) -> terrace SW corner (6584.4,-6470.0)
    s3_pts = [(6585.0, -6438.0), (6583.5, -6445.0), (6582.0, -6452.0), (6581.5, -6459.0), (6582.0, -6463.5),
              (6582.5, -6466.5), (6583.2, -6468.8), (6584.4, -6470.0)]
    add_step_flight(sc, s3_pts, n_steps=44, width=2.35, mat="StepConcreteDE", cap_mat="ParkGravelWarmDE", embed=0.68)
    # short terrace-side landing step onto the viewing terrace corner (terrace top 152.15)
    add_oriented_box(sc, 6584.9, -6470.3, 35.0, -0.55, 0.55, -1.05, 1.05, 151.35, 152.12, "SandstoneTrimDE", skip_bottom=True)
    # stepped flight S4: terrace south-west corner (6584.8,-6470.3) -> upper ridge (6550,-6454)
    s4_pts = [(6584.8, -6470.3), (6583.8, -6470.5), (6582.5, -6470.4), (6581.0, -6469.8), (6579.5, -6469.0),
              (6576.5, -6468.5), (6573.5, -6467.5), (6570.5, -6465.8), (6567.5, -6463.8), (6564.5, -6461.8),
              (6561.5, -6459.8), (6558.5, -6457.8), (6555.5, -6456.2), (6552.5, -6454.8), (6550.0, -6454.0)]
    add_step_flight(sc, s4_pts, n_steps=64, width=2.35, mat="StepConcreteDE", cap_mat="ParkGravelWarmDE", embed=0.68)
    # upper plateau gravel link (6550,-6454) -> (6542,-6475) toward Schoene Aussicht upper overlook
    plateau_pts = [(6550.0, -6454.0), (6548.0, -6460.0), (6546.0, -6466.0), (6544.0, -6471.0), (6542.0, -6475.0)]
    add_flat_strip(sc, plateau_pts, 2.45, "ParkGravelWarmDE", y_off=0.046, seg_max=2.2, skip_asphalt=True, min_y=140.0)
    # small stone viewpoint terrace + bench at upper ridge end (x 6542..6550, z -6462..-6452)
    add_oriented_box(sc, 6550.0, -6453.2, 28.0, -1.9, 1.9, 0.9, 2.1, 163.0, 163.66, "SandstoneTrimDE", skip_bottom=True)
    # trail furniture (benches & lanterns just clear of new path)
    for (bx, bz, byaw) in [(6589.5, -6428.5, 20.0), (6593.0, -6398.0, -8.0), (6548.5, -6449.0, 150.0)]:
        if 6487.0 <= bx <= 6634.0 and not sc.is_asphalt(bx, bz) and sc.ground_y(bx, bz) > 138.6:
            try:
                add_compact_park_bench(sc, (bx, bz), yaw=byaw, length=1.8)
                # Cycle 12 micro-polish: slim concrete footing pad under each trail bench frame
                add_oriented_box(sc, bx, bz, byaw, -1.12, 1.12, -0.34, 0.34, sc.ground_y(bx, bz) - 0.22, sc.ground_y(bx, bz) + 0.04, "StepConcreteDE")
            except Exception:
                pass
    for (lx_, lz_) in [(6596.5, -6360.0), (6555.5, -6451.5), (6544.5, -6466.0), (6600.9, -6362.5), (6598.2, -6391.0)]:
        if 6487.0 <= lx_ <= 6634.0 and not sc.is_asphalt(lx_, lz_) and sc.ground_y(lx_, lz_) > 138.6:
            add_sky_lantern(sc, lx_, lz_)
    # trail marker stones at switchback corners
    for (mx_, mz_) in [(6583.0, -6470.3), (6550.2, -6454.6), (6600.5, -6341.2)]:
        gy_m = sc.ground_y(mx_, mz_)
        lx, ly, lz = loc(sc, mx_, gy_m - 0.35, mz_)
        sc.mesh.add_cylinder_world(lx, ly, lz, lz + 1.05, 0.18, "SandstoneTrimDE", segs=6, cap_top=True)


# ---------------------------------------------------------------------------
# Sub-block 2: Suedstadt East, Parklokal, Mahnmal, Cascade, Hillside
# ---------------------------------------------------------------------------
def build_suedstadt_east(sc, gt):
    register_materials(sc)
    # Cycle 6/8: solid concrete & slate roofs -> reclaims ~244 KiB redundant PBR maps in east (keeps <= 3.15 MiB)
    _downgrade_pbr_to_solid(sc, "concrete_conc", (0.43, 0.43, 0.41), 0.86, 0.0, 0.15)
    _downgrade_pbr_to_solid(sc, "roof_slate_de", (0.22, 0.23, 0.25), 0.74, 0.0, 0.24)
    build_parklokal(sc)
    build_mahnmal(sc, 6622.0, -6436.0)
    build_cascade_steps(sc)
    build_hillside_trail_and_swale(sc)
    added = 0
    for idx, bld in enumerate(gt["buildings"]):
        if 6485.5 <= bld["cx"] < 6636.0 and -6520.5 <= bld["cz"] <= -6100.0:
            kw_b = {}
            if idx in (2, 6):
                # Cycle 5: unify small hillside sheds to plaster_warm + roof_slate (already loaded in east -> saves ~145 KiB maps)
                kw_b = {"wall_mat": "plaster_warm_de", "roof_mat": "roof_slate_de"}
            bh = kbk.add_lod2_building(sc, bld, gt["bbox"], idx=idx, **kw_b)
            if bh is not None:
                added += 1
                if idx in (2, 3, 7, 9, 16):
                    enrich_facade(sc, bh, idx, roof_type=("flat" if idx in (2, 3) else "hip"), dormers=(1 if idx == 9 else 0), chimneys=1)

    # ---- Hillside slope enrichment: footpaths, wild shrub thickets, basalt outcrops, benches ----
    # (a) Draped hillside footpaths (strictly off asphalt, skirting the steep slope)
    path_runs = [
        # Mid-slope terrace access & contour path near cascade
        [(6593.8, -6455.5), (6590.0, -6459.5), (6586.5, -6463.5), (6584.2, -6462.8)],
        # Upper hillside contour promenade (x 6500..6590, z -6430..-6390)
        [(6502.0, -6412.0), (6518.0, -6418.0), (6534.0, -6426.0), (6550.0, -6434.0), (6564.0, -6426.0), (6580.0, -6416.0), (6596.0, -6408.0)],
        # Connecting path from Parklokal / Auedamm up onto the hillside contour
        [(6604.0, -6342.0), (6592.0, -6360.0), (6582.0, -6378.0), (6572.0, -6394.0), (6564.0, -6412.0), (6550.0, -6434.0)],
    ]
    for pr in path_runs:
        add_flat_strip(sc, pr, 2.1, "ParkGravelDE", y_off=0.043, seg_max=2.5, skip_asphalt=True, min_y=138.6)

    # Path lanterns & benches along upper contour path
    for (bx, bz, byaw) in [(6534.0, -6429.5, 25.0), (6564.0, -6430.5, -15.0), (6588.0, -6419.5, 30.0)]:
        if 6487.0 <= bx <= 6634.0 and not sc.is_asphalt(bx, bz) and sc.ground_y(bx, bz) > 138.6:
            try:
                add_compact_park_bench(sc, (bx, bz), yaw=byaw, length=1.8)
                # Cycle 12 micro-polish: slim concrete footing pad under each contour-path bench frame
                add_oriented_box(sc, bx, bz, byaw, -1.12, 1.12, -0.34, 0.34, sc.ground_y(bx, bz) - 0.22, sc.ground_y(bx, bz) + 0.04, "StepConcreteDE")
            except Exception:
                pass
    for (lx_, lz_) in [(6518.0, -6414.5), (6550.0, -6429.5), (6580.0, -6411.5)]:
        if 6487.0 <= lx_ <= 6634.0 and not sc.is_asphalt(lx_, lz_) and sc.ground_y(lx_, lz_) > 138.6:
            add_sky_lantern(sc, lx_, lz_)

    # (b) Wild shrub thickets on steep hillside slopes (short alphaMode=MASK clumps, strictly clear of asphalt)
    def near_asphalt(wx, wz, rad=3.2):
        for ddx in (-rad, -rad * 0.5, 0.0, rad * 0.5, rad):
            for ddz in (-rad, -rad * 0.5, 0.0, rad * 0.5, rad):
                if sc.is_asphalt(wx + ddx, wz + ddz):
                    return True
        return False

    rng_sh = random.Random(5509)
    shrub_sites = [
        (6500.0, -6488.0), (6516.0, -6474.0), (6532.0, -6498.0), (6546.0, -6468.0),
        (6552.0, -6444.0), (6536.0, -6434.0), (6522.0, -6446.0), (6508.0, -6456.0),
        (6498.0, -6440.0), (6514.0, -6420.0), (6530.0, -6410.0), (6546.0, -6404.0),
        (6562.0, -6396.0), (6576.0, -6384.0), (6590.0, -6370.0), (6598.0, -6354.0),
        (6560.0, -6418.0), (6574.0, -6432.0), (6556.0, -6452.0), (6540.0, -6462.0),
        (6492.0, -6470.0), (6504.0, -6496.0), (6522.0, -6506.0), (6540.0, -6480.0),
        (6602.0, -6368.0), (6608.0, -6388.0), (6614.0, -6408.0), (6606.0, -6426.0),
        (6604.0, -6332.0), (6596.0, -6348.0), (6586.0, -6326.0), (6574.0, -6316.0),
        (6560.0, -6342.0), (6544.0, -6352.0), (6528.0, -6362.0), (6510.0, -6372.0),
    ]
    n_shrub = 0
    for si, (sx, sz) in enumerate(shrub_sites):
        if near_asphalt(sx, sz, 3.6):
            continue
        ang_sh = rng_sh.uniform(0.0, math.pi)
        seg_len = rng_sh.uniform(1.0, 1.4)
        pts_sh = []
        for k in (-0.5, 0.0, 0.5):
            px = sx + math.cos(ang_sh) * seg_len * k
            pz = sz + math.sin(ang_sh) * seg_len * k
            if 6487.0 <= px <= 6634.0 and -6518.0 <= pz <= -6101.5 and not near_asphalt(px, pz, 2.2):
                pts_sh.append((px, pz))
        if len(pts_sh) >= 2:
            ys_sh = [sc.ground_y(x, z) for x, z in pts_sh]
            if min(ys_sh) > 140.5 and (max(ys_sh) - min(ys_sh)) <= 0.28:
                try:
                    sc.add_hedge(pts_sh, height=rng_sh.uniform(1.15, 1.45), width=rng_sh.uniform(0.75, 0.95),
                                 style="wild_shrub_slope", seed=6100 + si * 7)
                    n_shrub += 1
                except Exception:
                    pass

    # (b2) Cycle 4/5: continuous contour-following wild shrub bands filling open hillside patches & closing grass slivers
    contour_bands = [
        [(6506.0, -6470.0), (6505.5, -6470.9), (6505.5, -6472.1), (6505.5, -6473.4), (6505.5, -6474.6), (6505.7, -6475.8), (6506.2, -6477.0), (6506.7, -6478.2), (6507.2, -6479.4)],
        [(6532.0, -6488.0), (6530.8, -6488.6), (6529.6, -6489.2), (6529.3, -6490.2), (6529.3, -6491.6), (6529.3, -6493.0), (6529.4, -6494.4), (6530.1, -6495.6), (6530.8, -6496.8)],
        [(6522.0, -6440.0), (6522.9, -6441.0), (6523.8, -6442.0), (6524.7, -6443.0), (6525.6, -6444.0), (6526.5, -6445.0), (6527.4, -6446.0), (6528.3, -6447.0), (6529.2, -6448.0)],
        [(6540.0, -6462.0), (6539.2, -6460.9), (6538.4, -6459.8), (6537.5, -6458.7), (6536.6, -6457.6), (6535.7, -6456.5), (6534.8, -6455.4), (6533.9, -6454.3), (6533.0, -6453.3)],
        [(6510.0, -6418.0), (6510.6, -6419.2), (6511.3, -6420.4), (6512.1, -6421.5), (6513.0, -6422.6), (6513.9, -6423.7), (6514.8, -6424.8), (6515.8, -6425.8), (6516.8, -6426.7)],
        [(6526.0, -6402.0), (6525.0, -6400.9), (6524.3, -6399.6), (6523.6, -6398.3), (6523.0, -6396.9), (6522.4, -6395.5), (6521.6, -6394.3), (6520.6, -6393.2), (6519.7, -6392.0)],
        [(6542.0, -6388.0), (6542.5, -6389.4), (6543.1, -6390.8), (6543.8, -6392.1), (6544.5, -6393.4), (6545.2, -6394.7), (6545.7, -6396.1), (6546.1, -6397.5), (6546.5, -6398.9)],
        [(6556.0, -6408.0), (6555.2, -6406.7), (6554.5, -6405.4), (6553.9, -6404.0), (6553.4, -6402.6), (6552.9, -6401.2), (6552.4, -6399.8), (6552.0, -6398.4), (6551.6, -6397.0)],
        [(6538.0, -6360.0), (6537.3, -6358.8), (6536.6, -6357.6), (6535.9, -6356.4), (6535.2, -6355.2), (6534.4, -6354.1), (6533.6, -6353.0), (6532.8, -6351.9), (6532.0, -6350.8)],
        [(6516.0, -6382.0), (6516.4, -6383.3), (6516.8, -6384.6), (6517.2, -6385.9), (6517.6, -6387.2), (6518.0, -6388.5), (6518.4, -6389.8), (6519.0, -6391.0), (6519.7, -6392.2)],
        [(6564.0, -6444.0), (6564.9, -6445.1), (6565.6, -6446.3), (6566.3, -6447.5), (6567.0, -6448.7), (6567.7, -6449.9), (6568.4, -6451.1), (6569.1, -6452.3), (6569.8, -6453.5)],
        [(6548.0, -6426.0), (6547.4, -6424.8), (6546.8, -6423.6), (6546.2, -6422.4), (6545.6, -6421.2), (6545.0, -6420.0), (6544.3, -6418.8), (6543.6, -6417.6), (6542.9, -6416.4)],
        [(6534.0, -6414.0), (6535.0, -6415.1), (6535.8, -6416.4), (6536.6, -6417.7), (6537.4, -6419.0), (6538.2, -6420.3), (6539.1, -6421.5), (6540.0, -6422.7), (6540.7, -6424.0)],
        # Cycle 5 gap-filling contour bands on the steepest hillside sections (closing thin grass slivers)
        [(6500.5, -6494.0), (6501.0, -6498.0), (6501.6, -6502.0), (6502.2, -6506.0), (6502.8, -6510.0)],
        [(6516.0, -6468.0), (6517.2, -6473.5), (6518.4, -6479.0), (6519.6, -6484.5)],
        [(6502.0, -6404.0), (6504.0, -6408.0), (6506.0, -6412.0), (6508.0, -6416.0)],
        [(6531.0, -6368.0), (6532.5, -6373.0), (6534.0, -6378.0), (6535.5, -6383.0)],
        [(6558.0, -6370.0), (6560.0, -6374.0), (6562.0, -6378.0), (6564.0, -6382.0)],
        [(6500.0, -6444.0), (6501.5, -6449.0), (6503.0, -6454.0), (6504.5, -6459.0)],
        [(6540.0, -6435.0), (6542.0, -6439.0), (6544.0, -6443.0), (6546.0, -6447.0)],
        [(6574.0, -6456.0), (6576.0, -6461.0), (6578.0, -6466.0), (6580.0, -6471.0)],
        [(6586.0, -6484.0), (6588.0, -6488.0), (6590.0, -6492.0)],
        [(6524.0, -6424.0), (6526.0, -6428.0), (6528.0, -6432.0)],
        [(6570.0, -6392.0), (6572.5, -6396.5), (6575.0, -6401.0)],
        [(6508.0, -6432.0), (6509.5, -6436.5), (6511.0, -6441.0)],
        [(6534.0, -6402.0), (6536.5, -6406.0), (6539.0, -6410.0)],
        # Cycle 7: upper-west hillside contour bands closing remaining broad grass patches near cascade top
        [(6516.0, -6450.0), (6520.0, -6453.0), (6524.0, -6456.0), (6528.0, -6459.0), (6532.0, -6462.0)],
        [(6542.0, -6470.0), (6544.5, -6476.0), (6546.0, -6478.0)],
        [(6514.0, -6500.0), (6518.0, -6507.0), (6522.0, -6514.0)],
        [(6534.0, -6496.0), (6538.0, -6502.0), (6542.0, -6508.0)],
        # Cycle 8: 2 short shrub ribbons closing last mid-upper-west lawn gaps
        [(6528.0, -6482.0), (6532.0, -6486.0), (6536.0, -6490.0), (6540.0, -6494.0)],
        [(6551.0, -6484.5), (6552.0, -6481.5), (6553.0, -6479.0), (6554.0, -6477.5)],
    ]
    rng_sh2 = random.Random(6601)
    cascade_a = (6566.0, -6496.0)
    cascade_b = (6620.0, -6452.0)
    guard_s3 = [(6585.0, -6438.0), (6582.0, -6452.0), (6582.0, -6463.5), (6584.4, -6470.0)]
    guard_s4 = [(6584.8, -6470.3), (6579.5, -6469.0), (6567.5, -6463.8), (6555.5, -6456.2), (6550.0, -6454.0)]
    guard_shelf = [(6600.8, -6341.0), (6599.0, -6354.0), (6597.5, -6368.0), (6595.5, -6400.0), (6589.5, -6424.0), (6585.0, -6438.0)]

    def _dist_poly(px, pz, poly):
        best_d = 1e9
        for i in range(len(poly) - 1):
            ax_, az_ = poly[i]
            bx_, bz_ = poly[i + 1]
            dx_, dz_ = bx_ - ax_, bz_ - az_
            L2 = dx_ * dx_ + dz_ * dz_
            t_ = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((px - ax_) * dx_ + (pz - az_) * dz_) / L2))
            best_d = min(best_d, math.hypot(px - (ax_ + dx_ * t_), pz - (az_ + dz_ * t_)))
        return best_d

    for bi_, band in enumerate(contour_bands):
        # filter band waypoints for asphalt/bounds, then emit wild shrub ribbon
        if bi_ >= 13:
            # gap-filler guard: keep clear of cascade & stepped trail flights
            if any(_dist_poly(x, z, [cascade_a, cascade_b]) < 4.4 or _dist_poly(x, z, guard_s3) < 2.6 or
                   _dist_poly(x, z, guard_s4) < 2.6 or _dist_poly(x, z, guard_shelf) < 2.4 for x, z in band):
                continue
        pts_b = [(x, z) for x, z in band if 6487.0 <= x <= 6634.0 and -6518.0 <= z <= -6101.5 and not sc.is_asphalt(x, z)]
        if len(pts_b) >= 2:
            try:
                add_wild_shrub_band(sc, pts_b, height=rng_sh2.uniform(1.42, 1.76), width=rng_sh2.uniform(1.28, 1.56),
                                    seed=640 + bi_ * 11, station=0.54)
                n_shrub += 1
            except Exception:
                pass
    # Lower-slope shrub clumps in the x 6560..6612, z -6410..-6325 zone (kept clear of new trail via distance filter)
    trail_ref = [(6600.8, -6341.0), (6600.5, -6348.0), (6597.5, -6368.0), (6595.5, -6400.0), (6589.5, -6424.0), (6585.0, -6438.0)]

    def _dist_trail_ref(px, pz):
        best = 1e9
        for i in range(len(trail_ref) - 1):
            ax_, az_ = trail_ref[i]
            bx_, bz_ = trail_ref[i + 1]
            dx_, dz_ = bx_ - ax_, bz_ - az_
            L2 = dx_ * dx_ + dz_ * dz_
            t_ = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((px - ax_) * dx_ + (pz - az_) * dz_) / L2))
            best = min(best, math.hypot(px - (ax_ + dx_ * t_), pz - (az_ + dz_ * t_)))
        return best

    low_shrub_sites = [
        (6594.0, -6376.0, 1), (6587.0, -6354.0, -1), (6579.0, -6340.0, 1), (6570.0, -6356.0, -1),
        (6562.0, -6376.0, 1), (6554.0, -6394.0, -1), (6584.0, -6392.0, 1), (6604.0, -6362.0, -1),
        (6590.0, -6410.0, 1), (6574.0, -6412.0, -1),
    ]
    for si_, (sx, sz, sgn_) in enumerate(low_shrub_sites):
        if near_asphalt(sx, sz, 3.4):
            continue
        if _dist_trail_ref(sx, sz) < 3.2:
            continue
        ang_sh = rng_sh2.uniform(0.2, 1.1)
        seg_len = rng_sh2.uniform(1.8, 2.8)
        pts_sh = []
        for k in (-0.5, 0.0, 0.5):
            px = sx + math.cos(ang_sh) * seg_len * k * sgn_
            pz = sz + math.sin(ang_sh) * seg_len * k * sgn_
            if 6487.0 <= px <= 6634.0 and -6518.0 <= pz <= -6300.0 and not near_asphalt(px, pz, 2.2) and _dist_trail_ref(px, pz) >= 2.6:
                pts_sh.append((px, pz))
        if len(pts_sh) >= 2:
            ys_sh = [sc.ground_y(x, z) for x, z in pts_sh]
            if min(ys_sh) > 139.2 and (max(ys_sh) - min(ys_sh)) <= 0.55:
                try:
                    add_wild_shrub_band(sc, pts_sh, height=rng_sh2.uniform(1.30, 1.62), width=rng_sh2.uniform(1.24, 1.50),
                                        seed=670 + si_ * 9, station=0.58)
                    n_shrub += 1
                except Exception:
                    pass

    # (b4) Cycle 6: 3 low contour shrub ribbons closing open grass patches between trail shelf & Parklokal swale banks
    lower_gap_bands = [
        [(6572.0, -6349.0), (6576.0, -6344.0), (6580.0, -6339.5), (6584.0, -6336.0), (6588.0, -6334.0)],
        [(6554.0, -6356.0), (6560.0, -6351.0), (6566.0, -6346.0), (6572.0, -6342.0)],
        [(6593.0, -6346.0), (6591.0, -6341.5), (6589.0, -6337.5), (6586.0, -6334.5)],
    ]
    swale_guard = [(6612.2, -6326.4), (6601.3, -6340.3), (6613.15, -6324.55)]
    for gi_, gband in enumerate(lower_gap_bands):
        pts_g = []
        for gx, gz in gband:
            if not (6487.0 <= gx <= 6634.0 and -6518.0 <= gz <= -6300.0):
                continue
            if near_asphalt(gx, gz, 2.2) or sc.is_asphalt(gx, gz):
                continue
            if _dist_trail_ref(gx, gz) < 2.6:
                continue
            # keep clear of swale bridge & Parklokal steps
            if min(math.hypot(gx - sx_, gz - sz_) for sx_, sz_ in swale_guard) < 5.4:
                continue
            if sc.ground_y(gx, gz) < 138.35:
                continue
            pts_g.append((gx, gz))
        if len(pts_g) >= 2:
            try:
                add_wild_shrub_band(sc, pts_g, height=rng_sh2.uniform(0.80, 1.10), width=rng_sh2.uniform(1.02, 1.26),
                                    seed=730 + gi_ * 7, station=0.58)
                n_shrub += 1
            except Exception:
                pass

    # (c) Weathered basalt boulders & larger outcrop clusters on hillside slopes
    rock_sites = [
        (6516.0, -6482.0), (6534.0, -6468.0), (6552.0, -6456.0), (6512.0, -6448.0), (6528.0, -6494.0),
        (6548.0, -6496.0), (6514.0, -6420.0), (6530.0, -6405.0), (6546.0, -6398.0), (6560.0, -6408.0),
        (6574.0, -6388.0), (6588.0, -6370.0), (6570.0, -6350.0), (6552.0, -6360.0), (6530.0, -6370.0),
        (6512.0, -6384.0), (6556.0, -6468.0), (6540.0, -6444.0), (6560.0, -6436.0), (6582.0, -6420.0),
        # Cycle 3 legacy sites retained (smaller outcrops)
        (6506.0, -6462.0), (6524.0, -6480.0), (6542.0, -6492.0), (6538.0, -6450.0),
        (6548.0, -6436.0), (6530.0, -6422.0), (6514.0, -6406.0), (6572.0, -6392.0),
        (6500.0, -6484.0), (6518.0, -6496.0), (6496.0, -6450.0), (6580.0, -6408.0),
        # Cycle 6: boulder clusters along the lower swale/trail slope
        (6578.0, -6342.0), (6564.0, -6349.0), (6569.0, -6340.0),
        # Cycle 7: upper-west slope boulder outcrops near cascade top
        (6530.0, -6464.0), (6536.0, -6492.0), (6524.0, -6508.0), (6544.0, -6472.0),
        # Cycle 8: boulder clusters at the two mid-upper-west lawn gaps
        (6544.0, -6478.0), (6534.0, -6484.0),
    ]
    rng_rk = random.Random(7711)
    n_rock = 0
    for ri_s, (rx, rz) in enumerate(rock_sites):
        if not (6488.0 <= rx <= 6633.0 and -6517.0 <= rz <= -6102.0):
            continue
        if sc.is_asphalt(rx, rz):
            continue
        gy = sc.ground_y(rx, rz)
        if gy < 139.5:
            continue
        big = (ri_s < 20)   # Cycle 4 bigger outcrop clusters (20 sites)
        n_piece = rng_rk.randint(4, 5) if big else rng_rk.randint(2, 3)
        spread = 1.75 if big else 1.1
        for bi in range(n_piece):
            ox = rx + rng_rk.uniform(-spread, spread)
            oz = rz + rng_rk.uniform(-spread, spread)
            if sc.is_asphalt(ox, oz) or not (6488.0 <= ox <= 6633.0 and -6517.0 <= oz <= -6102.0):
                continue
            gy_b = sc.ground_y(ox, oz)
            if big:
                rad = rng_rk.uniform(0.55, 1.25) if bi < 2 else rng_rk.uniform(0.38, 0.85)
                h_rk = rng_rk.uniform(0.65, 1.25) if bi < 2 else rng_rk.uniform(0.4, 0.85)
            else:
                rad = rng_rk.uniform(0.42, 0.88)
                h_rk = rng_rk.uniform(0.45, 0.95)
            lx, ly, lz = loc(sc, ox, gy_b - 0.60, oz)
            # weathered basalt column/block (5-sided prism + cap); twin offset chunk for big clusters
            sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.60 + h_rk, rad, "BoulderBasaltDE", segs=5, cap_top=True)
            if big and bi < 1:
                lx2, ly2, lz2 = loc(sc, ox + rng_rk.uniform(-0.55, 0.55), gy_b - 0.55, oz + rng_rk.uniform(-0.55, 0.55))
                sc.mesh.add_cylinder_world(lx2, ly2, lz2, lz2 + 0.50 + h_rk * 0.72, rad * 0.62, "BoulderBasaltDE", segs=5, cap_top=True)
            n_rock += 1

    # (c2) Cycle 4 east-block streetscape accents along Auedamm / park edge: lanterns, wayfinding signs, raised beds
    for (lx_, lz_) in [(6633.0, -6301.0), (6610.0, -6340.0), (6596.0, -6308.0), (6630.0, -6334.0)]:
        if 6487.0 <= lx_ <= 6634.0 and not sc.is_asphalt(lx_, lz_):
            add_sky_lantern(sc, lx_, lz_)
    for wi_, (wwx, wwz, wyaw, wtxt, wbg) in enumerate([
        (6626.0, -6300.0, 135.0, "KARLSAUE", (26, 82, 54)),
        (6602.5, -6314.0, 45.0, "SCHOENE AUSSICHT", (28, 70, 58)),
        (6624.0, -6296.0, 225.0, "NEUE GALERIE", (70, 34, 30)),
    ]):
        seg_bg = (wbg[0], wbg[1], wbg[2])
        blades = [(wtxt, wyaw, seg_bg), (("HESSENKAMPFBAHN" if wi_ % 2 == 0 else "KARLSAUE"), (wyaw + 180.0) % 360.0, (24, 56, 48) if wi_ % 2 == 0 else (26, 82, 54))]
        add_wayfinding_sign(sc, wwx, wwz, main_text=wtxt, bg_rgb=seg_bg, blades=blades)
    for bi_, (bwx, bwz, bfm) in enumerate([
        (6632.0, -6291.0, "BedFlowerRedDE"), (6621.0, -6292.0, "BedFlowerGoldDE"), (6610.0, -6294.0, "BedFlowerVioletDE"),
        (6628.0, -6338.0, "BedFlowerGoldDE"), (6598.0, -6336.0, "BedFlowerRedDE"), (6604.0, -6326.0, "BedFlowerVioletDE"),
    ]):
        try:
            add_raised_bed(sc, bwx, bwz, yaw_deg=135.0, length=2.7, width=1.42, seed=100 + bi_, flower_mat=bfm)
        except Exception:
            pass

    # (d) Park skyline & hillside mixed native trees (larger set: ~45+ trees, 0 baked)
    tree_pts = [
        (6502.0, -6430.0, "oak"), (6526.0, -6408.0, "linden"),
        (6540.0, -6458.0, "oak"), (6556.0, -6472.0, "linden"),
        (6582.0, -6396.0, "linden"), (6602.0, -6372.0, "oak"),
        (6630.0, -6468.0, "oak"), (6628.0, -6524.0, "linden"),
        (6562.0, -6512.0, "oak"), (6586.0, -6528.0, "linden"),
        (6518.0, -6346.0, "linden"), (6544.0, -6368.0, "oak"),
        (6568.0, -6404.0, "linden"), (6596.0, -6444.0, "birch"),
        (6612.0, -6354.0, "linden"), (6630.0, -6392.0, "oak"),
        (6574.0, -6308.0, "linden"), (6598.0, -6302.0, "linden"),
        (6522.0, -6504.0, "birch"), (6600.0, -6412.0, "oak"),
        # Added Cycle 3 hillside & slope panorama trees
        (6498.0, -6472.0, "linden"), (6512.0, -6492.0, "oak"), (6532.0, -6482.0, "birch"),
        (6518.0, -6456.0, "linden"), (6544.0, -6446.0, "oak"), (6532.0, -6428.0, "linden"),
        (6506.0, -6438.0, "oak"), (6498.0, -6412.0, "linden"), (6524.0, -6392.0, "oak"),
        (6540.0, -6380.0, "birch"), (6556.0, -6392.0, "linden"), (6570.0, -6380.0, "oak"),
        (6586.0, -6364.0, "linden"), (6598.0, -6344.0, "oak"), (6584.0, -6328.0, "birch"),
        (6568.0, -6324.0, "linden"), (6556.0, -6340.0, "oak"), (6538.0, -6352.0, "linden"),
        (6522.0, -6362.0, "oak"), (6506.0, -6376.0, "birch"), (6550.0, -6422.0, "linden"),
        (6574.0, -6416.0, "oak"), (6590.0, -6402.0, "linden"), (6604.0, -6422.0, "oak"),
        (6620.0, -6456.0, "linden"), (6608.0, -6476.0, "oak"),
        # Cycle 4: hillside crown & slope infill trees (larger mixed woodland canopy)
        (6540.0, -6496.0, "linden"), (6556.0, -6488.0, "oak"), (6568.0, -6474.0, "linden"),
        (6512.0, -6464.0, "oak"), (6558.0, -6454.0, "birch"), (6528.0, -6442.0, "linden"),
        (6546.0, -6432.0, "oak"), (6560.0, -6418.0, "linden"), (6576.0, -6402.0, "oak"),
        (6516.0, -6404.0, "birch"), (6532.0, -6398.0, "linden"), (6548.0, -6390.0, "oak"),
        (6562.0, -6378.0, "linden"), (6578.0, -6362.0, "birch"), (6524.0, -6384.0, "linden"),
        (6508.0, -6398.0, "oak"), (6564.0, -6482.0, "linden"),
    ]
    placed = []
    for ti, (tx, tz, sp) in enumerate(tree_pts):
        if not (6486.5 <= tx <= 6634.5 and -6519.0 <= tz <= -6101.0):
            continue
        if sc.is_asphalt(tx, tz):
            continue
        if sc.ground_y(tx, tz) < 138.6:
            continue
        if any(math.hypot(tx - px, tz - pz) < 6.8 for px, pz in placed):
            continue
        placed.append((tx, tz))
        sc.add_tree((tx, tz), species=sp, scale=0.95 + 0.06 * (ti % 3), yaw_deg=(ti * 79 + 23) % 360, name=f"east_tree_{ti}")
    print(f"[ks009] east/parklokal block buildings={added} trees={len(placed)} shrubs={n_shrub} rocks={n_rock}")


# ---------------------------------------------------------------------------
# Sub-block 3: Hessenkampfbahn Hero Stadium (true DOP oval: center 6686,-6234, yaw 30 deg)
# ---------------------------------------------------------------------------
def add_sculpted_flag(sc, fx, fz, y_top, fl_len, fl_h, fu_x, fu_z, phase=0.0, n_col=9, n_row=6, ripple=0.24):
    """Cycle 5: sculpted 3D cloth flag (red/white bands, multi-segment sinusoidal ripple, sunlit highlights, double layer)."""
    n_col = max(2, int(n_col))
    n_row = max(2, int(n_row))
    rl = math.hypot(fu_x, fu_z) or 1.0
    fu_x, fu_z = fu_x / rl, fu_z / rl
    fw_x, fw_z = -fu_z, fu_x
    sun_w = (0.36, 0.80, 0.48)
    sl = math.sqrt(sum(v * v for v in sun_w)) or 1.0
    sun_w = tuple(v / sl for v in sun_w)
    grid = []
    for j in range(n_row + 1):
        v = j / float(n_row)
        row = []
        for i in range(n_col + 1):
            u = i / float(n_col)
            env = u ** 0.85
            w = (ripple * math.sin(u * math.pi * 2.15 * 1.15 - 0.25 + phase + 0.55 * v)
                 + ripple * 0.24 * math.sin(u * math.pi * 2.15 * 3.05 + 0.7 + phase * 1.6 - 0.8 * v)) * env
            droop = -(ripple * 0.55) * (u ** 1.85) - (ripple * 0.14) * env * math.sin(u * 9.0 + v * 2.2 + phase)
            wx = fx + fu_x * fl_len * u + fw_x * w
            wz = fz + fu_z * fl_len * u + fw_z * w
            wy = y_top - v * fl_h + droop
            row.append((wx, wy, wz))
        grid.append(row)
    half = n_row // 2
    for j in range(n_row):
        v_mid = (j + 0.5) / float(n_row)
        band_red = (j < half) if (n_row % 2 == 0) else (v_mid < 0.5)
        for i in range(n_col):
            p00 = grid[j][i]
            p10 = grid[j][i + 1]
            p11 = grid[j + 1][i + 1]
            p01 = grid[j + 1][i]
            e1 = (p10[0] - p00[0], p10[1] - p00[1], p10[2] - p00[2])
            e2 = (p01[0] - p00[0], p01[1] - p00[1], p01[2] - p00[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            nx, ny, nz = nx / nl, ny / nl, nz / nl
            lit = nx * sun_w[0] + ny * sun_w[1] + nz * sun_w[2]
            hi = (lit > 0.22) or ((i % 3 == 1) and (lit > -0.08)) or ((v_mid < 0.06) and band_red)
            if band_red:
                mat = "FlagRedHiDE" if hi else "FlagRedDE"
            else:
                mat = "FlagWhiteHiDE" if hi else "FlagWhiteDE"
            off = 0.010 if ripple >= 0.15 else 0.005
            pf = [(p[0] + nx * off, p[1] + ny * off, p[2] + nz * off) for p in (p00, p10, p11, p01)]
            pb = [(p[0] - nx * off, p[1] - ny * off, p[2] - nz * off) for p in (p00, p10, p11, p01)]
            quad_facing(sc, pf, mat, out_w=(nx, ny, nz))
            quad_facing(sc, pb, mat, out_w=(-nx, -ny, -nz))


def build_hessenkampfbahn(sc, gt):
    register_materials(sc)
    # Cycle 6: clubhouse plinth cap lip uses solid granite -> reclaims ~60 KiB redundant granite tile maps from hero
    _downgrade_pbr_to_solid(sc, "granite_de", (0.29, 0.29, 0.30), 0.76, 0.02, 0.30)
    cx, cz = 6686.0, -6234.0
    yaw_deg = 30.0
    Lh = 23.0
    R_out = 14.2
    track_w = 6.0
    R_in = R_out - track_w  # 8.2
    ang = math.radians(yaw_deg)
    ux, uz = math.cos(ang), math.sin(ang)
    vx, vz = -uz, ux

    def SP(s, q):
        return (cx + s * ux + q * vx, cz + s * uz + q * vz)

    def SG(s, q):
        x, z = SP(s, q)
        return sc.ground_y(x, z)

    # Fine capsule tessellation (verified max FSB terrain bulge <= 4.48 cm -> +0.072m track / +0.064m pitch keeps 100% clear!)
    N_side = 44
    N_arc = 32
    N_rt = 16
    N_rp = 22
    Y_TRACK = 0.072
    Y_PITCH = 0.062
    Y_LINE = 0.084
    Y_PLINE = 0.074

    def pt_side(s, sgn, q_abs):
        return SP(s, sgn * q_abs)

    def pt_arc(sgn_s, a, r):
        return SP(sgn_s * Lh + r * math.cos(a), r * math.sin(a))

    # Helper to emit terrain-conforming quad with exact world grid
    def emit_up_quad(qpts_wxz, y_off, mat, uv_scale=None):
        if any(sc.is_asphalt(x, z) for x, z in qpts_wxz):
            return
        wp = [(x, sc.ground_y(x, z) + y_off, z) for x, z in qpts_wxz]
        quad_facing(sc, wp, mat, force_up=True, uv_scale=uv_scale)

    # ---- 1. Fine terrain-conforming terracotta track ring (6 lanes) ----
    inwards = [track_w * k / N_rt for k in range(N_rt + 1)]
    for sgn in (1.0, -1.0):
        for k in range(N_side):
            s0 = -Lh + 2.0 * Lh * k / N_side
            s1 = -Lh + 2.0 * Lh * (k + 1) / N_side
            for r in range(N_rt):
                q0 = R_out - inwards[r]
                q1 = R_out - inwards[r + 1]
                qp = [pt_side(s0, sgn, q0), pt_side(s1, sgn, q0),
                      pt_side(s1, sgn, q1), pt_side(s0, sgn, q1)]
                emit_up_quad(qp, Y_TRACK, "TrackTerracottaDE")
    for sgn_s in (1.0, -1.0):
        for k in range(N_arc):
            if sgn_s > 0:
                a0 = math.pi * 0.5 - math.pi * k / N_arc
                a1 = math.pi * 0.5 - math.pi * (k + 1) / N_arc
            else:
                a0 = -math.pi * 0.5 - math.pi * k / N_arc
                a1 = -math.pi * 0.5 - math.pi * (k + 1) / N_arc
            for r in range(N_rt):
                r0 = R_out - inwards[r]
                r1 = R_out - inwards[r + 1]
                qp = [pt_arc(sgn_s, a0, r0), pt_arc(sgn_s, a1, r0),
                      pt_arc(sgn_s, a1, r1), pt_arc(sgn_s, a0, r1)]
                emit_up_quad(qp, Y_TRACK, "TrackTerracottaDE")

    # ---- 2. Outer buried curb skirt around full oval perimeter (zero levitation / floating edge) ----
    curb_w = 0.34
    r_curb_in = R_out - 0.02
    r_curb_out = R_out + curb_w
    # Straight side curbs + arc curbs as grounded boxes / quads
    for sgn in (1.0, -1.0):
        for k in range(N_side):
            s0 = -Lh + 2.0 * Lh * k / N_side
            s1 = -Lh + 2.0 * Lh * (k + 1) / N_side
            qp_t = [pt_side(s0, sgn, r_curb_in), pt_side(s1, sgn, r_curb_in),
                    pt_side(s1, sgn, r_curb_out), pt_side(s0, sgn, r_curb_out)]
            emit_up_quad(qp_t, Y_TRACK + 0.012, "TrackRimStoneDE")
            # outer buried skirt wall
            pA, pB = pt_side(s0, sgn, r_curb_out), pt_side(s1, sgn, r_curb_out)
            yA = sc.ground_y(*pA) + Y_TRACK + 0.015
            yB = sc.ground_y(*pB) + Y_TRACK + 0.015
            quad_facing(sc, [(pA[0], yA - 0.55, pA[1]), (pB[0], yB - 0.55, pB[1]),
                             (pB[0], yB, pB[1]), (pA[0], yA, pA[1])],
                        "TrackRimStoneDE", out_w=(vx * sgn, 0.0, vz * sgn))
    for sgn_s in (1.0, -1.0):
        for k in range(N_arc):
            if sgn_s > 0:
                a0 = math.pi * 0.5 - math.pi * k / N_arc
                a1 = math.pi * 0.5 - math.pi * (k + 1) / N_arc
            else:
                a0 = -math.pi * 0.5 - math.pi * k / N_arc
                a1 = -math.pi * 0.5 - math.pi * (k + 1) / N_arc
            qp_t = [pt_arc(sgn_s, a0, r_curb_in), pt_arc(sgn_s, a1, r_curb_in),
                    pt_arc(sgn_s, a1, r_curb_out), pt_arc(sgn_s, a0, r_curb_out)]
            emit_up_quad(qp_t, Y_TRACK + 0.012, "TrackRimStoneDE")
            pA, pB = pt_arc(sgn_s, a0, r_curb_out), pt_arc(sgn_s, a1, r_curb_out)
            yA = sc.ground_y(*pA) + Y_TRACK + 0.015
            yB = sc.ground_y(*pB) + Y_TRACK + 0.015
            am = 0.5 * (a0 + a1)
            out_w = (math.cos(am) * ux + math.sin(am) * vx, 0.0, math.cos(am) * uz + math.sin(am) * vz)
            quad_facing(sc, [(pA[0], yA - 0.55, pA[1]), (pB[0], yB - 0.55, pB[1]),
                             (pB[0], yB, pB[1]), (pA[0], yA, pA[1])],
                        "TrackRimStoneDE", out_w=out_w)

    # ---- 3. Crisp 6-lane white track dividers & inner/outer borders ----
    lane_offs = [0.22, 1.0, 2.0, 3.0, 4.0, 5.0, 5.78]
    for ro in lane_offs:
        rr = R_out - ro   # radial / lateral distance from track centreline (lane 1 inner border .. outer border)
        hw_l = 0.085 if ro in (0.22, 5.78) else 0.055
        for sgn in (1.0, -1.0):
            for k in range(N_side):
                s0 = -Lh + 2.0 * Lh * k / N_side
                s1 = -Lh + 2.0 * Lh * (k + 1) / N_side
                qp = [pt_side(s0, sgn, rr - hw_l), pt_side(s1, sgn, rr - hw_l),
                      pt_side(s1, sgn, rr + hw_l), pt_side(s0, sgn, rr + hw_l)]
                emit_up_quad(qp, Y_LINE, "PitchLineWhiteDE")
        for sgn_s in (1.0, -1.0):
            for k in range(N_arc):
                if sgn_s > 0:
                    a0 = math.pi * 0.5 - math.pi * k / N_arc
                    a1 = math.pi * 0.5 - math.pi * (k + 1) / N_arc
                else:
                    a0 = -math.pi * 0.5 - math.pi * k / N_arc
                    a1 = -math.pi * 0.5 - math.pi * (k + 1) / N_arc
                qp = [pt_arc(sgn_s, a0, rr - hw_l), pt_arc(sgn_s, a1, rr - hw_l),
                      pt_arc(sgn_s, a1, rr + hw_l), pt_arc(sgn_s, a0, rr + hw_l)]
                emit_up_quad(qp, Y_LINE, "PitchLineWhiteDE")

    # Trackside lane-number / turn marker chips on outer kerb every ~15 deg (small painted plaques + low kerb bollards)
    for k in range(24):
        ang_k = 2.0 * math.pi * k / 24.0 + 0.13
        # marker sits on outer rim (r = R_out + 0.17) in world, upright low white/red post
        for sgn_s, aa in ((1.0, ang_k), (-1.0, ang_k)):
            r_m = R_out + 0.17
            px, pz = SP(sgn_s * Lh + r_m * math.cos(aa), r_m * math.sin(aa))
            if sc.is_asphalt(px, pz):
                continue
            gy_m = sc.ground_y(px, pz)
            lx, ly, lz = loc(sc, px, gy_m + Y_TRACK, pz)
            # small low painted marker chip (white cap + track-red base) using cylinder
            sc.mesh.add_cylinder_world(lx, ly, lz - 0.05, lz + 0.30, 0.075, "PitchLineWhiteDE", segs=6, cap_top=True)
            sc.mesh.add_cylinder_world(lx, ly, lz + 0.30, lz + 0.38, 0.055, "FlagRedDE", segs=6, cap_top=True)
    for sgn in (-1.0, 1.0):
        for si_, ss in enumerate([-8.0, 8.0, 16.0]):
            px, pz = SP(ss, sgn * (R_out + 0.17))
            if sc.is_asphalt(px, pz):
                continue
            gy_m = sc.ground_y(px, pz)
            lx, ly, lz = loc(sc, px, gy_m + Y_TRACK, pz)
            sc.mesh.add_cylinder_world(lx, ly, lz - 0.05, lz + 0.38, 0.08, "PitchLineWhiteDE", segs=6, cap_top=True)

    # ---- 4. Fine terrain-conforming turf pitch infield (rect + semicircle caps) ----
    # Subtle mown-stripe alternate bands for crisp football pitch look
    q_vals = [-R_in + 2.0 * R_in * j / N_rp for j in range(N_rp + 1)]
    for k in range(N_side):
        s0 = -Lh + 2.0 * Lh * k / N_side
        s1 = -Lh + 2.0 * Lh * (k + 1) / N_side
        for j in range(N_rp):
            qp = [SP(s0, q_vals[j]), SP(s1, q_vals[j]),
                  SP(s1, q_vals[j + 1]), SP(s0, q_vals[j + 1])]
            mat_t = "TurfPitchDE" if (k // 2) % 2 == 0 else "TurfPitchStripeDE"
            emit_up_quad(qp, Y_PITCH, mat_t)
    for sgn_s in (1.0, -1.0):
        for k in range(N_arc):
            if sgn_s > 0:
                a0 = math.pi * 0.5 - math.pi * k / N_arc
                a1 = math.pi * 0.5 - math.pi * (k + 1) / N_arc
            else:
                a0 = -math.pi * 0.5 - math.pi * k / N_arc
                a1 = -math.pi * 0.5 - math.pi * (k + 1) / N_arc
            for j in range(N_rp):
                r0 = R_in * j / N_rp
                r1 = R_in * (j + 1) / N_rp
                qp = [pt_arc(sgn_s, a0, r0), pt_arc(sgn_s, a1, r0),
                      pt_arc(sgn_s, a1, r1), pt_arc(sgn_s, a0, r1)]
                mat_t = "TurfPitchDE" if j % 2 == 0 else "TurfPitchStripeDE"
                emit_up_quad(qp, Y_PITCH, mat_t)

    # ---- 5. Crisp pitch markings (subdivided so zero terrain clipping) ----
    def pitch_line(p0, p1, w=0.13):
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 0.05:
            return
        ns = max(1, int(math.ceil(L / 1.6)))
        nx, nz = -dz / L * w * 0.5, dx / L * w * 0.5
        for i in range(ns):
            t0, t1 = i / float(ns), (i + 1) / float(ns)
            aX, aZ = p0[0] + dx * t0, p0[1] + dz * t0
            bX, bZ = p0[0] + dx * t1, p0[1] + dz * t1
            pts = [(aX + nx, aZ + nz), (bX + nx, bZ + nz),
                   (bX - nx, bZ - nz), (aX - nx, aZ - nz)]
            emit_up_quad(pts, Y_PLINE, "PitchLineWhiteDE")

    ph_l = Lh + R_in - 1.4   # 29.8
    ph_w = R_in - 1.25      # 6.95
    pitch_line(SP(-ph_l, -ph_w), SP(-ph_l, ph_w), 0.14)
    pitch_line(SP(ph_l, -ph_w), SP(ph_l, ph_w), 0.14)
    pitch_line(SP(-ph_l, -ph_w), SP(ph_l, -ph_w), 0.14)
    pitch_line(SP(-ph_l, ph_w), SP(ph_l, ph_w), 0.14)
    pitch_line(SP(0.0, -ph_w), SP(0.0, ph_w), 0.14)
    for k in range(36):
        a0, a1 = 2.0 * math.pi * k / 36, 2.0 * math.pi * (k + 1) / 36
        pitch_line(SP(5.8 * math.cos(a0), 5.8 * math.sin(a0)),
                   SP(5.8 * math.cos(a1), 5.8 * math.sin(a1)), 0.12)
    for sign in (-1.0, 1.0):
        gx0 = sign * ph_l
        gx1 = sign * (ph_l - 4.6)
        pitch_line(SP(gx0, -ph_w * 0.74), SP(gx1, -ph_w * 0.74), 0.12)
        pitch_line(SP(gx0, ph_w * 0.74), SP(gx1, ph_w * 0.74), 0.12)
        pitch_line(SP(gx1, -ph_w * 0.74), SP(gx1, ph_w * 0.74), 0.12)
        # penalty spot
        spot_xz = SP(sign * (ph_l - 7.2), 0.0)
        spot_c = [SP(sign * (ph_l - 7.2) + 0.18 * math.cos(2 * math.pi * ks_ / 8),
                     0.18 * math.sin(2 * math.pi * ks_ / 8)) for ks_ in range(8)]
        for ks_ in range(8):
            emit_up_quad([spot_xz, spot_c[ks_], spot_c[(ks_ + 1) % 8], spot_xz], Y_PLINE, "PitchLineWhiteDE")
        # goal frame
        gy_g = SG(gx0, 0.0) + Y_PITCH
        for side in (-2.6, 2.6):
            px, pz = SP(gx0, side)
            add_box_world_xz(sc, px - 0.08, pz - 0.08, px + 0.08, pz + 0.08, gy_g - 0.3, gy_g + 2.44, "WhiteFrameDE")
        pA, pB = SP(gx0, -2.6), SP(gx0, 2.6)
        add_beam(sc, (pA[0], gy_g + 2.44, pA[1]), (pB[0], gy_g + 2.44, pB[1]), 0.12, 0.12, "WhiteFrameDE")
        # goal net side posts & back struts
        for side in (-2.6, 2.6):
            p1 = SP(gx0, side)
            p2 = SP(gx0 + sign * 1.4, side * 0.85)
            add_beam(sc, (p1[0], gy_g, p1[1]), (p2[0], gy_g, p2[1]), 0.055, 0.055, "WhiteFrameDE")
            add_beam(sc, (p1[0], gy_g + 2.4, p1[1]), (p2[0], gy_g, p2[1]), 0.045, 0.045, "WhiteFrameDE")
            # subtle net mesh bars
            for kn in (-1.0, 0.0, 1.0):
                pn = SP(gx0, side * kn)
                pnb = SP(gx0 + sign * 1.25, side * (0.3 + 0.55 * kn))
                add_beam(sc, (pn[0], gy_g + 0.1, pn[1]), (pnb[0], gy_g + 2.2, pnb[1]), 0.025, 0.025, "PitchLineWhiteDE")

    # Finish line + gantry on SW straight at s=0
    gl_p0, gl_p1 = SP(-0.16, R_in + 0.3), SP(0.16, R_in + 0.3)
    emit_up_quad([gl_p0, gl_p1, SP(0.16, R_out - 0.3), SP(-0.16, R_out - 0.3)], Y_LINE + 0.008, "PitchLineWhiteDE")
    gq_in, gq_out = R_in - 1.0, R_out + 1.1
    g_posts = []
    for gq in (gq_in, gq_out):
        px, pz = SP(0.0, gq)
        gy_p = sc.ground_y(px, pz)
        add_box_world_xz(sc, px - 0.12, pz - 0.12, px + 0.12, pz + 0.12, gy_p - 0.5, gy_p + 4.65, "WhiteFrameDE")
        g_posts.append((px, gy_p + 4.55, pz))
    gA, gB = g_posts[0], g_posts[1]
    add_beam(sc, gA, gB, 0.16, 0.26, "WhiteFrameDE")
    sign_tex = sc.mat_bank.make_shop_sign_tex("HESSENKAMPFBAHN 1926", bg_rgb=(22, 62, 44), fg_rgb=(240, 236, 214))
    gmid = (0.5 * (gA[0] + gB[0]), 0.5 * (gA[1] + gB[1]) - 0.12, 0.5 * (gA[2] + gB[2]))
    rdir = (gB[0] - gA[0], 0.0, gB[2] - gA[2])
    nrm = (-vx, 0.0, -vz)
    add_sign_quad(sc, gmid, rdir, nrm, 5.4, 1.1, sign_tex)
    add_sign_quad(sc, gmid, rdir, (-nrm[0], 0.0, -nrm[2]), 5.4, 1.1, sign_tex)

    # ---- 6. Grandstand (SW +v side): 8 concrete tiers with timber benches & steel rails ----
    n_tiers = 8
    step_d = 0.96
    q_front = R_out + 1.45
    s_std0, s_std1 = -21.0, 21.0
    stand_gy = max(SG(s, q_front + k * step_d) for s in (-20.0, -10.0, 0.0, 10.0, 20.0) for k in range(n_tiers + 1))
    y_st0 = stand_gy
    y_bot = stand_gy - 2.6
    n_seg = 7
    for ti in range(n_tiers):
        qa = q_front + ti * step_d
        qb = qa + step_d
        y_top = y_st0 - 0.30 + 0.42 * (ti + 1)
        for k in range(n_seg):
            sa = s_std0 + (s_std1 - s_std0) * k / n_seg
            sb = s_std0 + (s_std1 - s_std0) * (k + 1) / n_seg
            corners = [SP(sa, qa), SP(sb, qa), SP(sb, qb), SP(sa, qb)]
            if any(sc.is_asphalt(x, z) for x, z in corners):
                continue
            add_oriented_box(sc, cx, cz, yaw_deg, sa, sb, qa, qb, y_bot, y_top, "StepConcreteDE")
        # timber bench planks on each tread (2 rows)
        y_seat = y_top + 0.06
        for bq in (qa + 0.32, qa + 0.62):
            add_oriented_box(sc, cx, cz, yaw_deg, s_std0 + 0.6, s_std1 - 0.6, bq, bq + 0.17, y_top + 0.02, y_seat + 0.38, "FurnDE_Timber")
        # front lip nosing
        add_oriented_box(sc, cx, cz, yaw_deg, s_std0, s_std1, qa - 0.04, qa + 0.10, y_top - 0.42, y_top + 0.02, "StepConcreteDE")
    # Grandstand side cheek walls & front wall
    for sa in (s_std0 - 0.35, s_std1 + 0.05):
        add_oriented_box(sc, cx, cz, yaw_deg, sa, sa + 0.32, q_front - 0.05, q_front + n_tiers * step_d + 0.2,
                         y_bot - 0.2, y_st0 - 0.30 + 0.42 * n_tiers + 1.05, "StepConcreteDE")
    # Aisle handrails (3 aisles) + continuous rear rail
    for sa_ in (-14.0, 0.0, 14.0):
        for ti in range(n_tiers):
            qa = q_front + ti * step_d + 0.05
            y_top = y_st0 - 0.30 + 0.42 * (ti + 1)
            px, pz = SP(sa_, qa)
            add_box_world_xz(sc, px - 0.035, pz - 0.035, px + 0.035, pz + 0.035, y_top, y_top + 0.98, "DarkMetalFrameDE")
            if ti < n_tiers - 1:
                p1 = SP(sa_, q_front + (ti + 1) * step_d + 0.05)
                p0 = SP(sa_, qa)
                add_beam(sc, (p0[0], y_top + 0.96, p0[1]), (p1[0], y_top + 0.96 + 0.42, p1[1]), 0.06, 0.06, "DarkMetalFrameDE")
            if ti == 0:
                add_box_world_xz(sc, px - 0.035, pz - 0.035, px + 0.035, pz + 0.035, y_bot, y_top, "DarkMetalFrameDE")
    # Rear balustrade along back of grandstand
    q_back = q_front + n_tiers * step_d + 0.12
    y_back = y_st0 - 0.30 + 0.42 * n_tiers
    n_posts = 11
    prev_r = None
    for k in range(n_posts):
        sa = s_std0 + (s_std1 - s_std0) * k / (n_posts - 1)
        px, pz = SP(sa, q_back)
        add_box_world_xz(sc, px - 0.05, pz - 0.05, px + 0.05, pz + 0.05, y_back, y_back + 1.08, "DarkMetalFrameDE")
        top = (px, y_back + 1.04, pz)
        if prev_r is not None:
            add_beam(sc, prev_r, top, 0.07, 0.07, "DarkMetalFrameDE")
        prev_r = top

    # ---- 6b. Cycle 5: slim cantilevered steel + corrugated metal canopy roof over the 8-tier grandstand ----
    r_s0, r_s1 = s_std0 - 0.55, s_std1 + 0.55
    rq_f, rq_b = q_front - 0.25, q_back + 0.35
    yr_f = y_st0 + 4.30
    yr_b = y_st0 + 5.15
    a0, b0 = SP(r_s0, rq_f), SP(r_s1, rq_f)
    a1, b1 = SP(r_s0, rq_b), SP(r_s1, rq_b)
    quad_facing(sc, [(a0[0], yr_f, a0[1]), (b0[0], yr_f, b0[1]), (b1[0], yr_b, b1[1]), (a1[0], yr_b, a1[1])],
                "roof_metal_de", out_w=(0.0, 1.0, 0.0))
    quad_facing(sc, [(a0[0], yr_f - 0.12, a0[1]), (b0[0], yr_f - 0.12, b0[1]), (b1[0], yr_b - 0.12, b1[1]), (a1[0], yr_b - 0.12, a1[1])],
                "FurnDE_Timber", out_w=(0.0, -1.0, 0.0))
    add_beam(sc, (a0[0], yr_f - 0.06, a0[1]), (b0[0], yr_f - 0.06, b0[1]), 0.10, 0.22, "DarkMetalFrameDE")
    # Cycle 6: club lettering on grandstand canopy front fascia (pitch-facing side)
    can_sign = sc.mat_bank.make_shop_sign_tex("KSV HESSEN KASSEL", bg_rgb=(20, 30, 38), fg_rgb=(246, 240, 224))
    cs_cx, cs_cz = SP(0.0, rq_f - 0.075)
    add_sign_quad(sc, (cs_cx, yr_f - 0.06, cs_cz), (ux, 0.0, uz), (-vx, 0.0, -vz), 5.0, 0.34, can_sign)
    for (pa, pb) in ((a0, a1), (b0, b1)):
        add_beam(sc, (pa[0], yr_f - 0.06, pa[1]), (pb[0], yr_b - 0.06, pb[1]), 0.09, 0.20, "GalvSteelDE")
    for rs in (-18.5, -9.25, 0.0, 9.25, 18.5):
        pf = SP(rs, rq_f)
        pr = SP(rs, rq_b - 0.55)
        add_beam(sc, (pf[0], yr_f - 0.16, pf[1]), (pr[0], yr_b - 0.16, pr[1]), 0.11, 0.20, "GalvSteelDE")
        add_box_world_xz(sc, pr[0] - 0.07, pr[1] - 0.07, pr[0] + 0.07, pr[1] + 0.07,
                         y_st0 - 2.2, yr_b - 0.20, "GalvSteelDE")
        pk = SP(rs, rq_b - 2.4)
        add_beam(sc, (pr[0], yr_b - 1.55, pr[1]), (pk[0], yr_b - 0.55, pk[1]), 0.06, 0.09, "GalvSteelDE")
    for fq in (0.28, 0.72):
        qq = rq_f + (rq_b - rq_f) * fq
        yy = yr_f + (yr_b - yr_f) * fq - 0.22
        pa, pb = SP(r_s0 + 0.2, qq), SP(r_s1 - 0.2, qq)
        add_beam(sc, (pa[0], yy, pa[1]), (pb[0], yy, pb[1]), 0.08, 0.12, "GalvSteelDE")

    # ---- 7. NE low terrace (-v side): 3 tiers ----
    q_terr0 = -(R_out + 1.4)
    for ti in range(3):
        qa = q_terr0 - ti * 1.05
        qb = qa - 1.05
        y_top = SG(0.0, -16.0) + 0.10 + 0.36 * (ti + 1)
        add_oriented_box(sc, cx, cz, yaw_deg, -15.5, 15.5, qb, qa, SG(0.0, -18.0) - 2.4, y_top, "StepConcreteDE")
        if ti == 2:
            for k in range(4):
                sa = -12.0 + 8.0 * k
                px, pz = SP(sa, qb + 0.55)
                add_box_world_xz(sc, px - 0.05, pz - 0.05, px + 0.05, pz + 0.05, y_top, y_top + 1.0, "DarkMetalFrameDE")
            for k in range(3):
                sa0 = -12.0 + 8.0 * k
                sa1 = sa0 + 8.0
                p0, p1 = SP(sa0, qb + 0.55), SP(sa1, qb + 0.55)
                add_beam(sc, (p0[0], y_top + 0.98, p0[1]), (p1[0], y_top + 0.98, p1[1]), 0.06, 0.06, "DarkMetalFrameDE")

    # ---- 8. Scoreboard behind NE side ----
    sb_s, sb_q = 0.0, -18.4
    sb_p = SP(sb_s, sb_q)
    gy_sb = sc.ground_y(*sb_p)
    for ds_ in (-2.6, 2.6):
        px, pz = SP(sb_s + ds_, sb_q)
        add_box_world_xz(sc, px - 0.14, pz - 0.14, px + 0.14, pz + 0.14, gy_sb - 0.6, gy_sb + 4.6, "DarkMetalFrameDE")
    add_oriented_box(sc, cx, cz, yaw_deg, -3.1, 3.1, sb_q + 0.10, sb_q + 0.30,
                     gy_sb + 3.55, gy_sb + 5.15, "DarkMetalFrameDE")
    sbx, sbz = SP(0.0, sb_q + 0.31)
    scr_key = sc.mat_bank.make_shop_sign_tex("HESSENKAMPFBAHN", bg_rgb=(18, 22, 24), fg_rgb=(248, 244, 220))
    add_sign_quad(sc, (sbx, gy_sb + 4.35, sbz), (ux, 0.0, uz), (vx, 0.0, vz), 5.8, 1.45, scr_key)

    # ---- 9. Clubhouse with covered veranda (west, clear of oval) ----
    ccx, ccz = 6655.0, -6268.0
    chl, chw = 6.2, 3.6
    def cfp(s, t):
        return (ccx + ux * s + vx * t, ccz + uz * s + vz * t)
    ccorners = [cfp(-chl, -chw), cfp(chl, -chw), cfp(chl, chw), cfp(-chl, chw)]
    bh = sc.add_building(
        ccorners, floors=1, floor_h=4.1, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_warm_de",
        plinth_h=0.55, mask=False, collider=True, name="hessenkampfbahn_clubhouse",
    )
    bh.add_window_grid("front", floors=1, bays=5, style="casement_de", recess=0.13, frame_mat="WhiteFrameDE")
    bh.add_window_grid("back", floors=1, bays=5, style="casement_de", recess=0.13, frame_mat="WhiteFrameDE")
    bh.add_window_grid("left", floors=1, bays=2, style="casement_de", recess=0.12, frame_mat="WhiteFrameDE")
    bh.add_window_grid("right", floors=1, bays=2, style="casement_de", recess=0.12, frame_mat="WhiteFrameDE")
    try:
        bh.add_shopfront("front", ground_h=3.7, sign_text="HESSENKAMPFBAHN", awning_color=(24, 72, 46), frame_mat="DarkMetalFrameDE")
    except Exception:
        pass
    enrich_facade(sc, bh, 0, roof_type="gable", dormers=2, chimneys=1)
    fr_cf = bh.faces.get("front")
    if fr_cf is not None:
        Lf = float(fr_cf["L"])
        yv0 = bh.plinth_top_y
        for k in range(5):
            uc = 0.9 + (Lf - 1.8) * k / 4.0
            emit_face_box(sc, fr_cf, uc - 0.08, uc + 0.08, 1.1, 1.26, bh.ground_y_min - 0.2, yv0 + 2.75, "FurnDE_Timber")
            # Cycle 4: carved timber knee-bracket under veranda beam at each post
            emit_face_box(sc, fr_cf, uc - 0.22, uc + 0.22, 1.12, 1.26, yv0 + 2.50, yv0 + 2.75, "FurnDE_Timber")
            # slim rafter tails projecting over veranda edge
            pA = (fr_cf["p0"][0] + fr_cf["ux"] * uc + fr_cf["nx"] * 1.15, yv0 + 3.16, fr_cf["p0"][1] + fr_cf["uz"] * uc + fr_cf["nz"] * 1.15)
            pB = (fr_cf["p0"][0] + fr_cf["ux"] * uc + fr_cf["nx"] * 2.14, yv0 + 2.88, fr_cf["p0"][1] + fr_cf["uz"] * uc + fr_cf["nz"] * 2.14)
            add_beam(sc, pA, pB, 0.085, 0.13, "FurnDE_Timber")
        emit_face_box(sc, fr_cf, 0.6, Lf - 0.6, 0.95, 1.85, yv0 + 2.75, yv0 + 2.92, "FurnDE_Timber")
        # outer veranda eave fascia board
        emit_face_box(sc, fr_cf, 0.45, Lf - 0.45, 1.98, 2.10, yv0 + 2.81, yv0 + 3.02, "FurnDE_Timber")
        quad_facing(sc, [
            (fr_cf["p0"][0] + fr_cf["ux"] * 0.5 + fr_cf["nx"] * 0.05, yv0 + 3.18, fr_cf["p0"][1] + fr_cf["uz"] * 0.5 + fr_cf["nz"] * 0.05),
            (fr_cf["p0"][0] + fr_cf["ux"] * (Lf - 0.5) + fr_cf["nx"] * 0.05, yv0 + 3.18, fr_cf["p0"][1] + fr_cf["uz"] * (Lf - 0.5) + fr_cf["nz"] * 0.05),
            (fr_cf["p0"][0] + fr_cf["ux"] * (Lf - 0.5) + fr_cf["nx"] * 2.15, yv0 + 2.88, fr_cf["p0"][1] + fr_cf["uz"] * (Lf - 0.5) + fr_cf["nz"] * 2.15),
            (fr_cf["p0"][0] + fr_cf["ux"] * 0.5 + fr_cf["nx"] * 2.15, yv0 + 2.88, fr_cf["p0"][1] + fr_cf["uz"] * 0.5 + fr_cf["nz"] * 2.15),
        ], "roof_metal_de", out_w=(0.0, 1.0, 0.0))
        # Cycle 4: clubhouse fascia sign "KSV HESSEN KASSEL" on veranda edge beam
        club_sign = sc.mat_bank.make_shop_sign_tex("KSV HESSEN KASSEL", bg_rgb=(70, 16, 18), fg_rgb=(248, 244, 232))
        csgn = 0.5 * (Lf - 1.9)
        csx = fr_cf["p0"][0] + fr_cf["ux"] * csgn + fr_cf["nx"] * 2.13
        csz = fr_cf["p0"][1] + fr_cf["uz"] * csgn + fr_cf["nz"] * 2.13
        add_upright_sign(sc, (csx, yv0 + 2.95, csz), (fr_cf["nx"], 0.0, fr_cf["nz"]), 4.6, 0.44, club_sign)
        # Cycle 6/7: warm hanging globe lanterns under veranda eave (larger glowing cores) + wall sconces + warm cove strip
        for k_l in range(5):
            uc_l = 0.9 + (Lf - 1.8) * k_l / 4.0
            lwx = fr_cf["p0"][0] + fr_cf["ux"] * uc_l + fr_cf["nx"] * 1.82
            lwz = fr_cf["p0"][1] + fr_cf["uz"] * uc_l + fr_cf["nz"] * 1.82
            lx_l, ly_l, lz_l = loc(sc, lwx, yv0 + 2.82, lwz)
            sc.mesh.add_cylinder_world(lx_l, ly_l, lz_l - 0.30, lz_l, 0.026, "DarkMetalFrameDE", segs=6, cap_top=False)
            sc.mesh.add_cylinder_world(lx_l, ly_l, lz_l - 0.38, lz_l - 0.30, 0.125, "DarkMetalFrameDE", segs=6, cap_top=True)
            sc.mesh.add_cylinder_world(lx_l, ly_l, lz_l - 0.60, lz_l - 0.38, 0.105, "VerandaWarmGlowDE", segs=6, cap_top=False)
            sc.mesh.add_cylinder_world(lx_l, ly_l, lz_l - 0.66, lz_l - 0.60, 0.118, "DarkMetalFrameDE", segs=6, cap_top=True)
        for uc_s in (Lf * 0.30, Lf * 0.70):
            wx_s = fr_cf["p0"][0] + fr_cf["ux"] * uc_s + fr_cf["nx"] * 0.16
            wz_s = fr_cf["p0"][1] + fr_cf["uz"] * uc_s + fr_cf["nz"] * 0.16
            lx_s, ly_s, lz_s = loc(sc, wx_s, yv0 + 2.05, wz_s)
            sc.mesh.add_cylinder_world(lx_s, ly_s, lz_s, lz_s + 0.07, 0.11, "DarkMetalFrameDE", segs=6, cap_top=True)
            sc.mesh.add_cylinder_world(lx_s, ly_s, lz_s + 0.07, lz_s + 0.42, 0.092, "VerandaWarmGlowDE", segs=6, cap_top=False)
            sc.mesh.add_cylinder_world(lx_s, ly_s, lz_s + 0.42, lz_s + 0.49, 0.125, "DarkMetalFrameDE", segs=6, cap_top=True)
        # subtle warm cove-light strip tucked under the veranda ceiling beam (bounded glow to lift deep shade)
        emit_face_box(sc, fr_cf, 0.85, Lf - 0.85, 1.30, 1.40, yv0 + 2.635, yv0 + 2.685, "VerandaWarmGlowDE")
        # Cycle 8: warm wall-washer sconces beside each shopfront mullion bay (6 bays across front face)
        for k_m in range(6):
            uc_m = 0.85 + (Lf - 1.7) * k_m / 5.0
            emit_face_box(sc, fr_cf, uc_m - 0.075, uc_m + 0.075, 0.05, 0.13, yv0 + 1.52, yv0 + 1.62, "DarkMetalFrameDE")
            emit_face_box(sc, fr_cf, uc_m - 0.048, uc_m + 0.048, 0.13, 0.155, yv0 + 1.535, yv0 + 1.605, "VerandaWarmGlowDE")
    # Cycle 4: roof ridge cap beam + gable bargeboards + louvered gable vents
    y_r_cf = bh.eave_y + bh.roof_h
    p_r0 = cfp(-chl - 0.12, 0.0)
    p_r1 = cfp(chl + 0.12, 0.0)
    add_beam(sc, (p_r0[0], y_r_cf + 0.11, p_r0[1]), (p_r1[0], y_r_cf + 0.11, p_r1[1]), 0.30, 0.20, "roof_slate_de")
    ov_cf = 0.42
    for sgn_e in (-1.0, 1.0):
        gx0, gz0 = cfp(sgn_e * (chl + ov_cf), 0.0)
        for sgn_t in (-1.0, 1.0):
            ex, ez = cfp(sgn_e * (chl + ov_cf), sgn_t * (chw + ov_cf))
            add_beam(sc, (ex, bh.eave_y - 0.02, ez), (gx0, y_r_cf + 0.04, gz0), 0.16, 0.24, "FurnDE_Timber")
        # gable louver vent (dark recess + 4 timber slats)
        vx_, vz_ = cfp(sgn_e * (chl + 0.06), 0.0)
        vn_x, vn_z = (ux * sgn_e, uz * sgn_e)
        vr_x, vr_z = (vx * 1.0, vz * 1.0)
        vy_m = bh.eave_y + bh.roof_h * 0.38
        add_sign_quad(sc, (vx_, vy_m, vz_), (vr_x, 0.0, vr_z), (vn_x, 0.0, vn_z), 1.45, 0.78, "DarkMetalFrameDE")
        for kl in range(4):
            yl = vy_m - 0.26 + 0.17 * kl
            cx_l = vx_ + vn_x * 0.035
            cz_l = vz_ + vn_z * 0.035
            add_beam(sc, (cx_l - vr_x * 0.68, yl, cz_l - vr_z * 0.68), (cx_l + vr_x * 0.68, yl, cz_l + vr_z * 0.68), 0.075, 0.045, "FurnDE_Timber")
    cc_gys = [sc.ground_y(x, z) for x, z in ccorners]
    cf_gy = max(cc_gys) + 0.10
    add_oriented_box(sc, ccx, ccz, yaw_deg, -chl - 2.0, chl + 2.0, -chw - 1.8, chw + 3.2,
                     min(cc_gys) - 1.3, cf_gy, "StepConcreteDE")
    # Cycle 4: clipped hex concrete planters flanking veranda steps + gravel approach path into clearing
    for (pl_s, pl_t) in [(-2.6, 6.15), (2.6, 6.15)]:
        plx, plz = cfp(pl_s, pl_t)
        if not sc.is_asphalt(plx, plz):
            try:
                add_compact_hex_planter(sc, (plx, plz), yaw=yaw_deg, base_y=cf_gy, radius=0.52, height=0.62, seed=880 + int(pl_s * 10))
            except Exception:
                add_box_world_xz(sc, plx - 0.42, plz - 0.42, plx + 0.42, plz + 0.42, cf_gy - 0.1, cf_gy + 0.58, "StepConcreteDE")
    add_flat_strip(sc, [(6652.1, -6263.0), (6652.8, -6258.6), (6654.3, -6255.7), (6656.0, -6253.8)], 2.25,
                   "ParkGravelDE", y_off=0.045, seg_max=2.0, skip_asphalt=True, min_y=138.0)

    # ---- 9b. Cycle 4: two pitch-side team dugout shelters with slim cantilevered canopies (s=+-20, q -17.7..-15.5) ----
    for di, (ds_c, tag) in enumerate([(-20.0, "HEIM"), (20.0, "GAST")]):
        dq0, dq1 = -17.72, -15.50
        dgys = [SG(ds_c + o, qq) for o in (-3.2, 0.0, 3.2) for qq in (dq0, dq1)]
        d_gy_min, d_gy_max = min(dgys), max(dgys)
        y_pad = d_gy_max + 0.12
        # concrete plinth pad
        add_oriented_box(sc, cx, cz, yaw_deg, ds_c - 3.25, ds_c + 3.25, dq0 - 0.10, dq1 + 0.12,
                         d_gy_min - 0.55, y_pad, "StepConcreteDE", skip_bottom=True)
        # concrete back wall + side cheeks
        add_oriented_box(sc, cx, cz, yaw_deg, ds_c - 3.15, ds_c + 3.15, dq0 - 0.02, dq0 + 0.20,
                         y_pad, d_gy_max + 2.52, "StepConcreteDE")
        for sgn_c in (-1.0, 1.0):
            sc_c = ds_c + sgn_c * 3.08
            add_oriented_box(sc, cx, cz, yaw_deg, sc_c - 0.10, sc_c + 0.10, dq0 + 0.18, dq1 - 0.05,
                             y_pad, d_gy_max + 2.36, "StepConcreteDE")
        # timber slat cladding on inner back wall + 3 stepped timber bench rows
        for kl in range(3):
            yl = y_pad + 0.72 + 0.52 * kl
            add_oriented_box(sc, cx, cz, yaw_deg, ds_c - 2.95, ds_c + 2.95, dq0 + 0.20, dq0 + 0.26, yl, yl + 0.34, "FurnDE_Timber")
        for ri_ in range(3):
            qb0 = dq0 + 0.34 + 0.46 * ri_
            y_bench = y_pad + 0.42 + 0.22 * ri_
            # concrete riser + timber seat plank
            add_oriented_box(sc, cx, cz, yaw_deg, ds_c - 2.95, ds_c + 2.95, qb0, qb0 + 0.42, y_pad, y_bench - 0.05, "StepConcreteDE", skip_bottom=True)
            add_oriented_box(sc, cx, cz, yaw_deg, ds_c - 2.95, ds_c + 2.95, qb0 - 0.02, qb0 + 0.44, y_bench - 0.05, y_bench + 0.01, "FurnDE_Timber")
        # slim steel canopy posts along rear + sloped slim metal canopy roof
        y_roof_rear = d_gy_max + 3.24
        y_roof_front = d_gy_max + 2.92
        for sp_ in (ds_c - 2.95, ds_c - 0.98, ds_c + 0.98, ds_c + 2.95):
            px, pz = SP(sp_, dq0 + 0.12)
            add_box_world_xz(sc, px - 0.055, pz - 0.055, px + 0.055, pz + 0.055, y_pad, y_roof_rear - 0.05, "GalvSteelDE")
            # slim front cantilever strut
            pA = (px, y_roof_rear - 0.10, pz)
            pF_x, pF_z = SP(sp_, dq1 + 0.40)
            add_beam(sc, pA, (pF_x, y_roof_front - 0.05, pF_z), 0.065, 0.075, "GalvSteelDE")
        # canopy roof slab (thin sloped quad + underside) with timber soffit edge
        rw_q0, rw_q1 = dq0 - 0.35, dq1 + 0.45
        c_rr_a = SP(ds_c - 3.30, rw_q0); c_rr_b = SP(ds_c + 3.30, rw_q0)
        c_rf_a = SP(ds_c - 3.30, rw_q1); c_rf_b = SP(ds_c + 3.30, rw_q1)
        quad_facing(sc, [(c_rr_a[0], y_roof_rear, c_rr_a[1]), (c_rr_b[0], y_roof_rear, c_rr_b[1]),
                         (c_rf_b[0], y_roof_front, c_rf_b[1]), (c_rf_a[0], y_roof_front, c_rf_a[1])],
                    "roof_metal_de", out_w=(0.0, 1.0, 0.0))
        quad_facing(sc, [(c_rr_a[0], y_roof_rear - 0.10, c_rr_a[1]), (c_rr_b[0], y_roof_rear - 0.10, c_rr_b[1]),
                         (c_rf_b[0], y_roof_front - 0.10, c_rf_b[1]), (c_rf_a[0], y_roof_front - 0.10, c_rf_a[1])],
                    "roof_metal_de", out_w=(0.0, -1.0, 0.0))
        # slim fascia beams along front & sides of canopy
        add_beam(sc, (c_rf_a[0], y_roof_front - 0.03, c_rf_a[1]), (c_rf_b[0], y_roof_front - 0.03, c_rf_b[1]), 0.09, 0.17, "FurnDE_Timber")
        for csgn_e in (-1.0, 1.0):
            pE_r = SP(ds_c + csgn_e * 3.30, rw_q0)
            pE_f = SP(ds_c + csgn_e * 3.30, rw_q1)
            add_beam(sc, (pE_r[0], y_roof_rear - 0.05, pE_r[1]), (pE_f[0], y_roof_front - 0.05, pE_f[1]), 0.075, 0.14, "GalvSteelDE")
        # club team sign on canopy front edge
        dsign = sc.mat_bank.make_shop_sign_tex(tag, bg_rgb=(24, 72, 46) if di == 0 else (72, 20, 20), fg_rgb=(248, 244, 232))
        smx = 0.5 * (c_rf_a[0] + c_rf_b[0])
        smz = 0.5 * (c_rf_a[1] + c_rf_b[1])
        add_upright_sign(sc, (smx, y_roof_front + 0.16, smz), (-vx, 0.0, -vz), 1.55, 0.36, dsign)
        dc_cx, dc_cz = SP(ds_c, 0.5 * (dq0 + dq1))
        sc.register_collision_box(f"ks009_dugout_{di}", "dugout", dc_cx, dc_cz, 6.5, 2.45, yaw_deg, d_gy_min, 3.3)

    # ---- 9c. Cycle 4: two stadium entry flagpoles (red/white Hessian banners) flanking SW gate gap ----
    for fi, (fs_, fq_) in enumerate([(3.0, 24.6), (7.6, 24.6)]):
        fx, fz = SP(fs_, fq_)
        if sc.is_asphalt(fx, fz):
            continue
        fgy = sc.ground_y(fx, fz)
        # stone plinth + galvanized collar
        add_box_world_xz(sc, fx - 0.28, fz - 0.28, fx + 0.28, fz + 0.28, fgy - 0.35, fgy + 0.36, "StepConcreteDE")
        lx_f, ly_f, lz_f = loc(sc, fx, fgy, fz)
        sc.mesh.add_cylinder_world(lx_f, ly_f, lz_f + 0.36, lz_f + 0.50, 0.14, "GalvSteelDE", segs=8, cap_top=True)
        pole_h = 8.6
        sc.mesh.add_cylinder_world(lx_f, ly_f, lz_f + 0.40, lz_f + pole_h, 0.065, "GalvSteelDE", segs=8, cap_top=True)
        # gold finial orb
        sc.mesh.add_cylinder_world(lx_f, ly_f, lz_f + pole_h, lz_f + pole_h + 0.16, 0.12, "BronzeStatueDE", segs=8, cap_top=True)
        # Cycle 5: sculpted 3D waving two-band red/white Hessian flag (multi-segment sinusoidal ripple + bright fabric folds)
        f_ang = math.radians(16.0)  # wind direction slightly off +u
        fu_x, fu_z = math.cos(yaw_deg * math.pi / 180.0 + f_ang), math.sin(yaw_deg * math.pi / 180.0 + f_ang)
        y_f_top = fgy + pole_h - 0.20
        add_sculpted_flag(sc, fx, fz, y_f_top, 1.78, 1.16, fu_x, fu_z, phase=0.55 + fi * 0.85, n_col=9, n_row=6)
        sc.register_collision_box(f"ks009_flagpole_{fi}", "flagpole", fx, fz, 0.45, 0.45, 0.0, fgy - 0.35, pole_h + 0.5)

    # ---- 9d. Cycle 6/10: SW-gate perimeter bench pair (armrests) + dressed sandstone bollard rhythm ----
    for (bs_, bq_, byaw_) in [(-4.2, 28.6, -44.0), (12.8, 28.4, -16.0)]:
        bx_g, bz_g = SP(bs_, bq_)
        if not sc.is_asphalt(bx_g, bz_g):
            try:
                add_compact_park_bench(sc, (bx_g, bz_g), yaw=byaw_, length=1.8, with_armrests=True)
            except Exception:
                pass
    for (bn_s, bn_q) in [(-5.4, 28.7), (14.0, 28.5)]:
        bx_bn, bz_bn = SP(bn_s, bn_q)
        if not sc.is_asphalt(bx_bn, bz_bn):
            add_park_litter_bin(sc, bx_bn, bz_bn)
    for bs_ in (1.55, 4.15, 6.25, 8.85):
        bx_b, bz_b = SP(bs_, 27.1)
        if sc.is_asphalt(bx_b, bz_b):
            continue
        gy_b = sc.ground_y(bx_b, bz_b)
        lx_b, ly_b, lz_b = loc(sc, bx_b, gy_b - 0.25, bz_b)
        sc.mesh.add_cylinder_world(lx_b, ly_b, lz_b, lz_b + 0.78, 0.17, "SandstoneTrimDE", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(lx_b, ly_b, lz_b + 0.78, lz_b + 0.90, 0.21, "SandstoneTrimDE", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(lx_b, ly_b, lz_b + 0.56, lz_b + 0.64, 0.185, "DarkMetalFrameDE", segs=8, cap_top=False)
        sc.register_collision_box(f"ks009_gate_bollard_{int(bs_*10)}", "bollard", bx_b, bz_b, 0.42, 0.42, 0.0, gy_b - 0.25, 0.92)
    # Cycle 5: 4 small pitch-side corner flags with lightweight waving red/white pennants
    corner_fu_x, corner_fu_z = math.cos(math.radians(46.0)), math.sin(math.radians(46.0))
    for cf_i, (cs_, cq_) in enumerate([(ph_l - 0.30, ph_w - 0.25), (ph_l - 0.30, -(ph_w - 0.25)),
                                       (-(ph_l - 0.30), ph_w - 0.25), (-(ph_l - 0.30), -(ph_w - 0.25))]):
        px_c, pz_c = SP(cs_, cq_)
        if sc.is_asphalt(px_c, pz_c):
            continue
        gy_c = SG(cs_, cq_)
        lx_c, ly_c, lz_c = loc(sc, px_c, gy_c, pz_c)
        sc.mesh.add_cylinder_world(lx_c, ly_c, lz_c - 0.18, lz_c + 1.42, 0.020, "WhiteFrameDE", segs=5, cap_top=True)
        add_sculpted_flag(sc, px_c, pz_c, gy_c + 1.40, 0.58, 0.36, corner_fu_x, corner_fu_z, phase=0.9 * cf_i, n_col=4, n_row=2, ripple=0.075)

    # ---- 10. Slim galvanized stadium floodlight masts with angled silver/white lamp banks ----
    # Each mast: tapered/cylindrical GalvSteelDE pole (h=15.5m), slim top cross-bar + truss frame,
    # and 2 rows x 3 slim white/silver floodlight projector housings angled down toward pitch centre.
    flood_positions = [
        (34.0, 19.0), (34.0, -19.0), (-34.0, 19.0), (-34.0, -19.0),
        (0.0, 28.3), (0.0, -24.5), (-26.0, 22.0), (25.0, -24.6),
    ]
    for (s, q) in flood_positions:
        px, pz = SP(s, q)
        if not (6638.5 <= px <= 6791.5 and -6306.5 <= pz <= -6102.5):
            continue
        if sc.is_asphalt(px, pz):
            continue
        # keep clear of grandstand tiers & clubhouse
        if -22.0 <= s <= 22.0 and 14.0 <= q <= 24.0:
            continue
        if math.hypot(px - ccx, pz - ccz) < 8.5:
            continue
        gy = sc.ground_y(px, pz)
        mast_h = 15.4
        # concrete footing plinth
        add_box_world_xz(sc, px - 0.42, pz - 0.42, px + 0.42, pz + 0.42, gy - 0.6, gy + 0.38, "StepConcreteDE")
        # slim galvanized tapered pole (lower + upper cylinder)
        lx, ly, lz = loc(sc, px, gy - 0.4, pz)
        sc.mesh.add_cylinder_world(lx, ly, lz, lz + 7.5, 0.19, "GalvSteelDE", segs=10, cap_top=False)
        sc.mesh.add_cylinder_world(lx, ly, lz + 7.5, lz + mast_h, 0.13, "GalvSteelDE", segs=10, cap_top=True)
        # direction toward stadium centre
        tx_, tz_ = cx - px, cz - pz
        tl_ = math.hypot(tx_, tz_) or 1.0
        tx_, tz_ = tx_ / tl_, tz_ / tl_
        bx_, bz_ = -tz_, tx_
        # slim horizontal truss cross-arm at top (2.9 m wide, galvanized)
        pA = (px - bx_ * 1.45, gy + mast_h - 0.15, pz - bz_ * 1.45)
        pB = (px + bx_ * 1.45, gy + mast_h - 0.15, pz + bz_ * 1.45)
        add_beam(sc, pA, pB, 0.085, 0.14, "GalvSteelDE")
        # small top support struts linking pole to cross-arm ends
        add_beam(sc, (px, gy + mast_h + 0.55, pz), pA, 0.05, 0.05, "GalvSteelDE")
        add_beam(sc, (px, gy + mast_h + 0.55, pz), pB, 0.05, 0.05, "GalvSteelDE")
        # Angled lamp tray frame tilted ~22 deg down toward stadium centre
        head_cx = px + tx_ * 0.28
        head_cz = pz + tz_ * 0.28
        head_y = gy + mast_h + 0.12
        # slim galvanized backing frame
        add_oriented_box(sc, head_cx, head_cz, yaw_deg, -1.18, 1.18, -0.14, 0.14,
                         head_y - 0.52, head_y + 0.48, "GalvSteelDE")
        # 3x2 matrix of slim white/silver floodlight projector housings angled toward pitch
        yaw_head = math.degrees(math.atan2(tz_, tx_))
        for kb_ in (-0.82, 0.0, 0.82):
            for kr_ in (-0.26, 0.24):
                # bank axis = perpendicular to direction toward centre
                lpx = head_cx + bx_ * kb_ + tx_ * (0.16 if kr_ > 0 else -0.04)
                lpz = head_cz + bz_ * kb_ + tz_ * (0.16 if kr_ > 0 else -0.04)
                hx, hz = lpx - px, lpz - pz
                hl_ = math.hypot(hx, hz) or 1.0
                ang_lamp = math.degrees(math.atan2(hz / hl_, hx / hl_))
                # slim projector body
                add_oriented_box(sc, lpx, lpz, ang_lamp, -0.06, 0.14, -0.30, 0.30,
                                 head_y + kr_ - 0.14, head_y + kr_ + 0.16, "GalvSteelDE")
                # bright white/silver lens face angled toward stadium centre
                add_oriented_box(sc, lpx + tx_ * 0.08, lpz + tz_ * 0.08, ang_lamp, 0.08, 0.16, -0.25, 0.25,
                                 head_y + kr_ - 0.10, head_y + kr_ + 0.12, "FloodLampWhiteDE")

    # ---- 11. Cycle 4: Continuous hornbeam perimeter hedge loop ENCLOSING the full track & grandstand ----
    # Rounded-box loop around the entire stadium clearing: s -38.8..38.8, q -22.4..25.8, corner radius 8.0.
    # Clean openings: SW grandstand entry gate (s 2.0..8.4 on q=25.8) and clubhouse forecourt / gravel approach
    # (s < -35.2, q -19.8..-7.6). Strictly outside the 14.2 m track rim and off asphalt.
    def rounded_loop_sq(s0, s1, q0, q1, rad, step=1.0):
        def line_(a, b):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            n = max(1, int(math.ceil(L / step)))
            return [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]

        def arc_(cx_, cy_, rr_, a0_, a1_):
            L = abs(a1_ - a0_) * rr_
            n = max(1, int(math.ceil(L / step)))
            return [(cx_ + rr_ * math.cos(a0_ + (a1_ - a0_) * k / n), cy_ + rr_ * math.sin(a0_ + (a1_ - a0_) * k / n)) for k in range(n)]

        pts_l = []
        pts_l += line_((s0 + rad, q0), (s1 - rad, q0))
        pts_l += arc_(s1 - rad, q0 + rad, rad, -math.pi * 0.5, 0.0)
        pts_l += line_((s1, q0 + rad), (s1, q1 - rad))
        pts_l += arc_(s1 - rad, q1 - rad, rad, 0.0, math.pi * 0.5)
        pts_l += line_((s1 - rad, q1), (s0 + rad, q1))
        pts_l += arc_(s0 + rad, q1 - rad, rad, math.pi * 0.5, math.pi)
        pts_l += line_((s0, q1 - rad), (s0, q0 + rad))
        pts_l += arc_(s0 + rad, q0 + rad, rad, math.pi, math.pi * 1.5)
        return pts_l

    loop_sq = rounded_loop_sq(-38.8, 38.8, -22.4, 25.8, 8.0, step=1.0)

    def _in_loop_gap(s_, q_):
        if 2.0 < s_ < 8.4 and q_ > 22.5:
            return True      # SW grandstand gate (between flagpoles)
        if s_ < -35.2 and -19.8 < q_ < -7.6:
            return True      # clubhouse forecourt & gravel approach
        return False

    hedge_runs = []
    cur_run = []
    for (s_, q_) in loop_sq:
        x_, z_ = SP(s_, q_)
        if _in_loop_gap(s_, q_) or not (6638.5 <= x_ <= 6791.5 and -6306.5 <= z_ <= -6102.5) or sc.is_asphalt(x_, z_):
            if len(cur_run) >= 2:
                hedge_runs.append(cur_run)
            cur_run = []
        else:
            cur_run.append((x_, z_))
    if len(cur_run) >= 2:
        hedge_runs.append(cur_run)
    # close the loop: merge first & last run when their ends meet
    if len(hedge_runs) >= 2:
        e0 = hedge_runs[0][0]
        e1 = hedge_runs[-1][-1]
        if math.hypot(e0[0] - e1[0], e0[1] - e1[1]) < 1.6:
            hedge_runs[0] = hedge_runs[-1] + hedge_runs[0]
            hedge_runs.pop()
    for hi_, hrun in enumerate(hedge_runs):
        try:
            sc.add_hedge(hrun, height=1.72, width=1.06, style="privet_trimmed", seed=330 + hi_ * 13)
        except Exception:
            pass

    # ---- 12. Benches around clearing & along clubhouse terrace ----
    for bi, (bs, bq, yaw_off) in enumerate([
        (-24.5, 24.0, 180.0), (24.5, 24.0, 180.0), (-10.0, -20.9, 0.0), (10.0, -20.9, 0.0),
        (-22.0, -20.8, 0.0), (22.0, -20.8, 0.0), (-27.0, 6.0, 90.0), (27.0, 6.0, -90.0),
        (-27.0, -8.0, 90.0), (27.0, -8.0, -90.0),
    ]):
        px, pz = SP(bs, bq)
        if 6639.0 <= px <= 6791.0 and -6306.0 <= pz <= -6103.0 and not sc.is_asphalt(px, pz):
            if sc.ground_y(px, pz) > 138.45 or bq > 0:
                try:
                    add_compact_park_bench(sc, (px, pz), yaw=yaw_deg + yaw_off, length=1.8)
                except Exception:
                    pass

    # ---- 13. Dense mixed native backdrop trees around stadium clearing ----
    tree_pts = []
    # West/SW approach linden allée
    for k in range(5):
        t = k / 4.0
        tree_pts.append((6640.0 + t * 7.5, -6298.0 + t * 7.5, "linden"))
    # Dense surrounding park backdrop ring (mixed linden, oak, birch, conifer) - pushed outside Cycle 4 hedge loop
    ring_defs = [
        # NE / E / SE backdrop around far side of track
        (41.3, 17.0, "linden"), (41.0, 8.0, "oak"), (41.5, 0.0, "linden"), (41.0, -8.0, "oak"),
        (41.4, -15.8, "birch"), (38.6, -23.2, "linden"), (30.0, -25.5, "oak"), (22.0, -27.5, "linden"),
        (14.0, -28.0, "oak"), (6.0, -28.5, "birch"), (-2.0, -28.5, "linden"), (-10.0, -28.0, "oak"),
        (-18.0, -27.5, "linden"), (-26.0, -26.0, "conifer"), (-36.0, -24.5, "oak"),
        # N / NW backdrop behind grandstand & clubhouse (Cycle 5: open SW gate corridor for flagpoles)
        (-21.0, 29.0, "linden"), (-12.5, 30.0, "oak"), (-5.5, 33.0, "linden"), (16.5, 31.8, "oak"),
        (24.5, 31.2, "birch"), (36.5, 27.0, "oak"), (42.0, 33.5, "linden"), (-33.5, 32.0, "oak"),
        # Outer parkland cluster
        (6748.0, -6296.0, "oak"), (6774.0, -6284.0, "linden"),
        (6776.0, -6242.0, "linden"), (6762.0, -6144.0, "oak"),
        (6642.0, -6138.0, "linden"), (6674.0, -6132.0, "oak"), (6708.0, -6124.0, "linden"),
        (6740.0, -6122.0, "oak"), (6784.0, -6168.0, "birch"), (6786.0, -6134.0, "linden"),
    ]
    for s_r, q_r, sp_r in ring_defs:
        tx, tz = SP(s_r, q_r)
        tree_pts.append((tx, tz, sp_r))
    # Additional corner backdrop clusters inside sub-block
    tree_pts += [
        (6646.0, -6154.0, "linden"), (6654.0, -6136.0, "oak"), (6668.0, -6152.0, "linden"),
        (6684.0, -6146.0, "oak"), (6702.0, -6138.0, "birch"), (6720.0, -6132.0, "linden"),
        (6738.0, -6136.0, "oak"), (6756.0, -6144.0, "linden"), (6772.0, -6156.0, "oak"),
        (6786.0, -6184.0, "linden"), (6788.0, -6216.0, "oak"), (6786.0, -6246.0, "birch"),
        (6780.0, -6274.0, "linden"), (6756.0, -6298.0, "oak"), (6728.0, -6302.0, "linden"),
        (6698.0, -6302.0, "oak"), (6668.0, -6300.0, "linden"), (6648.0, -6286.0, "oak"),
        (6640.0, -6244.0, "linden"), (6642.0, -6216.0, "oak"), (6640.0, -6186.0, "birch"),
        (6650.0, -6166.0, "conifer"), (6674.0, -6164.0, "linden"), (6702.0, -6154.0, "oak"),
        (6730.0, -6148.0, "linden"), (6758.0, -6158.0, "oak"), (6778.0, -6180.0, "linden"),
        (6790.0, -6226.0, "linden"), (6784.0, -6260.0, "oak"),
    ]
    placed = []
    for ti, (tx, tz, sp) in enumerate(tree_pts):
        if not (6639.5 <= tx <= 6792.5 and -6307.5 <= tz <= -6102.5):
            continue
        if sc.is_asphalt(tx, tz):
            continue
        if any(math.hypot(tx - p[0], tz - p[1]) < 6.9 for p in placed):
            continue
        dx_, dz_ = tx - cx, tz - cz
        s_o = dx_ * ux + dz_ * uz
        q_o = dx_ * vx + dz_ * vz
        inside_oval = (abs(q_o) <= 26.0 if abs(s_o) <= Lh + 2.0 else (abs(s_o) - Lh) ** 2 + q_o * q_o <= 25.0 ** 2)
        if inside_oval:
            continue
        if math.hypot(tx - ccx, tz - ccz) < 11.0:
            continue
        # clear of grandstand block (-22..22, 14.2..24.5)
        if -22.5 <= s_o <= 22.5 and 14.0 <= q_o <= 24.5:
            continue
        placed.append((tx, tz))
        sc.add_tree((tx, tz), species=sp, scale=0.94 + 0.08 * (ti % 3), yaw_deg=(ti * 83 + 17) % 360, name=f"stad_tree_{ti}")
    print(f"[ks009] hessenkampfbahn block trees={len(placed)}")


# ---------------------------------------------------------------------------
# Sub-block 4: Karlsaue North Baroque Park
# ---------------------------------------------------------------------------
PAR_C = (6720.0, -6440.0)
PAR_U = (0.727, -0.687)
PAR_V = (0.687, 0.727)
PAR_TC = -7.5


def PAR(s, t):
    return (PAR_C[0] + s * PAR_U[0] + t * PAR_V[0], PAR_C[1] + s * PAR_U[1] + t * PAR_V[1])


def build_fountain_focal(sc, s_c=0.0, t_c=PAR_TC, radius=4.4):
    """Circular Baroque basin with sandstone rim, tiered sculpture & spray jets (NO opaque water sheet)."""
    wx, wz = PAR(s_c, t_c)
    rim_pts = [(wx + (radius + 1.0) * math.cos(a), wz + (radius + 1.0) * math.sin(a)) for a in [k * math.pi / 6 for k in range(12)]]
    gy_base = min(sc.ground_y(x, z) for x, z in rim_pts) - 0.4
    # Outer stepped stone ring
    lx, ly, lz = loc(sc, wx, gy_base, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + 1.35, radius + 0.52, "SandstoneTrimDE", segs=24, cap_top=True)
    # Inner dark granite basin floor (dry stone liner; live water engine handles surface if present)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.80, lz + 0.92, radius - 0.10, "BasinFloorDE", segs=24, cap_top=True)
    # Rim coping ring
    sc.mesh.add_cylinder_world(lx, ly, lz + 1.20, lz + 1.42, radius + 0.66, "SandstoneTrimDE", segs=24, cap_top=True)
    # Central pedestal & two-tier bowl with finial
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.92, lz + 2.55, 0.55, "SandstoneTrimDE", segs=12, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 2.55, lz + 2.85, 1.85, "SandstoneTrimDE", segs=18, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 2.85, lz + 3.65, 0.34, "SandstoneTrimDE", segs=10, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 3.65, lz + 3.92, 0.95, "SandstoneTrimDE", segs=14, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 3.92, lz + 4.75, 0.11, "BronzeStatueDE", segs=8, cap_top=True)
    # Sculpted bronze sphere/urn finial
    sc.mesh.add_cylinder_world(lx, ly, lz + 4.75, lz + 5.20, 0.30, "BronzeStatueDE", segs=10, cap_top=True)
    # 6 thin water jet rods arcing into basin (geometry, tiny footprint)
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.26
        sx, sz = wx + 1.55 * math.cos(a), wz + 1.55 * math.sin(a)
        ex, ez = wx + 3.55 * math.cos(a), wz + 3.55 * math.sin(a)
        add_beam(sc, (sx, gy_base + 2.80, sz), (ex, gy_base + 1.18, ez), 0.05, 0.05, "CascadeWaterDE")
    # 4 stone benches at compass points of fountain roundel
    for k in range(4):
        a = math.pi * 0.5 * k + math.pi * 0.25
        bx, bz = wx + 6.2 * math.cos(a), wz + 6.2 * math.sin(a)
        if not sc.is_asphalt(bx, bz):
            try:
                add_compact_park_bench(sc, (bx, bz), yaw=math.degrees(a) + 90.0, length=1.8)
            except Exception:
                pass


def build_baroque_pavilion(sc, wx=6746.0, wz=-6468.0):
    """Octagonal Baroque garden pavilion with 8 columns, entablature, slate bell-cast dome & finial."""
    rim = [(wx + 5.6 * math.cos(a), wz + 5.6 * math.sin(a)) for a in [k * math.pi / 4 for k in range(8)]]
    gy = max(sc.ground_y(x, z) for x, z in rim) + 0.12
    radius = 3.8
    h_wall = 4.0
    y_bot = min(sc.ground_y(x, z) for x, z in rim) - 1.8
    # 3 octagonal sandstone steps
    for step_i in range(3):
        r_s = radius + 1.9 - step_i * 0.45
        lx, ly, lz = loc(sc, wx, y_bot, wz)
        sc.mesh.add_cylinder_world(lx, ly, lz, lz + (gy + 0.22 * (step_i + 1) - y_bot), r_s, "SandstoneTrimDE", segs=8, cap_top=True)
    # Inner cream pavilion chamber
    lx, ly, lz = loc(sc, wx, gy + 0.66, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + h_wall - 0.66, radius * 0.66, "plaster_cream_de", segs=8, cap_top=False)
    # 8 outer sandstone columns with plinths & capitals
    for k in range(8):
        a = 2.0 * math.pi * k / 8
        px = wx + math.cos(a) * radius * 0.90
        pz = wz + math.sin(a) * radius * 0.90
        lx, ly, lz = loc(sc, px, gy + 0.66, pz)
        sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.38, 0.30, "SandstoneTrimDE", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(lx, ly, lz + 0.38, lz + (h_wall - 0.55), 0.19, "SandstoneTrimDE", segs=8, cap_top=False)
        sc.mesh.add_cylinder_world(lx, ly, lz + (h_wall - 0.55), lz + (h_wall - 0.28), 0.30, "SandstoneTrimDE", segs=8, cap_top=True)
        # glass panel between columns on every other bay
        if k % 2 == 0:
            am = a + math.pi / 8
            gx, gz = wx + math.cos(am) * radius * 0.70, wz + math.sin(am) * radius * 0.70
            add_oriented_box(sc, gx, gz, math.degrees(am), -0.55, 0.55, -0.06, 0.06,
                             gy + 1.35, gy + 3.45, "DarkWindowDE")
    # Entablature & cornice
    lx, ly, lz = loc(sc, wx, gy + h_wall + 0.25, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.62, radius * 1.06, "SandstoneTrimDE", segs=8, cap_top=True)
    # Bell-cast slate dome (3 tiers)
    lx2, ly2, lz2 = loc(sc, wx, gy + h_wall + 0.87, wz)
    sc.mesh.add_cylinder_world(lx2, ly2, lz2, lz2 + 0.85, radius * 0.95, "roof_slate_de", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx2, ly2, lz2 + 0.85, lz2 + 1.65, radius * 0.66, "roof_slate_de", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx2, ly2, lz2 + 1.65, lz2 + 2.30, radius * 0.34, "roof_slate_de", segs=8, cap_top=True)
    # Finial spire & orb
    sc.mesh.add_cylinder_world(lx2, ly2, lz2 + 2.30, lz2 + 3.25, 0.055, "DarkMetalFrameDE", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(lx2, ly2, lz2 + 2.55, lz2 + 2.85, 0.15, "BronzeStatueDE", segs=8, cap_top=True)
    # 4 small park lanterns at corner steps
    for k in range(4):
        a = math.pi * 0.5 * k + math.pi * 0.25
        px, pz = wx + 5.2 * math.cos(a), wz + 5.2 * math.sin(a)
        if not sc.is_asphalt(px, pz):
            add_sky_lantern(sc, px, pz)


def add_sky_lantern(sc, wx, wz):
    gy = sc.ground_y(wx, wz)
    lx, ly, lz = loc(sc, wx, gy - 0.25, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.85, 0.16, "SandstoneTrimDE", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.85, lz + 4.25, 0.07, "DarkMetalFrameDE", segs=8, cap_top=True)
    add_box_world_xz(sc, wx - 0.22, wz - 0.22, wx + 0.22, wz + 0.22, gy + 4.02, gy + 4.58, "DarkMetalFrameDE")
    add_box_world_xz(sc, wx - 0.15, wz - 0.15, wx + 0.15, wz + 0.15, gy + 4.11, gy + 4.48, "LanternGlassWarmDE")
    # Cycle 5: slim cap roof + finial so historic park lanterns read warm and architectural
    add_box_world_xz(sc, wx - 0.19, wz - 0.19, wx + 0.19, wz + 0.19, gy + 4.58, gy + 4.66, "DarkMetalFrameDE")
    sc.mesh.add_cylinder_world(lx, ly, lz + 4.66, lz + 4.86, 0.055, "DarkMetalFrameDE", segs=6, cap_top=True)


def add_sandstone_axis_bollard(sc, wx, wz, height=0.74, radius=0.165):
    """Cycle 6: dressed sandstone grand-axis bollard with steel neck band and pyramidal-style cap."""
    if sc.is_asphalt(wx, wz):
        return
    gy = sc.ground_y(wx, wz)
    lx, ly, lz = loc(sc, wx, gy - 0.28, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + height + 0.28, radius, "SandstoneTrimDE", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + height + 0.28, lz + height + 0.44, radius * 1.26, "SandstoneTrimDE", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + height + 0.02, lz + height + 0.10, radius * 1.08, "DarkMetalFrameDE", segs=8, cap_top=False)
    sc.register_collision_box(f"ks009_axis_bollard_{int(abs(wx) * 10)}_{int(abs(wz) * 10)}", "bollard",
                              wx, wz, radius * 2.6, radius * 2.6, 0.0, gy - 0.28, height + 0.44)


def add_park_litter_bin(sc, wx, wz, yaw_deg=0.0):
    """Cycle 6: compact German park litter bin (dark green steel drum, dark rim & concrete foot)."""
    if sc.is_asphalt(wx, wz):
        return
    gy = sc.ground_y(wx, wz)
    lx, ly, lz = loc(sc, wx, gy, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz - 0.25, lz + 0.08, 0.24, "StepConcreteDE", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.08, lz + 0.80, 0.215, "BinSteelGreenDE", segs=10, cap_top=False)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.80, lz + 0.88, 0.235, "DarkMetalFrameDE", segs=10, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.88, lz + 0.93, 0.12, "DarkMetalFrameDE", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.50, lz + 0.56, 0.222, "DarkMetalFrameDE", segs=10, cap_top=False)
    sc.register_collision_box(f"ks009_bin_{int(abs(wx) * 10)}_{int(abs(wz) * 10)}", "litter_bin",
                              wx, wz, 0.50, 0.50, float(yaw_deg), gy - 0.25, 0.95)


def add_park_map_board(sc, wx, wz, face_dir_xz, title, subtitle, width=1.15, height=0.78):
    """Cycle 8: timber-post + slate/hooded park information map board with title/subtitle header and graphic map panel."""
    if sc.is_asphalt(wx, wz):
        return
    gy = sc.ground_y(wx, wz)
    fx_, fz_ = float(face_dir_xz[0]), float(face_dir_xz[1])
    fl = math.hypot(fx_, fz_) or 1.0
    fx_, fz_ = fx_ / fl, fz_ / fl
    rx_, rz_ = -fz_, fx_
    # 2 stout timber posts + stone footings
    for sgn in (-1.0, 1.0):
        px = wx + rx_ * (width * 0.5 - 0.08) * sgn
        pz = wz + rz_ * (width * 0.5 - 0.08) * sgn
        add_box_world_xz(sc, px - 0.085, pz - 0.085, px + 0.085, pz + 0.085, gy - 0.28, gy + 0.16, "StepConcreteDE")
        add_box_world_xz(sc, px - 0.060, pz - 0.060, px + 0.060, pz + 0.060, gy + 0.14, gy + 2.18, "FurnDE_Timber")
    # board frame + panel + little protective roof ledge
    y_b0, y_b1 = gy + 1.18, gy + 1.98
    add_box_world_xz(sc, wx - 0.02, wz - 0.02, wx + 0.02, wz + 0.02, y_b0, y_b1, "DarkMetalFrameDE")
    # oriented board body (thin, double-sided)
    ang_b = math.degrees(math.atan2(rz_, rx_))
    bx_a, bz_a = wx + rx_ * (width * 0.5), wz + rz_ * (width * 0.5)
    bx_b, bz_b = wx - rx_ * (width * 0.5), wz - rz_ * (width * 0.5)
    # dark backing slab
    add_oriented_box(sc, wx, wz, ang_b, -width * 0.5, width * 0.5, -0.035, 0.035, y_b0, y_b1, "DarkMetalFrameDE")
    # timber cap roof with slight overhang
    add_oriented_box(sc, wx, wz, ang_b, -width * 0.5 - 0.08, width * 0.5 + 0.08, -0.17, 0.17, y_b1 + 0.02, y_b1 + 0.09, "roof_slate_de")
    # title header + subtitle + map panel graphic (using canvas signs; ASCII)
    tex_hdr = sc.mat_bank.make_shop_sign_tex(title, bg_rgb=(22, 62, 44), fg_rgb=(244, 238, 216))
    tex_sub = sc.mat_bank.make_shop_sign_tex(subtitle, bg_rgb=(58, 48, 34), fg_rgb=(240, 232, 204))
    tex_map = _ensure_park_map_diagram_mat(sc)
    add_upright_sign(sc, (wx + fx_ * 0.065, gy + 1.86, wz + fz_ * 0.065), (fx_, 0.0, fz_), width * 0.92, 0.17, tex_hdr)
    add_upright_sign(sc, (wx + fx_ * 0.065, gy + 1.69, wz + fz_ * 0.065), (fx_, 0.0, fz_), width * 0.90, 0.13, tex_sub)
    add_upright_sign(sc, (wx + fx_ * 0.05, gy + 1.42, wz + fz_ * 0.05), (fx_, 0.0, fz_), width * 0.86, 0.34, tex_map)
    # also on back face so readable from both bridge sides
    add_upright_sign(sc, (wx - fx_ * 0.065, gy + 1.86, wz - fz_ * 0.065), (-fx_, 0.0, -fz_), width * 0.92, 0.17, tex_hdr)
    add_upright_sign(sc, (wx - fx_ * 0.05, gy + 1.42, wz - fz_ * 0.05), (-fx_, 0.0, -fz_), width * 0.86, 0.34, tex_map)
    # Cycle 10: directional arrow strip along the bottom of both board faces
    tex_dir = sc.mat_bank.make_shop_sign_tex("< KARLSAUE  |  AUEDAMM >", bg_rgb=(26, 62, 44), fg_rgb=(244, 238, 216))
    add_upright_sign(sc, (wx + fx_ * 0.055, gy + 1.235, wz + fz_ * 0.055), (fx_, 0.0, fz_), width * 0.86, 0.115, tex_dir)
    add_upright_sign(sc, (wx - fx_ * 0.055, gy + 1.235, wz - fz_ * 0.055), (-fx_, 0.0, -fz_), width * 0.86, 0.115, tex_dir)
    # short timber handrail guide posts flanking board
    for sgn in (-1.0, 1.0):
        hx = wx + rx_ * (width * 0.5 + 0.38) * sgn
        hz = wz + rz_ * (width * 0.5 + 0.38) * sgn
        add_box_world_xz(sc, hx - 0.065, hz - 0.065, hx + 0.065, hz + 0.065, gy - 0.25, gy + 0.92, "FurnDE_Timber")
        add_box_world_xz(sc, hx - 0.085, hz - 0.085, hx + 0.085, hz + 0.085, gy + 0.92, gy + 0.99, "SandstoneTrimDE")
    sc.register_collision_box(f"ks009_mapboard_{int(abs(wx)*10)}_{int(abs(wz)*10)}", "map_board", wx, wz,
                              width + 0.9, 0.32, ang_b, gy - 0.28, 2.15)


def build_arched_stone_bridge(sc, cx, cz, ang_deg, half_len, width=3.0):
    """Stone footbridge with low parapet walls, pier abutments and arched underside feel."""
    ang = math.radians(ang_deg)
    ux, uz = math.cos(ang), math.sin(ang)
    vx, vz = -uz, ux

    def BP(s, q):
        return (cx + s * ux + q * vx, cz + s * uz + q * vz)

    # abutment terrain heights
    end_gs = []
    for sgn in (-1.0, 1.0):
        gs = [sc.ground_y(*BP(sgn * half_len, q)) for q in (-width * 0.6, 0.0, width * 0.6)]
        end_gs.append(max(gs))
    y_deck = max(end_gs) + 0.35
    y_bot_end = min(sc.ground_y(*BP(-half_len, 0.0)), sc.ground_y(*BP(half_len, 0.0))) - 1.4
    # main deck slab
    add_oriented_box(sc, cx, cz, ang_deg, -half_len, half_len, -width * 0.5, width * 0.5, y_deck - 0.34, y_deck, "StepConcreteDE")
    # subtle stone kerb / fascia bands along deck edges
    for qc in (-width * 0.5 + 0.12, width * 0.5 - 0.12):
        add_oriented_box(sc, cx, cz, ang_deg, -half_len, half_len, qc - 0.12, qc + 0.12, y_deck - 0.50, y_deck + 0.06, "SandstoneTrimDE")
    # abutments down into banks
    for sgn in (-1.0, 1.0):
        s_a = sgn * half_len
        s_b = sgn * (half_len - 1.6)
        y_end_ground = sc.ground_y(*BP(s_a, 0.0))
        add_oriented_box(sc, cx, cz, ang_deg, min(s_a, s_b) - 0.2, max(s_a, s_b) + 0.2,
                         -width * 0.5 - 0.35, width * 0.5 + 0.35,
                         y_bot_end, min(y_deck - 0.03, y_end_ground + 0.30), "SandstoneTrimDE")
        # stone landing pad at each end
        pad_s = sgn * (half_len + 1.1)
        add_oriented_box(sc, cx, cz, ang_deg, pad_s - 1.25, pad_s + 1.25, -width * 0.5 - 0.5, width * 0.5 + 0.5,
                         y_end_ground - 1.0, y_end_ground + 0.28, "StepConcreteDE")
    # parapet posts + rail
    n_seg = 4
    for qsign in (-1.0, 1.0):
        qp = qsign * (width * 0.5 - 0.14)
        prev = None
        for k in range(n_seg + 1):
            s = -half_len + 0.5 + (2 * half_len - 1.0) * k / n_seg
            px, pz = BP(s, qp)
            add_box_world_xz(sc, px - 0.14, pz - 0.14, px + 0.14, pz + 0.14, y_deck, y_deck + 1.0, "SandstoneTrimDE")
            add_box_world_xz(sc, px - 0.19, pz - 0.19, px + 0.19, pz + 0.19, y_deck + 1.0, y_deck + 1.12, "SandstoneTrimDE")
            top = (px, y_deck + 0.86, pz)
            if prev is not None:
                add_beam(sc, prev, top, 0.14, 0.14, "SandstoneTrimDE")
                add_beam(sc, (prev[0], prev[1] - 0.42, prev[2]), (top[0], top[1] - 0.42, top[2]), 0.11, 0.10, "SandstoneTrimDE")
            prev = top

    # ---- Cycle 4: dressed ashlar spandrel/arch stone coursing on BOTH canal bridge faces ----
    # Arch profile: elliptical ring from springing at s=+-sh_arch (y_spr) up to crown y_deck-0.10.
    # NO geometry spans the water channel below the arch (live Sierra Water 100% uncovered).
    sh_arch = max(half_len - 2.6, half_len * 0.58)
    y_spr = y_deck - 1.95
    y_crown_top = y_deck - 0.36
    arch_rise = max(0.75, (y_crown_top - 0.28) - y_spr)

    def arch_y(s_):
        t_ = max(-1.0, min(1.0, s_ / sh_arch))
        return y_spr + arch_rise * math.sqrt(max(0.0, 1.0 - t_ * t_))

    n_vous = 11
    for qsign in (-1.0, 1.0):
        qf = qsign * (width * 0.5 + 0.018)   # outer ashlar face plane, slightly proud of kerb fascia
        qn = qsign * (width * 0.5 + 0.085)
        # 1) Arch voussoir ring: n_vous wedge blocks along elliptical extrados/intrados band (2.1 m deep ring)
        for k in range(n_vous):
            a0 = math.pi * (1.0 - (k + 0.5) / n_vous) + math.pi / n_vous
            a1 = math.pi * (1.0 - (k - 0.5) / n_vous) + math.pi / n_vous
            # sample block corners along arch curve with 2.1 m depth
            pts_u = []
            for aa in (a0, 0.5 * (a0 + a1), a1):
                s_a = sh_arch * math.cos(aa)
                t_a = math.sin(aa)
                y_in = y_spr + arch_rise * t_a - 0.10
                y_out = min(y_crown_top, y_in + 0.95) if k not in (n_vous // 2,) else y_crown_top + 0.12
                u_x, u_z = BP(s_a, qn)
                pts_u.append((u_x, y_in, u_z, y_out))
            kx_mid = 0.5 * (pts_u[0][0] + pts_u[2][0])
            kz_mid = 0.5 * (pts_u[0][2] + pts_u[2][2])
            # outer face quad (toward qsign)
            q_a = BP(sh_arch * math.cos(a0), qn)
            q_m = BP(sh_arch * math.cos(0.5 * (a0 + a1)), qn)
            q_b = BP(sh_arch * math.cos(a1), qn)
            y_in_a = y_spr + arch_rise * math.sin(a0) - 0.12
            y_in_m = y_spr + arch_rise * math.sin(0.5 * (a0 + a1)) - 0.12
            y_in_b = y_spr + arch_rise * math.sin(a1) - 0.12
            depth_b = 0.95 if k != n_vous // 2 else 1.12
            y_o_a = min(y_crown_top, y_in_a + depth_b)
            y_o_m = min(y_crown_top + (0.12 if k == n_vous // 2 else 0.0), y_in_m + depth_b)
            y_o_b = min(y_crown_top, y_in_b + depth_b)
            mat_v = "BridgeVoussoirDE" if k % 2 == 0 else "BridgeAshlarDE"
            quad_facing(sc, [(q_a[0], y_in_a, q_a[1]), (q_m[0], y_in_m, q_m[1]), (q_m[0], y_o_m, q_m[1]), (q_a[0], y_o_a, q_a[1])],
                        mat_v, out_w=(vx * qsign, 0.0, vz * qsign))
            quad_facing(sc, [(q_m[0], y_in_m, q_m[1]), (q_b[0], y_in_b, q_b[1]), (q_b[0], y_o_b, q_b[1]), (q_m[0], y_o_m, q_m[1])],
                        mat_v, out_w=(vx * qsign, 0.0, vz * qsign))
            # projecting soffit lip of voussoir (underside facing water) for 3D relief
            q_ai = BP(sh_arch * math.cos(a0), qsign * (width * 0.5 - 0.02))
            q_bi = BP(sh_arch * math.cos(a1), qsign * (width * 0.5 - 0.02))
            quad_facing(sc, [(q_ai[0], y_in_a, q_ai[1]), (q_bi[0], y_in_b, q_bi[1]), (q_b[0], y_in_b, q_b[1]), (q_a[0], y_in_a, q_a[1])],
                        "BridgeVoussoirDE" if k % 2 == 0 else "BridgeAshlarDE", out_w=(0.0, -1.0, 0.0))
        # 2) Dressed ashlar spandrel panels above the arch up to deck fascia: 3 horizontal courses with staggered vertical joints
        for ci_ in range(3):
            y0c = y_crown_top + 0.10 + (0.34 * ci_)
            if ci_ == 0:
                y0c = y_crown_top + 0.08
            y1c = min(y_deck - 0.02, y0c + 0.32)
            if y1c - y0c < 0.08:
                continue
            # split horizontally into blocks following arch line (clip bottom to arch_y(s)+0.22)
            n_blk = 7 if ci_ % 2 == 0 else 6
            for kb_ in range(n_blk):
                s_a = -half_len + 0.9 + (2 * half_len - 1.8) * kb_ / n_blk
                s_b = -half_len + 0.9 + (2 * half_len - 1.8) * (kb_ + 1) / n_blk
                y_lo_a = max(y0c, arch_y(max(-sh_arch, min(sh_arch, s_a))) + 0.20)
                y_lo_b = max(y0c, arch_y(max(-sh_arch, min(sh_arch, s_b))) + 0.20)
                if y1c - max(y_lo_a, y_lo_b) < 0.08:
                    continue
                # spandrel block outer & inner faces
                pa, pb = BP(s_a, qf), BP(s_b, qf)
                mat_b = "BridgeAshlarDE" if (kb_ + ci_) % 3 else "BridgeVoussoirDE"
                quad_facing(sc, [(pa[0], y_lo_a, pa[1]), (pb[0], y_lo_b, pb[1]), (pb[0], y1c, pb[1]), (pa[0], y1c, pa[1])],
                            mat_b, out_w=(vx * qsign, 0.0, vz * qsign))
        # slim projecting string-course band at springing & below fascia
        for y_band, h_b in ((y_crown_top + 0.03, 0.11), (y_deck - 0.34, 0.10)):
            p_a = BP(-half_len + 0.9, qn)
            p_b = BP(half_len - 0.9, qn)
            add_beam(sc, (p_a[0], y_band, p_a[1]), (p_b[0], y_band, p_b[1]), 0.12, h_b, "BridgeVoussoirDE")
        # 3) End pilaster quoins at both abutment ends + cutwater-style corner piers
        for sgnq in (-1.0, 1.0):
            s_q = sgnq * (half_len - 0.55)
            px, pz = BP(s_q, qn)
            y_sp_top = y_deck - 0.42
            lx_, ly_, lz_ = loc(sc, px, y_bot_end + 0.25, pz)
            # square dressed-stone quoin pile rising from abutment to parapet base
            add_box_world_xz(sc, px - 0.34, pz - 0.34, px + 0.34, pz + 0.34, y_bot_end + 0.15, y_sp_top, "BridgeVoussoirDE")
            # alternating projecting quoin stones
            for kq_ in range(4):
                yq = y_bot_end + 0.7 + 0.62 * kq_
                if yq + 0.26 > y_sp_top:
                    break
                e_ = 0.44 if kq_ % 2 == 0 else 0.40
                add_box_world_xz(sc, px - e_, pz - e_, px + e_, pz + e_, yq, yq + 0.28, "BridgeAshlarDE")
    return (cx, cz, ux, uz)


def add_parterre_stone_kerb(sc, s0, s1, t0, t1, height=0.17, width=0.22, seg_len=2.3):
    """Cycle 4: continuous low sandstone box-kerb edging around a parterre compartment border (in s,t frame)."""
    # perimeter sides in (s,t): 4 edges centered on the compartment border line
    edges = [
        ((s0, t0), (s1, t0), 0.0),
        ((s1, t0), (s1, t1), 90.0),
        ((s1, t1), (s0, t1), 0.0),
        ((s0, t1), (s0, t0), 90.0),
    ]
    for (pa, pb, _ang) in edges:
        L = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        n = max(1, int(math.ceil(L / seg_len)))
        for k in range(n):
            fa = k / float(n)
            fb = (k + 1) / float(n)
            sa_ = pa[0] + (pb[0] - pa[0]) * fa
            ta_ = pa[1] + (pb[1] - pa[1]) * fa
            sb_ = pa[0] + (pb[0] - pa[0]) * fb
            tb_ = pa[1] + (pb[1] - pa[1]) * fb
            wa = PAR(sa_, ta_)
            wb = PAR(sb_, tb_)
            mL = math.hypot(wb[0] - wa[0], wb[1] - wa[1])
            if mL < 0.05:
                continue
            ang_loc = math.degrees(math.atan2(wb[1] - wa[1], wb[0] - wa[0]))
            mx_, mz_ = 0.5 * (wa[0] + wb[0]), 0.5 * (wa[1] + wb[1])
            # ground sampled at 4 corners of oriented box; use max ground + height for top, min - 0.4 buried base
            a_r = math.radians(ang_loc)
            ux_, uz_ = math.cos(a_r), math.sin(a_r)
            vx_, vz_ = -uz_, ux_
            gys = []
            for su in (-0.5 * mL - 0.02, 0.5 * mL + 0.02):
                for sv in (-0.5 * width - 0.02, 0.5 * width + 0.02):
                    gys.append(sc.ground_y(mx_ + ux_ * su + vx_ * sv, mz_ + uz_ * su + vz_ * sv))
            if any(sc.is_asphalt(mx_ + ux_ * su + vx_ * sv, mz_ + uz_ * su + vz_ * sv) for su in (-0.5 * mL, 0.5 * mL) for sv in (-0.5 * width, 0.5 * width)):
                continue
            y_top = max(gys) + height
            y_bot = min(gys) - 0.38
            add_oriented_box(sc, mx_, mz_, ang_loc, -0.5 * mL - 0.015, 0.5 * mL + 0.015, -0.5 * width, 0.5 * width,
                             y_bot, y_top, "SandstoneTrimDE", skip_bottom=True)


def add_parterre_tuft_cluster(sc, wx, wz, gy, mat_acc, mat_oval, mat_dia, seed=0, scale=1.0):
    """Cycle 6: enlarged, softened 3D botanical tuft relief (low soil mound + 4 angled alpha-MASK leaf cards + low multi-dome blooms)."""
    rng = random.Random(int(seed) * 53 + 17)
    sc_f = float(scale)
    # low raised soil mound
    lx, ly, lz = loc(sc, wx, gy + 0.048, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.075, 0.41 * sc_f, "PlanterSoilDE", segs=7, cap_top=True)
    # four angled alpha-mask leaf cards wrapping the bloom cluster (softens dome edges at close range)
    hh = rng.uniform(0.38, 0.52) * sc_f
    hw_c = rng.uniform(0.36, 0.48) * sc_f
    c_loc = sc.to_local(wx, gy + 0.095 + hh * 0.46, wz)
    ang_c = rng.uniform(0.0, math.pi)
    cx_, cz_ = math.cos(ang_c), math.sin(ang_c)
    vm = "BotanicalLeafMaskDE" if seed % 3 else "BotanicalLeafDarkDE"
    sc.add_foliage_card(c_loc, (cx_, -cz_, 0.0), (0.0, 0.0, 1.0), hw_c, hh * 0.74, mat_name=vm)
    sc.add_foliage_card(c_loc, (-cz_, -cx_, 0.0), (0.0, 0.0, 1.0), hw_c * 0.94, hh * 0.70, mat_name=vm)
    for ang_off, w_mul in ((0.78, 0.84), (2.32, 0.80)):
        ang_d = ang_c + ang_off
        sc.add_foliage_card(c_loc, (math.cos(ang_d), -math.sin(ang_d), 0.0), (0.0, 0.0, 1.0), hw_c * w_mul, hh * 0.64, mat_name=vm)
    # lower, more organic flower domes (slightly embedded with small offset clusters)
    for k, fm in enumerate((mat_acc, mat_oval, mat_dia)):
        ox = wx + rng.uniform(-0.30, 0.30) * sc_f
        oz = wz + rng.uniform(-0.30, 0.30) * sc_f
        lx, ly, lz = loc(sc, ox, gy + 0.088, oz)
        sc.mesh.add_cylinder_world(lx, ly, lz, lz + rng.uniform(0.085, 0.145) * sc_f, rng.uniform(0.17, 0.26) * sc_f, fm, segs=6, cap_top=True)


def build_baroque_parterre(sc):
    register_floral_materials(sc)
    # ---- 1. Gravel promenades (fine-segmented, skip wet depressions & asphalt) ----
    # Central grand axis along s (through fountain)
    axis_pts = [PAR(s, PAR_TC) for s in range(-50, 49, 5)]
    add_flat_strip(sc, axis_pts, 4.6, "ParkGravelWarmDE", y_off=0.042, seg_max=2.5, min_y=138.4)
    # North boundary promenade at t=-21.8, south border at t=5.9
    for t_row in (-21.9, 5.9):
        add_flat_strip(sc, [PAR(s, t_row) for s in range(-36, 37, 5)], 2.4, "ParkGravelDE", y_off=0.042, seg_max=3.0, min_y=138.4)
    # End cross promenades at s=-36 and s=+36
    for s_col in (-36.0, 36.0):
        add_flat_strip(sc, [PAR(s_col, t) for t in range(-20, 6, 4)], 2.2, "ParkGravelDE", y_off=0.042, seg_max=3.0, min_y=138.4)
    # Cross connections between central axis and boundary walks at s=-27, 0 (fountain roundel), +27
    for s_col in (-27.0, 27.0):
        add_flat_strip(sc, [PAR(s_col, -21.0), PAR(s_col, 5.5)], 2.0, "ParkGravelDE", y_off=0.042, seg_max=3.0, min_y=138.4)
    # Fountain roundel paved ring (gravel disc around basin)
    ring_r = 6.8
    fwx, fwz = PAR(0.0, PAR_TC)
    disc = [(fwx + ring_r * math.cos(2 * math.pi * k / 24), fwz + ring_r * math.sin(2 * math.pi * k / 24)) for k in range(24)]
    add_ground_poly(sc, disc, "ParkGravelDE", y_off=0.038)

    # Promenade from park gate at (6652,-6383) to west end of axis, loop along north shore of lowland
    west_axis = PAR(-50.0, PAR_TC)
    add_flat_strip(sc, [(6652.0, -6383.0), (6666.0, -6399.0), west_axis], 3.0, "ParkGravelWarmDE", y_off=0.043, seg_max=3.0, min_y=138.4)
    loop_a = [(6652.0, -6383.0), (6668.0, -6375.0), (6688.0, -6366.0), (6710.0, -6364.0), (6732.0, -6369.0), (6748.0, -6379.0)]
    add_flat_strip(sc, loop_a, 2.6, "ParkGravelDE", y_off=0.042, seg_max=3.0, min_y=138.5)
    add_flat_strip(sc, [(6688.0, -6366.0), (6678.0, -6388.0), (6674.0, -6402.0), PAR(-44.0, -16.5)], 2.3, "ParkGravelDE", y_off=0.041, seg_max=3.0, min_y=138.5)
    add_flat_strip(sc, [PAR(27.0, -21.4), PAR(27.0, 5.6), PAR(36.5, -4.0), (6746.0, -6463.0)], 2.2, "ParkGravelDE", y_off=0.042, seg_max=3.0, min_y=138.4)
    add_flat_strip(sc, [PAR(36.0, -14.0), PAR(42.0, -16.5)], 2.2, "ParkGravelDE", y_off=0.042, seg_max=3.0, min_y=139.2)
    # Footbridge landing paths connecting NE bridge (6770,-6458) and SW bridge (6706,-6402) to axes
    add_flat_strip(sc, [(6770.0, -6458.0), PAR(33.0, -17.0), PAR(27.0, -14.0)], 2.0, "ParkGravelDE", y_off=0.042, seg_max=2.5, min_y=139.0)
    add_flat_strip(sc, [(6706.0, -6402.0), PAR(-27.0, -6.0), PAR(-36.0, -8.0)], 2.0, "ParkGravelDE", y_off=0.042, seg_max=2.5, min_y=138.5)

    # ---- 2. Four symmetrical Baroque parterre compartments (fine terrain-conforming layered grids, ZERO z-fighting) ----
    # Each compartment is tessellated on a 1.0 x 0.55 m grid (max terrain bulge <= 0.9 cm):
    #   soil mulch base +0.040 -> lawn carpet +0.052 -> dark soil bed border +0.060 ->
    #   outer floral tapestry +0.068 -> central lozenge floral tapestry +0.076 ->
    #   oval accent tapestry +0.084 -> central boss +0.092
    # Every layer uses strictly different height offsets AND fine conforming meshes so nothing pokes or z-fights.
    comp_specs = [
        # (s0, s1, t0, t1, outer_floral, diamond_floral, oval_floral, accent_floral)
        (-33.0, -9.0, -19.4, -10.6, "ParterreFloralBurgundyDE", "ParterreFloralLavenderDE", "ParterreFloralGoldDE", "ParterreFloralRoseDE"),
        (9.0, 33.0, -19.4, -10.6, "ParterreFloralRoseDE", "ParterreFloralGoldDE", "ParterreFloralBurgundyDE", "ParterreFloralLavenderDE"),
        (-33.0, -9.0, -4.4, 4.6, "ParterreFloralGoldDE", "ParterreFloralBurgundyDE", "ParterreFloralLavenderDE", "ParterreFloralRoseDE"),
        (9.0, 33.0, -4.4, 4.6, "ParterreFloralLavenderDE", "ParterreFloralRoseDE", "ParterreFloralGoldDE", "ParterreFloralBurgundyDE"),
    ]
    seed_i = 420
    for (s0, s1, t0, t1, mat_out, mat_dia, mat_oval, mat_acc) in comp_specs:
        ms, mt = 0.5 * (s0 + s1), 0.5 * (t0 + t1)
        sc0, tc0 = 0.5 * (s1 - s0), 0.5 * (t1 - t0)
        # (a) Cycle 5: removed redundant hidden under-lawn soil perimeter strips (saves ~25 KiB + eliminates kerb slivers)
        # (b) Compartment fine-tessellated lawn panel covering surround right up to the sandstone kerb (+0.050)
        add_tiled_parterre_rect(sc, s0 + 0.115, s1 - 0.115, t0 + 0.115, t1 - 0.115,
                                "ParterreLawnTexDE", y_off=0.050, ds=1.20, dt=0.62, uv_m=3.0)
        # (b2) Cycle 4: continuous low sandstone box-kerb edging framing the compartment border
        add_parterre_stone_kerb(sc, s0, s1, t0, t1, height=0.17, width=0.22, seg_len=2.35)

        # Outer clipped boxwood border frame (crisp continuous low ribbon h~0.40m, 0.90m inset from edge)
        ins = 0.95
        rect_st = [(s0 + ins, t0 + ins), (s1 - ins, t0 + ins), (s1 - ins, t1 - ins), (s0 + ins, t1 - ins), (s0 + ins, t0 + ins)]
        add_parterre_box_ribbon(sc, rect_st, height=0.40, width=0.42, seed=seed_i, station=0.34, step=0.58)
        seed_i += 1

        # Dark soil ring inside outer boxwood border (+0.058)
        ins2 = ins + 0.48
        add_tiled_parterre_rect(sc, s0 + ins2, s1 - ins2, t0 + ins2, t1 - ins2,
                                "ParterreSoilMulchDE", y_off=0.058, ds=1.15, dt=0.58, uv_m=2.2)

        # (c) Outer floral tapestry inside soil border (+0.066), leaving lawn corners visible
        ins3 = ins2 + 0.42
        ds_dia = (s1 - s0) * 0.5 - ins3 - 0.55
        dt_dia = (t1 - t0) * 0.5 - ins3 - 0.45
        # Four diamond-edge wedges forming floral broderie bed around central lawn/diamond
        # Better: full inner rectangle floral field clipped around central diamond lawn:
        # Outer floral rectangle (+0.066)
        add_tiled_parterre_rect(sc, s0 + ins3, s1 - ins3, t0 + ins3, t1 - ins3,
                                mat_out, y_off=0.066, ds=0.9, dt=0.48, uv_m=3.1)

        # Central diamond clipped lawn bed with dark soil margin (+0.074 soil, +0.080 lawn -> wait keep monotonic)
        # Actually create inverted contrast: outer rectangle floral, central diamond dark-soil rim (+0.074),
        # inside diamond rich contrasting floral tapestry (+0.082), center oval lawn ring (+0.088), oval floral (+0.094), boss (+0.100)
        ds_l = ds_dia + 0.35
        dt_l = dt_dia + 0.25
        dia_outer = [PAR(ms, mt - dt_l), PAR(ms + ds_l, mt), PAR(ms, mt + dt_l), PAR(ms - ds_l, mt)]
        add_tiled_terrain_poly(sc, dia_outer, "ParterreSoilMulchDE", y_off=0.073, ds=0.95, dt=0.52,
                               bbox_st=(ms - ds_l, ms + ds_l, mt - dt_l, mt + dt_l), uv_m=2.2)
        dia_mid = [PAR(ms, mt - dt_l + 0.28), PAR(ms + ds_l - 0.35, mt), PAR(ms, mt + dt_l - 0.28), PAR(ms - ds_l + 0.35, mt)]
        add_tiled_terrain_poly(sc, dia_mid, mat_dia, y_off=0.081, ds=0.95, dt=0.52,
                               bbox_st=(ms - ds_l, ms + ds_l, mt - dt_l, mt + dt_l), uv_m=3.1)

        # Center oval soil margin (+0.087), oval floral accent (+0.093), inner boss (+0.099)
        rx_o, ry_o = 2.55, 1.10
        oval_outer = [PAR(ms + rx_o * math.cos(2 * math.pi * k / 24), mt + ry_o * math.sin(2 * math.pi * k / 24)) for k in range(24)]
        add_tiled_terrain_poly(sc, oval_outer, "ParterreSoilMulchDE", y_off=0.087, ds=0.6, dt=0.36,
                               bbox_st=(ms - rx_o, ms + rx_o, mt - ry_o, mt + ry_o), uv_m=2.0)
        rx_i, ry_i = 2.10, 0.86
        oval_inner = [PAR(ms + rx_i * math.cos(2 * math.pi * k / 24), mt + ry_i * math.sin(2 * math.pi * k / 24)) for k in range(24)]
        add_tiled_terrain_poly(sc, oval_inner, mat_oval, y_off=0.094, ds=0.55, dt=0.34,
                               bbox_st=(ms - rx_i, ms + rx_i, mt - ry_i, mt + ry_i), uv_m=3.0)
        rx_c, ry_c = 0.95, 0.42
        oval_boss = [PAR(ms + rx_c * math.cos(2 * math.pi * k / 18), mt + ry_c * math.sin(2 * math.pi * k / 18)) for k in range(18)]
        add_tiled_terrain_poly(sc, oval_boss, mat_acc, y_off=0.100, ds=0.45, dt=0.30,
                               bbox_st=(ms - rx_c, ms + rx_c, mt - ry_c, mt + ry_c), uv_m=2.8)

        # Inner lozenge broderie boxwood ribbon (continuous crisp low ribbon, aligned with floral diamond edge)
        ds_b = ds_dia - 0.15
        dt_b = dt_dia - 0.10
        dia_st = [(ms, mt - dt_b), (ms + ds_b, mt), (ms, mt + dt_b), (ms - ds_b, mt), (ms, mt - dt_b)]
        add_parterre_box_ribbon(sc, dia_st, height=0.36, width=0.34, seed=seed_i, station=0.32, step=0.56)
        seed_i += 1
        # Central oval boxwood ring ribbon (around oval flower accent)
        oval_pts = [PAR(ms + 2.95 * math.cos(2 * math.pi * k / 24), mt + 1.28 * math.sin(2 * math.pi * k / 24)) for k in range(25)]
        add_parterre_box_ribbon(sc, oval_pts, height=0.34, width=0.32, seed=seed_i, station=0.30, is_world=True, step=0.54)
        seed_i += 1
        # Diagonal spandrel floral/lavender accent beds in the four corners between diamond & rectangle
        for (csgn, ctgn) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            # small triangular corner floral accent clipped by fine grid
            p_c = PAR(ms + csgn * (sc0 - ins3 - 0.25), mt + ctgn * (tc0 - ins3 - 0.25))
            p_s = PAR(ms + csgn * (ds_l - 1.2), mt + ctgn * 0.15)
            p_t = PAR(ms + csgn * 0.3, mt + ctgn * (dt_l - 0.9))
            add_tiled_terrain_poly(sc, [p_c, p_s, p_t], mat_acc, y_off=0.074, ds=0.8, dt=0.45, uv_m=2.8)

        # Cycle 5: enlarged raised 3D botanical tuft relief along outer floral ring (scale 1.36)
        # + inner diamond-edge accents + corner spandrel plumes (20 clusters per compartment)
        rng_f = random.Random(seed_i * 31)
        seed_i += 1
        n_tufts = 20
        for ti in range(n_tufts):
            if ti < 12:
                if ti < 4:
                    ss = s0 + ins3 + 1.0 + (s1 - s0 - 2 * ins3 - 2.0) * ti / 3.0
                    tt = t0 + ins3 + 1.05
                elif ti < 8:
                    ss = s0 + ins3 + 1.0 + (s1 - s0 - 2 * ins3 - 2.0) * (ti - 4) / 3.0
                    tt = t1 - ins3 - 1.05
                else:
                    jj = ti - 8
                    tt = t0 + ins3 + 1.4 + (t1 - t0 - 2 * ins3 - 2.8) * jj / 3.0
                    ss = (s0 + ins3 + 1.05) if jj % 2 == 0 else (s1 - ins3 - 1.05)
                tsc = 1.36
            elif ti < 16:
                jj = ti - 12
                ss = ms + (ds_dia * 0.54) * (1 if jj % 2 == 0 else -1)
                tt = mt + (dt_dia * 0.40) * (1 if jj >= 2 else -1)
                tsc = 1.18
            else:
                jj = ti - 16
                ss = ms + (sc0 - ins3 - 0.55) * (1 if jj % 2 == 0 else -1)
                tt = mt + (tc0 - ins3 - 0.55) * (1 if jj >= 2 else -1)
                tsc = 1.16
            wx, wz = PAR(ss, tt)
            gy = sc.ground_y(wx, wz)
            fm_cycle = (mat_acc, mat_oval, mat_dia)
            add_parterre_tuft_cluster(sc, wx, wz, gy, fm_cycle[ti % 3], fm_cycle[(ti + 1) % 3], fm_cycle[(ti + 2) % 3], seed=seed_i + ti, scale=tsc)

    # Central fountain focal roundel
    build_fountain_focal(sc, 0.0, PAR_TC, radius=4.4)
    # Cycle 7: four carved sandstone urns with clipped shrubs at fountain roundel cardinal points
    for (ux_, uz_) in [(5.8, 0.0), (-5.8, 0.0), (0.0, 5.8), (0.0, -5.8)]:
        fx_u, fz_u = fwx + ux_, fwz + uz_
        if not (6637.5 <= fx_u <= 6792.5 and -6518.5 <= fz_u <= -6311.5) or sc.is_asphalt(fx_u, fz_u):
            continue
        gy_u = sc.ground_y(fx_u, fz_u)
        lx_u, ly_u, lz_u = loc(sc, fx_u, gy_u - 0.30, fz_u)
        sc.mesh.add_cylinder_world(lx_u, ly_u, lz_u, lz_u + 0.24, 0.40, "SandstoneTrimDE", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(lx_u, ly_u, lz_u + 0.24, lz_u + 0.42, 0.24, "SandstoneTrimDE", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(lx_u, ly_u, lz_u + 0.42, lz_u + 0.88, 0.30, "SandstoneTrimDE", segs=10, cap_top=False)
        sc.mesh.add_cylinder_world(lx_u, ly_u, lz_u + 0.88, lz_u + 1.00, 0.38, "SandstoneTrimDE", segs=10, cap_top=True)
        sc.mesh.add_cylinder_world(lx_u, ly_u, lz_u + 0.98, lz_u + 1.04, 0.29, "PlanterSoilDE", segs=10, cap_top=True)
        c_u = sc.to_local(fx_u, gy_u + 1.32, fz_u)
        sc.add_foliage_card(c_u, (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), 0.44, 0.34, mat_name="BotanicalLeafMaskDE")
        sc.add_foliage_card(c_u, (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), 0.42, 0.32, mat_name="BotanicalLeafDarkDE")
        sc.mesh.add_cylinder_world(lx_u, ly_u, lz_u + 1.02, lz_u + 1.25, 0.21, "BedFlowerRedDE" if abs(ux_) > 1.0 else "BedFlowerGoldDE", segs=7, cap_top=True)
        sc.register_collision_box(f"ks009_fountain_urn_{int(fx_u*10)}_{int(fz_u*10)}", "urn", fx_u, fz_u, 0.78, 0.78, 0.0, gy_u - 0.30, 1.40)
    # Octagonal Baroque pavilion
    build_baroque_pavilion(sc, 6746.0, -6468.0)

    # ---- 3. Two arched stone footbridges across the real diagonal canal ----
    build_arched_stone_bridge(sc, 6770.0, -6458.0, 50.0, half_len=14.6, width=3.0)
    build_arched_stone_bridge(sc, 6706.0, -6402.0, 61.0, half_len=12.2, width=2.8)
    # Cycle 7: benches, litter bins & sandstone bollards at all 4 canal-bridge landings
    for (bx_l, bz_l, byaw_l) in [(6778.4, -6444.1, 140.0), (6761.4, -6472.0, 320.0), (6714.5, -6391.0, 151.0), (6697.6, -6412.9, 331.0)]:
        if 6637.5 <= bx_l <= 6792.5 and -6518.5 <= bz_l <= -6311.5 and not sc.is_asphalt(bx_l, bz_l) and sc.ground_y(bx_l, bz_l) > 138.8:
            try:
                add_compact_park_bench(sc, (bx_l, bz_l), yaw=byaw_l, length=1.8)
            except Exception:
                pass
    for (nx_l, nz_l) in [(6780.7, -6445.6), (6757.9, -6468.6), (6710.9, -6389.0), (6701.2, -6414.8)]:
        if 6637.5 <= nx_l <= 6792.5 and -6518.5 <= nz_l <= -6311.5 and not sc.is_asphalt(nx_l, nz_l) and sc.ground_y(nx_l, nz_l) > 138.8:
            add_park_litter_bin(sc, nx_l, nz_l)
    for (ax_l, az_l) in [(6782.2, -6446.4), (6779.3, -6444.0), (6760.7, -6472.0), (6757.8, -6469.6),
                          (6714.6, -6390.4), (6711.3, -6388.5), (6700.7, -6415.5), (6697.4, -6413.6)]:
        if 6637.5 <= ax_l <= 6792.5 and -6518.5 <= az_l <= -6311.5 and not sc.is_asphalt(ax_l, az_l) and sc.ground_y(ax_l, az_l) > 138.8:
            add_sandstone_axis_bollard(sc, ax_l, az_l)

    # Cycle 8: interpretive park map boards + timber handrail marker posts at all 4 canal-bridge landings
    for (mbx, mbz, mbot, mtitle, msub) in [
        (6779.66, -6443.53, (0.64, -0.77), "KARLSAUE PARKPLAN", "ORANGERIE / FULDA CANAL"),
        (6760.34, -6472.47, (-0.64, 0.77), "KARLSAUE PARKPLAN", "FUCHSBAU / SIEBENBERG"),
        (6714.84, -6389.98, (-0.77, -0.64), "KARLSAUE PARKPLAN", "PARTERRE / FONTANE"),
        (6697.16, -6414.02, (0.77, 0.64), "KARLSAUE PARKPLAN", "HESSENKAMPFBAHN"),
    ]:
        if 6637.5 <= mbx <= 6792.5 and -6518.5 <= mbz <= -6311.5 and not sc.is_asphalt(mbx, mbz) and sc.ground_y(mbx, mbz) > 138.8:
            add_park_map_board(sc, mbx, mbz, mbot, mtitle, msub)

    # Cycle 9: 2 weathered basalt boulder clusters on dry canal banks flanking the NE footbridge
    for (bkx, bkz) in [(6768.5, -6469.8), (6759.6, -6462.3)]:
        if not (6637.5 <= bkx <= 6792.5 and -6518.5 <= bkz <= -6311.5) or sc.is_asphalt(bkx, bkz):
            continue
        gy_bk = sc.ground_y(bkx, bkz)
        if gy_bk < 138.38:
            continue
        for (ox_, oz_, rad_, h_) in [(0.0, 0.0, 0.52, 0.62), (0.62, 0.46, 0.36, 0.44), (-0.48, 0.52, 0.30, 0.36)]:
            lx_, ly_, lz_ = loc(sc, bkx + ox_, gy_bk - 0.28, bkz + oz_)
            sc.mesh.add_cylinder_world(lx_, ly_, lz_, lz_ + 0.28 + h_, rad_, "BoulderBasaltDE", segs=5, cap_top=True)

    # Cycle 10: 4 reed/tall-grass clumps beside the NE bridge boulder clusters on wet margin
    rng_nr = random.Random(8810)
    for nr_i, (rx_, rz_) in enumerate([(6772.5, -6472.5), (6771.0, -6470.5), (6762.0, -6459.5), (6773.0, -6469.5)]):
        if 6637.5 <= rx_ <= 6792.5 and -6518.5 <= rz_ <= -6311.5 and not sc.is_asphalt(rx_, rz_):
            gy_r = sc.ground_y(rx_, rz_)
            if 137.65 <= gy_r <= 138.52 and math.hypot(rx_ - 6770.0, rz_ + 6458.0) > 3.6:
                add_reed_clump(sc, rx_, rz_, rng_nr, mat_choice=nr_i)

    # ---- 4. Live water engine preserved: reed/cattail shoreline fringes only (ZERO water sheets over basins) ----
    rng = random.Random(9009)
    n_reed = 0
    for _ in range(950):
        rx = rng.uniform(6688.0, 6793.0)
        rz = rng.uniform(-6492.0, -6386.0)
        if rx > 6792.5 or rz < -6518.5:
            continue
        gy = sc.ground_y(rx, rz)
        if not (137.72 <= gy <= 138.50):
            continue
        if sc.is_asphalt(rx, rz):
            continue
        if math.hypot(rx - 6770.0, rz + 6458.0) < 3.4 or math.hypot(rx - 6706.0, rz + 6402.0) < 3.2:
            continue
        if rng.random() < 0.28:
            continue
        add_reed_clump(sc, rx, rz, rng, mat_choice=n_reed)
        n_reed += 1
        if n_reed >= 220:
            break
    for _ in range(140):
        rx = rng.uniform(6640.0, 6792.0)
        rz = rng.uniform(-6366.0, -6312.0)
        gy = sc.ground_y(rx, rz)
        if not (138.10 <= gy <= 138.42):
            continue
        if sc.is_asphalt(rx, rz):
            continue
        add_reed_clump(sc, rx, rz, rng, mat_choice=n_reed)
        n_reed += 1
        if n_reed >= 290:
            break

    # ---- 5. Benches & lanterns ----
    bench_pts = [
        PAR(-22.0, -5.9), PAR(-11.0, -5.9), PAR(11.0, -5.9), PAR(22.0, -5.9),
        PAR(-17.0, -9.15), PAR(17.0, -9.15), PAR(-17.0, -1.85), PAR(17.0, -1.85),
        PAR(-33.5, -5.9), PAR(33.5, -5.9), PAR(0.0, 4.7),
        (6654.0, -6388.0), (6672.0, -6374.0), (6702.0, -6369.0), (6734.0, -6367.0),
    ]
    for bx, bz in bench_pts:
        if not (6637.5 <= bx <= 6792.5 and -6518.5 <= bz <= -6311.5):
            continue
        if sc.is_asphalt(bx, bz) or sc.ground_y(bx, bz) < 138.8:
            continue
        try:
            add_compact_park_bench(sc, (bx, bz), yaw=_bench_yaw_towards(bx, bz, fwx, fwz), length=1.8)
        except Exception:
            pass
    for (ls, lt) in [(-34.0, -5.9), (-22.0, -9.2), (-10.0, -5.9), (10.0, -5.9), (22.0, -9.2), (34.0, -5.9),
                     (-28.0, -20.9), (-14.0, -20.9), (0.0, -20.9), (14.0, -20.9), (28.0, -20.9),
                     (-28.0, 5.0), (-14.0, 5.0), (14.0, 5.0), (28.0, 5.0), (-36.0, -12.0), (36.0, -12.0)]:
        lx_w, lz_w = PAR(ls, lt)
        if 6637.5 <= lx_w <= 6792.5 and -6518.5 <= lz_w <= -6311.5 and not sc.is_asphalt(lx_w, lz_w) and sc.ground_y(lx_w, lz_w) > 138.8:
            add_sky_lantern(sc, lx_w, lz_w)

    # Cycle 6: sandstone bollard edging along the grand axis (pair rhythm flanking the 4.6 m gravel promenade)
    for s_b in (-34.0, -27.0, -20.0, -13.0, 13.0, 20.0, 27.0, 34.0):
        for dt_b in (-2.72, 2.72):
            bx_b, bz_b = PAR(s_b, PAR_TC + dt_b)
            if 6637.5 <= bx_b <= 6792.5 and -6518.5 <= bz_b <= -6311.5 and sc.ground_y(bx_b, bz_b) > 138.8:
                add_sandstone_axis_bollard(sc, bx_b, bz_b)

    # Cycle 6: park litter bins beside main promenade benches
    for (bs_n, bt_n) in [(-21.2, -5.2), (21.2, -5.2), (-16.0, -9.8), (16.0, -9.8), (-27.5, 4.6), (27.5, 4.6)]:
        bx_n, bz_n = PAR(bs_n, bt_n)
        if 6637.5 <= bx_n <= 6792.5 and -6518.5 <= bz_n <= -6311.5 and sc.ground_y(bx_n, bz_n) > 138.8:
            add_park_litter_bin(sc, bx_n, bz_n)

    # Cycle 6: park wayfinding steles at west/east axis entrances & fountain cross-walk
    for (ws_, wt_, wmain, wbg) in [
        (-40.5, -10.4, "KARLSAUE PARTERRE", (26, 82, 54)),
        (38.5, -10.2, "ORANGERIE / FULDA", (28, 72, 58)),
        (-8.0, -13.8, "FUCHSBAU / CASCADE", (70, 34, 30)),
    ]:
        wwx, wwz = PAR(ws_, wt_)
        if 6637.5 <= wwx <= 6792.5 and -6518.5 <= wwz <= -6311.5 and not sc.is_asphalt(wwx, wwz) and sc.ground_y(wwx, wwz) > 138.8:
            wblades = [(wmain, 45.0, wbg), ("HESSENKAMPFBAHN" if ws_ < 0 else "KARLSAUE PARTERRE", 225.0, (24, 56, 48))]
            add_wayfinding_sign(sc, wwx, wwz, main_text=wmain, bg_rgb=wbg, blades=wblades)

    # Cycle 7: south canal-promenade sandstone bollards & accent rhythm
    for (bs_b, bt_b) in [(-33.0, 7.35), (-27.0, 7.35), (-14.0, 7.35), (27.0, 7.35), (30.0, 7.35)]:
        bx_s, bz_s = PAR(bs_b, bt_b)
        if 6637.5 <= bx_s <= 6792.5 and -6518.5 <= bz_s <= -6311.5 and not sc.is_asphalt(bx_s, bz_s) and sc.ground_y(bx_s, bz_s) > 138.8:
            add_sandstone_axis_bollard(sc, bx_s, bz_s)

    # Cycle 7: octagonal sandstone tree-pit seats encircling three south-avenue linden trunks
    for s_seat in (-20.0, 7.0, 34.0):
        sx_p, sz_p = PAR(s_seat, 8.9)
        if not (6637.5 <= sx_p <= 6792.5 and -6518.5 <= sz_p <= -6311.5) or sc.is_asphalt(sx_p, sz_p):
            continue
        gy_s = sc.ground_y(sx_p, sz_p)
        lx_s, ly_s, lz_s = loc(sc, sx_p, gy_s - 0.30, sz_p)
        # octagonal sandstone drum seat (3 tiers: plinth, seat drum, chamfered cap)
        sc.mesh.add_cylinder_world(lx_s, ly_s, lz_s, lz_s + 0.14, 1.18, "SandstoneTrimDE", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(lx_s, ly_s, lz_s + 0.14, lz_s + 0.68, 1.06, "SandstoneTrimDE", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(lx_s, ly_s, lz_s + 0.68, lz_s + 0.74, 1.12, "SandstoneTrimDE", segs=8, cap_top=True)
        # recessed dark soil/mulch ring inset around trunk
        sc.mesh.add_cylinder_world(lx_s, ly_s, lz_s + 0.70, lz_s + 0.78, 0.78, "PlanterSoilDE", segs=8, cap_top=True)
        # tree-guard iron collar around trunk
        sc.mesh.add_cylinder_world(lx_s, ly_s, lz_s + 0.74, lz_s + 0.86, 0.36, "DarkMetalFrameDE", segs=8, cap_top=False)
        sc.register_collision_box(f"ks009_tree_seat_{int(sx_p*10)}_{int(sz_p*10)}", "tree_seat",
                                  sx_p, sz_p, 2.36, 2.36, 0.0, gy_s - 0.30, 0.74)

    # Park entrance gate piers
    for gx, gz in [(6650.2, -6385.2), (6654.0, -6381.4), (6645.8, -6379.4), (6649.6, -6376.4)]:
        if not sc.is_asphalt(gx, gz):
            gy = sc.ground_y(gx, gz)
            add_box_world_xz(sc, gx - 0.42, gz - 0.42, gx + 0.42, gz + 0.42, gy - 1.0, gy + 2.15, "SandstoneTrimDE")
            add_box_world_xz(sc, gx - 0.54, gz - 0.54, gx + 0.54, gz + 0.54, gy + 2.15, gy + 2.34, "SandstoneTrimDE")
            add_box_world_xz(sc, gx - 0.24, gz - 0.24, gx + 0.24, gz + 0.24, gy + 2.34, gy + 2.78, "DarkMetalFrameDE")

    # Cycle 8/9: 4 potted precast planters welcoming visitors at the Auedamm park entrance
    for (epx, epz, eseed) in [(6656.8, -6386.0, 911), (6644.8, -6375.6, 922), (6656.4, -6379.2, 933), (6643.2, -6384.6, 944)]:
        if 6637.5 <= epx <= 6792.5 and -6518.5 <= epz <= -6311.5 and not sc.is_asphalt(epx, epz):
            try:
                add_compact_hex_planter(sc, (epx, epz), yaw=135.0, radius=0.60, height=0.70, seed=eseed)
            except Exception:
                pass

    # Cycle 9: slim dark-metal post-and-rail wing fences extending from Auedamm gate piers along the entrance walk
    for (gpx, gpz, fdx, fdz) in [(6650.2, -6385.2, -0.752, -0.658), (6654.0, -6381.4, 0.752, 0.658)]:
        wing_len = 4.5
        n_posts = 4
        prev_rail = None
        for kp in range(n_posts):
            dist_k = (kp / float(n_posts - 1)) * wing_len
            px = gpx + fdx * dist_k
            pz = gpz + fdz * dist_k
            if sc.is_asphalt(px, pz):
                prev_rail = None
                continue
            gy_p = sc.ground_y(px, pz)
            add_box_world_xz(sc, px - 0.038, pz - 0.038, px + 0.038, pz + 0.038, gy_p - 0.28, gy_p + 0.98, "DarkMetalFrameDE")
            add_box_world_xz(sc, px - 0.058, pz - 0.058, px + 0.058, pz + 0.058, gy_p + 0.98, gy_p + 1.04, "DarkMetalFrameDE")
            cur_top = (px, gy_p + 0.84, pz)
            cur_mid = (px, gy_p + 0.44, pz)
            if prev_rail is not None:
                add_beam(sc, prev_rail[0], cur_top, 0.055, 0.055, "DarkMetalFrameDE")
                add_beam(sc, prev_rail[1], cur_mid, 0.045, 0.045, "DarkMetalFrameDE")
            prev_rail = (cur_top, cur_mid)
        mid_x = gpx + fdx * wing_len * 0.5
        mid_z = gpz + fdz * wing_len * 0.5
        gy_m = sc.ground_y(mid_x, mid_z)
        sc.register_collision_box(f"ks009_gate_rail_{int(abs(gpx)*10)}_{int(abs(gpz)*10)}", "railing",
                                  mid_x, mid_z, wing_len, 0.16, math.degrees(math.atan2(fdz, fdx)), gy_m - 0.28, 1.04)
    # Cycle 10/12: oriented sandstone gate nameplate mounted at wing1 railing facing the entrance walk
    gnx, gnz = 6650.2 - 0.752 * 2.8, -6385.2 - 0.658 * 2.8
    if not sc.is_asphalt(gnx, gnz):
        gy_gn = sc.ground_y(gnx, gnz)
        ang_gn = math.degrees(math.atan2(-0.658, -0.752))  # pillar runs along railing; slab faces (0.658, 0, -0.752)
        add_oriented_box(sc, gnx, gnz, ang_gn, -0.36, 0.36, -0.15, 0.15, gy_gn - 0.28, gy_gn + 0.98, "SandstoneTrimDE")
        add_oriented_box(sc, gnx, gnz, ang_gn, -0.40, 0.40, -0.18, 0.18, gy_gn + 0.98, gy_gn + 1.04, "SandstoneTrimDE")
        gn_tex = sc.mat_bank.make_shop_sign_tex("KARLSAUE", bg_rgb=(74, 58, 34), fg_rgb=(255, 240, 182))
        add_upright_sign(sc, (gnx + 0.658 * 0.165, gy_gn + 0.76, gnz - 0.752 * 0.165), (0.658, 0.0, -0.752), 0.58, 0.19, gn_tex)
        add_upright_sign(sc, (gnx - 0.658 * 0.165, gy_gn + 0.76, gnz + 0.752 * 0.165), (-0.658, 0.0, 0.752), 0.58, 0.19, gn_tex)

    # Cycle 10: extra compact armrest bench along canal bridge 1 east landing approach
    bnx_, bnz_ = 6781.5, -6439.5
    if 6637.5 <= bnx_ <= 6792.5 and -6518.5 <= bnz_ <= -6311.5 and not sc.is_asphalt(bnx_, bnz_):
        try:
            add_compact_park_bench(sc, (bnx_, bnz_), yaw=140.0, length=1.8, with_armrests=True)
        except Exception:
            pass
    # Cycle 11: low carved sandstone bench/planter at NE canal bridge east landing (6786.0,-6452.0)
    nbsx, nbsz = 6786.0, -6452.0
    if 6637.5 <= nbsx <= 6792.5 and -6518.5 <= nbsz <= -6311.5 and not sc.is_asphalt(nbsx, nbsz):
        gy_nb = sc.ground_y(nbsx, nbsz)
        add_oriented_box(sc, nbsx, nbsz, 50.0, -1.25, 1.25, -0.78, 0.78, gy_nb - 0.30, gy_nb + 0.44, "SandstoneTrimDE")
        add_oriented_box(sc, nbsx, nbsz, 50.0, -1.33, 1.33, -0.84, 0.84, gy_nb + 0.44, gy_nb + 0.52, "SandstoneTrimDE")
        add_oriented_box(sc, nbsx, nbsz, 50.0, -1.02, 1.02, -0.54, 0.54, gy_nb + 0.50, gy_nb + 0.56, "ParkGravelDE")
        # low flower domes in gravel seat recess
        for ox_ in (-0.62, 0.0, 0.62):
            lx_, ly_, lz_ = loc(sc, nbsx + ox_ * 0.643, gy_nb + 0.54, nbsz + ox_ * 0.766)
            sc.mesh.add_cylinder_world(lx_, ly_, lz_, lz_ + 0.11, 0.16, "BedFlowerRedDE" if ox_ == 0.0 else "BedFlowerGoldDE", segs=6, cap_top=True)
        sc.register_collision_box("ks009_ne_landing_bench_planter", "bench_planter", nbsx, nbsz, 2.66, 1.68, 50.0, gy_nb - 0.30, 0.56)

    # Cycle 8/9: north canal promenade overlook benches (with armrests) & litter bins
    north_yaw = math.degrees(math.atan2(-PAR_V[0], PAR_V[1]))
    for (ns_, nt_) in [(-18.0, -21.3), (18.0, -21.3)]:
        nbx, nbz = PAR(ns_, nt_)
        if 6637.5 <= nbx <= 6792.5 and -6518.5 <= nbz <= -6311.5 and not sc.is_asphalt(nbx, nbz) and sc.ground_y(nbx, nbz) > 138.8:
            try:
                add_compact_park_bench(sc, (nbx, nbz), yaw=north_yaw, length=1.8, with_armrests=True)
            except Exception:
                pass
    for (nbs, nbt) in [(-16.8, -21.0), (16.8, -21.0)]:
        nbinx, nbinz = PAR(nbs, nbt)
        if 6637.5 <= nbinx <= 6792.5 and -6518.5 <= nbinz <= -6311.5 and sc.ground_y(nbinx, nbinz) > 138.8:
            add_park_litter_bin(sc, nbinx, nbinz)

    # Cycle 9: coin-operated viewing binocular pod at north canal promenade overlook (PAR(-22.5, -20.6))
    bx_pod, bz_pod = PAR(-22.5, -20.6)
    if 6637.5 <= bx_pod <= 6792.5 and -6518.5 <= bz_pod <= -6311.5 and not sc.is_asphalt(bx_pod, bz_pod):
        gy_pod = sc.ground_y(bx_pod, bz_pod)
        lx_p, ly_p, lz_p = loc(sc, bx_pod, gy_pod - 0.28, bz_pod)
        # stepped cast-iron pedestal & flared base
        sc.mesh.add_cylinder_world(lx_p, ly_p, lz_p, lz_p + 0.20, 0.34, "StepConcreteDE", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(lx_p, ly_p, lz_p + 0.20, lz_p + 0.36, 0.16, "DarkMetalFrameDE", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(lx_p, ly_p, lz_p + 0.36, lz_p + 1.28, 0.075, "DarkMetalFrameDE", segs=8, cap_top=True)
        # pivot collar + twin-barrel binocular housing aimed north toward the lion monument / canal
        sc.mesh.add_cylinder_world(lx_p, ly_p, lz_p + 1.28, lz_p + 1.40, 0.13, "DarkMetalFrameDE", segs=8, cap_top=True)
        ang_pod = north_yaw
        add_oriented_box(sc, bx_pod, bz_pod, ang_pod, -0.06, 0.46, -0.17, 0.17, gy_pod + 1.36, gy_pod + 1.56, "BinSteelGreenDE")
        for q_sign in (-1.0, 1.0):
            add_oriented_box(sc, bx_pod, bz_pod, ang_pod, 0.34, 0.58, q_sign * 0.095 - 0.065, q_sign * 0.095 + 0.065,
                             gy_pod + 1.39, gy_pod + 1.54, "DarkMetalFrameDE")
            # dark optical glass lens on front face
            add_oriented_box(sc, bx_pod, bz_pod, ang_pod, 0.572, 0.595, q_sign * 0.095 - 0.048, q_sign * 0.095 + 0.048,
                             gy_pod + 1.415, gy_pod + 1.515, "DarkWindowDE")
        # slanted coin box on pedestal side
        add_oriented_box(sc, bx_pod, bz_pod, ang_pod, -0.02, 0.20, -0.13, 0.13, gy_pod + 0.86, gy_pod + 1.06, "StepConcreteDE")
        # Cycle 10/12: KARLSAUE plaque on coin-box front + viewing-direction inset above lenses (facing +PAR_U, pod front)
        pod_tex = sc.mat_bank.make_shop_sign_tex("KARLSAUE", bg_rgb=(74, 58, 34), fg_rgb=(255, 240, 182))
        add_upright_sign(sc, (bx_pod + 0.212 * PAR_U[0], gy_pod + 0.96, bz_pod + 0.212 * PAR_U[1]), (PAR_U[0], 0.0, PAR_U[1]), 0.27, 0.115, pod_tex)
        add_upright_sign(sc, (bx_pod - 0.03 * PAR_U[0], gy_pod + 0.96, bz_pod - 0.03 * PAR_U[1]), (-PAR_U[0], 0.0, -PAR_U[1]), 0.27, 0.115, pod_tex)
        dir_tex = sc.mat_bank.make_shop_sign_tex("LOEWENDENKMAL / FULDA", bg_rgb=(22, 42, 34), fg_rgb=(236, 232, 204))
        pod_cx = bx_pod + 0.20 * PAR_U[0]
        pod_cz = bz_pod + 0.20 * PAR_U[1]
        add_oriented_box(sc, pod_cx, pod_cz, ang_pod, -0.03, 0.30, -0.18, 0.18, gy_pod + 1.56, gy_pod + 1.68, "BinSteelGreenDE")
        add_upright_sign(sc, (pod_cx + 0.305 * PAR_U[0], gy_pod + 1.62, pod_cz + 0.305 * PAR_U[1]), (PAR_U[0], 0.0, PAR_U[1]), 0.36, 0.095, dir_tex)
        add_upright_sign(sc, (pod_cx - 0.305 * PAR_U[0], gy_pod + 1.62, pod_cz - 0.305 * PAR_U[1]), (-PAR_U[0], 0.0, -PAR_U[1]), 0.36, 0.095, dir_tex)
        sc.register_collision_box(f"ks009_binocular_pod", "binocular", bx_pod, bz_pod, 0.62, 0.62, ang_pod, gy_pod - 0.28, 1.60)

    # ---- 6. Dense iconic Karlsaue double linden allees & bosquet trees (75+ trees in north park) ----
    tree_pts = []
    # Double straight linden avenue along north canal edge (t=-23.8 and t=-30.5), 9m spacing
    for s in range(-42, 43, 9):
        tree_pts.append((*PAR(float(s), -23.8), "linden"))
    for s in range(-38, 43, 9):
        tree_pts.append((*PAR(float(s), -30.8), "oak" if (s // 9) % 2 else "linden"))
    # Second parallel row further north (t=-37.5 where inside sector)
    for s in range(-34, 43, 9):
        tree_pts.append((*PAR(float(s), -37.2), "birch" if (s // 9) % 2 else "linden"))
    # South canal / lowland border avenue (t=+8.9 and t=+15.0 where dry)
    for s in range(-38, 43, 9):
        tree_pts.append((*PAR(float(s), 8.9), "linden" if (s // 9) % 2 == 0 else "birch"))
    for s in range(-34, 43, 9):
        p_try = PAR(float(s), 13.5)
        if sc.ground_y(*p_try) >= 138.55:
            tree_pts.append((*p_try, "oak" if (s // 9) % 2 else "linden"))
    # End cross allee rows at s=-39.5 and s=+39.5 (vertical bosquet edges; Cycle 5: skip t=-7 at grand axis opening)
    for t in range(-34, 12, 9):
        if abs(t - PAR_TC) < 5.0:
            continue
        tree_pts.append((*PAR(-39.5, float(t)), "linden" if (t // 9) % 2 else "oak"))
    for t in range(-34, 12, 9):
        if abs(t - PAR_TC) < 5.0:
            continue
        tree_pts.append((*PAR(39.5, float(t)), "linden" if (t // 9) % 2 else "oak"))
    # Cycle 5: relocated two axis-entry trees to open the formal grand-axis vista (native tree count preserved)
    tree_pts += [(6650.0, -6476.0, "linden"), (6684.0, -6478.0, "linden")]
    # Outer perimeter & bosquet cluster groves
    tree_pts += [
        (6644.0, -6352.0, "oak"), (6640.0, -6368.0, "linden"), (6642.0, -6394.0, "oak"),
        (6639.5, -6412.0, "linden"), (6644.0, -6440.0, "oak"), (6662.0, -6496.0, "conifer"),
        (6646.0, -6492.0, "oak"), (6654.0, -6508.0, "linden"), (6668.0, -6512.0, "oak"),
        (6684.0, -6514.0, "linden"), (6700.0, -6512.0, "birch"), (6716.0, -6508.0, "oak"),
        (6732.0, -6504.0, "linden"), (6748.0, -6500.0, "oak"), (6764.0, -6494.0, "linden"),
        (6778.0, -6488.0, "birch"), (6788.0, -6498.0, "oak"), (6786.0, -6510.0, "linden"),
        (6772.0, -6514.0, "conifer"), (6756.0, -6516.0, "oak"), (6738.0, -6516.0, "linden"),
        (6720.0, -6516.0, "oak"), (6702.0, -6516.0, "linden"), (6686.0, -6516.0, "birch"),
        (6774.0, -6470.0, "oak"), (6778.0, -6450.0, "linden"), (6786.0, -6432.0, "oak"),
        (6788.0, -6412.0, "birch"), (6778.0, -6394.0, "linden"), (6790.0, -6378.0, "oak"),
        (6764.0, -6384.0, "linden"), (6756.0, -6400.0, "conifer"),
        (6656.0, -6342.0, "oak"), (6664.0, -6324.0, "linden"), (6680.0, -6318.0, "oak"),
        (6700.0, -6315.0, "linden"), (6720.0, -6316.0, "birch"), (6742.0, -6318.0, "oak"),
        (6760.0, -6322.0, "linden"), (6774.0, -6330.0, "oak"), (6786.0, -6344.0, "linden"),
        (6662.0, -6412.0, "oak"), (6666.0, -6444.0, "linden"), (6668.0, -6476.0, "oak"),
        (6684.0, -6490.0, "linden"), (6702.0, -6496.0, "oak"), (6722.0, -6494.0, "birch"),
        (6742.0, -6488.0, "linden"), (6758.0, -6482.0, "oak"),
        # Additional bosquet infill trees along canal banks & lowland dry rim
        (6648.0, -6382.0, "birch"), (6654.0, -6408.0, "linden"), (6652.0, -6432.0, "oak"),
        (6654.0, -6456.0, "linden"), (6656.0, -6484.0, "oak"), (6660.0, -6504.0, "birch"),
        (6676.0, -6504.0, "linden"), (6744.0, -6492.0, "oak"), (6760.0, -6484.0, "linden"),
        (6770.0, -6506.0, "oak"), (6782.0, -6472.0, "linden"), (6784.0, -6444.0, "oak"),
        (6782.0, -6420.0, "birch"), (6784.0, -6360.0, "oak"), (6772.0, -6346.0, "linden"),
        (6754.0, -6338.0, "birch"), (6732.0, -6332.0, "oak"), (6710.0, -6328.0, "linden"),
        (6688.0, -6334.0, "oak"), (6668.0, -6348.0, "linden"),
        # Cycle 4: dry-bank canal edge linden/oak framing (live Sierra Water 100% uncovered)
        # (positions kept clear of parterre compartments, grand axis and pavilion)
        (6758.0, -6472.0, "linden"), (6776.0, -6441.0, "linden"), (6738.0, -6396.0, "linden"),
        (6720.0, -6380.0, "linden"), (6770.0, -6434.0, "oak"), (6790.0, -6462.0, "oak"),
        (6708.0, -6390.0, "oak"), (6766.0, -6478.0, "oak"), (6792.0, -6428.0, "linden"),
        (6776.0, -6410.0, "oak"),
    ]
    placed = []
    for ti, (tx, tz, sp) in enumerate(tree_pts):
        if not (6638.0 <= tx <= 6792.8 and -6518.4 <= tz <= -6311.5):
            continue
        if sc.is_asphalt(tx, tz):
            continue
        if sc.ground_y(tx, tz) < 138.55:
            continue
        if any(math.hypot(tx - px, tz - pz) < 6.8 for px, pz in placed):
            continue
        placed.append((tx, tz))
        sc.add_tree((tx, tz), species=sp, scale=0.98 + 0.07 * (ti % 3), yaw_deg=(ti * 79 + 31) % 360, name=f"park_tree_{ti}")
    print(f"[ks009] north park block reeds={n_reed} trees={len(placed)}")


def _bench_yaw_towards(bx, bz, tx, tz):
    return math.degrees(math.atan2(tx - bx, tz - bz)) + 90.0


def build_karlsaue_north_park(sc, gt):
    register_materials(sc)
    # Cycle 8: solid slate for pavilion dome & bridge/urn bases -> reclaims ~140 KiB redundant roof_slate maps (park <= 3.05 MiB)
    _downgrade_pbr_to_solid(sc, "roof_slate_de", (0.22, 0.23, 0.25), 0.74, 0.0, 0.24)
    build_baroque_parterre(sc)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def register_scenes_grounded(sector_id, specs, supersedes=None):
    """Atomic registration identical to kbk.register_sector_scenes, but emits groundAnchor=[anchor_x, anchor_z]."""
    sec = kbk.ksh.load_sector(sector_id)
    bbox = [float(v) for v in sec["bbox_world"]]
    sup = list(supersedes) if supersedes is not None else list(sec.get("existing_landmark_ids") or [])
    forbidden = kbk.collect_retained_other_masks(sector_id, supersedes=sup)

    placed_trees = []
    try:
        lm_now = json.load(open(kbk.ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        for b in lm_now.get("buildings", []) or []:
            if b.get("sectorId") == sector_id or str(b.get("id", "")) in set(sup):
                continue
            bid_l = str(b.get("id", "")).lower()
            glb_l = os.path.basename(str(b.get("glb") or "")).lower()
            if "_tree_" in bid_l or "tree_" in glb_l:
                tx, tz = float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0)
                if (bbox[0] - 10.0 <= tx <= bbox[1] + 10.0) and (bbox[2] - 10.0 <= tz <= bbox[3] + 10.0):
                    placed_trees.append((tx, tz))
    except Exception:
        pass

    entries = []
    coll_by_id = {}
    tree_idx = 0
    for spec in specs:
        sc = spec["scene"]
        eid = str(spec["id"])
        ename = str(spec.get("name") or eid)
        glb_abs = str(spec["glb"])
        glb_rel = os.path.relpath(glb_abs, kbk.ksh.ASSETS_DIR).replace("\\", "/")
        rep = spec.get("report") or {}
        raw_masks = list(spec.get("extra_masks") or [])
        disjoint_masks = kbk.make_disjoint_masks(raw_masks, bbox, forbidden)
        forbidden.extend(disjoint_masks)
        entry = {
            "id": eid,
            "name": ename,
            "glb": glb_rel,
            "x": round(float(sc.anchor_x), 3),
            "z": round(float(sc.anchor_z), 3),
            "y": round(float(sc.anchor_y), 3),
            "rotY": 0.0,
            "scale": 1.0,
            "radius": round(float(getattr(sc, "radius", 220.0)), 1),
            "sectorId": sector_id,
            "groundAnchor": [round(float(sc.anchor_x), 3), round(float(sc.anchor_z), 3)],
        }
        if disjoint_masks:
            entry["masks"] = disjoint_masks
        # Cycle 4: optional extra manifest fields (e.g. groundMasks to cull stock PATH overlays under our decks)
        extra_fields = spec.get("extra_fields")
        if isinstance(extra_fields, dict):
            entry.update(json.loads(json.dumps(extra_fields)))
        entries.append(entry)
        cboxes = list(rep.get("collision_boxes") or getattr(sc, "collision_boxes", []) or [])
        if cboxes:
            coll_by_id[eid] = cboxes
        for t in (rep.get("tree_instances") or getattr(sc, "tree_instances", []) or []):
            wx = float(t.get("x", t.get("wx", 0.0)))
            wz = float(t.get("z", t.get("wz", 0.0)))
            if not (bbox[0] + 0.5 <= wx <= bbox[1] - 0.5 and bbox[2] + 0.5 <= wz <= bbox[3] - 0.5):
                continue
            if sc.is_asphalt(wx, wz):
                continue
            if any(math.hypot(wx - px, wz - pz) < 6.2 for px, pz in placed_trees):
                continue
            placed_trees.append((wx, wz))
            sp = str(t.get("species", "linden")).lower()
            glb_tree = kbk.NATIVE_TREE_GLBS.get(sp, kbk.NATIVE_TREE_GLBS["linden"])
            ty = float(t.get("y", sc.ground_y(wx, wz) + float(t.get("y_offset", -0.06))))
            tree_idx += 1
            entries.append({
                "id": f"{sector_id.lower().replace('-', '')}_tree_{tree_idx:03d}",
                "name": f"{sector_id} Tree {sp}",
                "glb": glb_tree,
                "x": round(wx, 2),
                "z": round(wz, 2),
                "y": round(ty, 2),
                "rotY": round(float(t.get("yaw_deg", 0.0)) * math.pi / 180.0, 3),
                "scale": round(float(t.get("scale", 0.85)), 3),
                "radius": 14.0,
                "sectorId": sector_id,
            })
    return kbk.ksh.register_sector_entries(sector_id, entries, collision_boxes=coll_by_id, supersedes=sup)


def main():
    gt = kbk.load_sector_gt("KS-009")
    os.makedirs(LANDMARK_OUT, exist_ok=True)
    os.makedirs(BUILD_DIR, exist_ok=True)

    # Cycle 4: mapkit's register_tree omits "species" in its manifest dict -> patch add_tree to carry it
    # through so native tree entries use their true species (oak/linden/birch/conifer) instead of all linden.
    if not getattr(MapScene, "_ks009_species_patched", False):
        _orig_add_tree = MapScene.add_tree

        def _add_tree_keep_species(self, pos_xz, species="linden", **kw):
            ent = _orig_add_tree(self, pos_xz, species=species, **kw)
            if self.tree_instances:
                self.tree_instances[-1]["species"] = str(species).lower()
            return ent

        MapScene.add_tree = _add_tree_keep_species
        MapScene._ks009_species_patched = True

    block_defs = [
        {
            "id": "ks009_suedstadt_west_blocks",
            "name": "KS-009 Suedstadt West LoD2 Blocks",
            "anchor": (6418.0, -6310.0),
            "radius": 215.0,
            "mask": {"minX": 6350.0, "maxX": 6485.0, "minZ": -6520.0, "maxZ": -6100.0},
            "builder": build_suedstadt_west,
        },
        {
            "id": "ks009_suedstadt_east_kaskade",
            "name": "KS-009 Suedstadt East, Parklokal Auedamm & Mahnmal",
            "anchor": (6560.0, -6310.0),
            "radius": 215.0,
            "mask": {"minX": 6486.0, "maxX": 6635.0, "minZ": -6520.0, "maxZ": -6100.0},
            "builder": build_suedstadt_east,
            "extra_fields": {
                "groundMasks": [
                    {"minX": 6607.0, "maxX": 6627.5, "minZ": -6321.8, "maxZ": -6299.8},
                    {"minX": 6587.5, "maxX": 6602.5, "minZ": -6425.5, "maxZ": -6418.5},
                    {"minX": 6596.5, "maxX": 6602.0, "minZ": -6356.0, "maxZ": -6349.0},
                    {"minX": 6540.5, "maxX": 6546.0, "minZ": -6476.5, "maxZ": -6470.0},
                ],
                # Cycle 5: suppress stray stock OSM trees inside the Mahnmal clearing & Parklokal terrace/building
                "clearTrees": [
                    {"minX": 6602.0, "maxX": 6634.0, "minZ": -6452.0, "maxZ": -6422.0},
                    {"minX": 6600.0, "maxX": 6634.0, "minZ": -6338.0, "maxZ": -6290.0},
                ],
            },
        },
        {
            "id": "ks009_hessenkampfbahn_hero",
            "name": "KS-009 Hessenkampfbahn Athletics Stadium",
            "anchor": (6714.0, -6210.0),
            "radius": 150.0,
            "mask": {"minX": 6636.0, "maxX": 6794.0, "minZ": -6309.0, "maxZ": -6100.0},
            "builder": build_hessenkampfbahn,
            "extra_fields": {
                "groundMasks": [
                    {"minX": 6650.8, "maxX": 6721.8, "minZ": -6261.4, "maxZ": -6206.4},
                    {"minX": 6645.0, "maxX": 6665.5, "minZ": -6278.5, "maxZ": -6232.0},
                ],
                # Cycle 5: clear stray stock OSM trees inside the stadium clearing, grandstand & SW gate corridor
                "clearTrees": [
                    {"minX": 6642.0, "maxX": 6738.0, "minZ": -6286.0, "maxZ": -6180.0},
                ],
            },
        },
        {
            "id": "ks009_karlsaue_north_park",
            "name": "KS-009 Karlsaue North Baroque Park & Parterre",
            "anchor": (6714.0, -6415.0),
            "radius": 150.0,
            "mask": {"minX": 6636.0, "maxX": 6794.0, "minZ": -6520.0, "maxZ": -6310.0},
            "builder": build_karlsaue_north_park,
            "extra_fields": {
                "groundMasks": [
                    {"minX": 6683.5, "maxX": 6751.5, "minZ": -6475.5, "maxZ": -6409.5},
                ],
                # Cycle 4/5: suppress stray stock OSM trees growing inside the formal parterre beds/axis/roundel/approach
                "clearTrees": [
                    {"minX": 6672.0, "maxX": 6752.0, "minZ": -6484.0, "maxZ": -6406.0},
                    {"minX": 6680.8, "maxX": 6708.0, "minZ": -6449.8, "maxZ": -6423.2},
                    {"minX": 6711.4, "maxX": 6738.5, "minZ": -6478.6, "maxZ": -6452.1},
                    {"minX": 6691.1, "maxX": 6718.5, "minZ": -6438.9, "maxZ": -6412.1},
                    {"minX": 6721.7, "maxX": 6749.0, "minZ": -6467.7, "maxZ": -6441.0},
                    {"minX": 6685.1, "maxX": 6744.6, "minZ": -6473.8, "maxZ": -6417.1},
                    {"minX": 6707.2, "maxX": 6722.4, "minZ": -6453.1, "maxZ": -6437.9},
                    {"minX": 6739.8, "maxX": 6752.2, "minZ": -6474.2, "maxZ": -6461.8},
                ],
            },
        },
    ]

    specs = []
    for bd in block_defs:
        t0 = __import__("time").time()
        sc = MapScene(
            name=bd["id"],
            tiles=TILES,
            anchor_xz=bd["anchor"],
            radius=bd["radius"],
        )
        bd["builder"](sc, gt)
        out_glb = os.path.join(LANDMARK_OUT, f"{bd['id']}.glb")
        ok, rep = sc.build_and_verify(out_glb, max_mib=3.45, raise_on_fail=False)
        if not ok:
            raise RuntimeError(f"{bd['id']} build_and_verify failed: {rep}")
        print(f"[{bd['id']}] OK size={rep.get('size_mib')} MiB road_hits={rep.get('road_hits')} trees={len(rep.get('tree_instances', []))} time={__import__('time').time()-t0:.1f}s")
        specs.append({
            "scene": sc,
            "id": bd["id"],
            "name": bd["name"],
            "glb": out_glb,
            "report": rep,
            "extra_masks": [bd["mask"]],
            "extra_fields": bd.get("extra_fields"),
        })

    sec = gt["sector"]
    res = register_scenes_grounded("KS-009", specs, supersedes=sec.get("existing_landmark_ids") or [])
    print("[ks009] REGISTERED count=", len(res.get("registered", res)))


if __name__ == "__main__":
    main()
