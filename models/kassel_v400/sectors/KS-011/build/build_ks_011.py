#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-011 -- Unterneustadt / Schillstrasse & Fulda Riverfront (Tier 1 Hero)
Cycle 3 Builder: splits [7300,7850] x [-7150,-6700] into 6 strictly disjoint
sub-block GLBs (<= 3.45 MiB each), superseding
['kassel_fulda_riverfront_unterneustadt', 'kassel_unterneustadt_schillstrasse']:

  1. ks011_riverfront_quay_west.glb  -- x[7300,7490] z[-7150,-6905]:
       Finanzamt Kassel I with landscaped inner courtyard, Haus der Jugend,
       Nautic Club, riverfront apartments, Elisabeth-Selbert-Promenade west
       bank, stone quay walls, Fuldabruecke parapets, benches, lamps, trees.
  2. ks011_kirchplatz_nw.glb         -- x[7300,7490] z[-6905,-6700]:
       QVC, Seniorenzentrum Unterneustadt, Fuellepavillon, Bettenhaeuser
       Strasse & Leipziger Strasse blocks, plaza seating, trees, lamps.
  3. ks011_unterneustadt_kirche.glb  -- x[7490,7685] z[-6975,-6700]:
       Unterneustaedter Kirche bespoke brick nave + tall spire, Unterneustaedter
       Schule (23.4m), Lidl retail hall + dressed forecourt plaza, Leipziger
       Strasse apartments, Kirchplatz east stop, dormers/Erker, trees, lamps.
  4. ks011_hafen_sued_ufer.glb       -- x[7490,7685] z[-7150,-6975]:
       South peninsula Fulda riverfront promenade with railing-side trees &
       stone beds, Tanzschule Seyler, riverside apartments, lamps.
  5. ks011_schillstrasse_north.glb   -- x[7685,7850] z[-6950,-6700]:
       Schillstrasse North, Audi Zentrum + dressed forecourt with flagpoles
       & curb apron, Getraenke Koehler, Angelcenter, Jimenez & Batke, dormers.
  6. ks011_schillstrasse_south.glb   -- x[7685,7850] z[-7150,-6950]:
       Harbor basin north promenade, bespoke MVZ MS Fulda barge (lifebuoys,
       deck benches, mooring lines, weathered hull, nameplate), riverfront
       cafe terrace near gangway, sedum roofs with solar PV & HVAC, trees.

All geometry uses mapkit MapScene + kassel_builder_kit footprint matching.
Strictly ASCII. No baked 3D trees. No forbidden tokens.
"""
import hashlib
import math
import os
import random
import sys

# Load Blender bundled Python 3.13 numpy & PIL BEFORE inserting venv paths
import numpy  # noqa: F401
import PIL  # noqa: F401

for p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if p not in sys.path:
        sys.path.insert(0, p)

import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de

SECTOR_ID = "KS-011"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-011"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
LIGHTMASK_PATH = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks.json"

TILES = [[414, 385], [414, 386], [415, 385], [415, 386]]
SECTOR_BBOX = [7300.0, 7850.0, -7150.0, -6700.0]
MAX_MIB = 3.45

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "brick_red_de", "brick_sand_de", "plaster_cream_de", "plaster_warm_de",
    "brick_sand_de", "plaster_cream_de", "plaster_warm_de",
]
FRAME_MATS = ["WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE"]
ROOF_MATS = ["roof_clay_de", "roof_slate_de", "roof_clay_de", "roof_slate_de"]

# Natural material preset for water-adjacent quay walls
QUAY_MAT = "stone_wall_de"
PROM_MAT = "block_warm_de"
PROM_MAT_B = "granite_de"
PARK_MAT = "grass"

# Global accumulator for native tree coordinates (prevents < 6m separation globally)
TREE_POSITIONS = []
# Global accumulator of final built building footprints [(id, poly_xz)] so prop
# placement after the Cycle-4 true-footprint fix never clips into any structure.
BUILT_FOOTPRINTS = []


def record_built_fp(tag, fp):
    if fp:
        xs = [float(p[0]) for p in fp]
        zs = [float(p[1]) for p in fp]
        BUILT_FOOTPRINTS.append((tag, fp, (min(xs), max(xs), min(zs), max(zs))))


def pt_in_built_fp(x, z, pad=0.0, skip_tag=None):
    for _tag, fp, (x0, x1, z0, z1) in BUILT_FOOTPRINTS:
        if skip_tag is not None and _tag == skip_tag:
            continue
        if x0 - pad > x or x > x1 + pad or z0 - pad > z or z > z1 + pad:
            continue
        if pt_in_poly_xz(x, z, fp):
            return True
        if pad > 0.0:
            n = len(fp)
            for i in range(n):
                a = fp[i]
                b = fp[(i + 1) % n]
                dx, dz = b[0] - a[0], b[1] - a[1]
                ll = dx * dx + dz * dz or 1.0
                t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[1]) * dz) / ll))
                if math.hypot(x - (a[0] + dx * t), z - (a[1] + dz * t)) < pad:
                    return True
    return False

# Block bounds (strictly disjoint tiling of SECTOR_BBOX)
BLOCKS = {
    "riverfront_quay_west": (7300.0, 7490.0, -7150.0, -6905.0),
    "kirchplatz_nw": (7300.0, 7490.0, -6905.0, -6700.0),
    "unterneustadt_kirche": (7490.0, 7685.0, -6975.0, -6700.0),
    "hafen_sued_ufer": (7490.0, 7685.0, -7150.0, -6975.0),
    "schillstrasse_north": (7685.0, 7850.0, -6950.0, -6700.0),
    "schillstrasse_south": (7685.0, 7850.0, -7150.0, -6950.0),
}

FLAT_ONLY_NAMES = ("Lidl", "Audi Zentrum Kassel", "QVC", "Finanzamt Kassel I")

# Cycle 4 authentic named OSM shop signage overrides keyed by host building id.
# Each entry picks the clearest street-facing facade edge matching `normal`,
# renders a crisp LiberationSans-Bold fascia sign (with optional emblem), a
# projecting fabric awning and glazed entry bay.
SHOP_OVERRIDES = {
    # kirchplatz_nw
    "way/159896689": {
        "text": "bike tyson", "bg": (20, 26, 32), "fg": (244, 248, 252),
        "emblem": "bike", "awning_mat": "AwningBlueDE", "normal": (0.60, 0.80), "span": 7.8,
    },
    "way/159896702": {
        "text": "Haargenau", "bg": (118, 22, 64), "fg": (250, 246, 242),
        "emblem": None, "awning_mat": "AwningBurgundyDE", "normal": (0.60, 0.80), "span": 7.2,
    },
    "Building_DEHE06180000xbvk": {
        "text": "T\u00fclay", "bg": (142, 24, 78), "fg": (250, 246, 240),
        "emblem": "barber", "awning_mat": "AwningPinkDE", "normal": (0.21, 0.98), "span": 8.6,
    },
    # riverfront_quay_west
    "way/160506315": {
        "text": "FRISEUR LINDEMANN", "bg": (20, 56, 118), "fg": (248, 248, 242),
        "emblem": "barber", "awning_mat": "AwningBlueDE", "normal": (-0.39, 0.92), "span": 8.2,
    },
    # unterneustadt_kirche
    "way/161238566": {
        "text": "LIDL", "bg": (20, 62, 132), "fg": (252, 214, 36),
        "emblem": None, "awning_mat": None, "show_awning": False, "normal": (-0.67, 0.74), "span": 16.0,
    },
    "Building_DEHE06180000xfGx": {
        "text": "STEINMETZ MASCHKE", "bg": (38, 42, 46), "fg": (242, 240, 232),
        "emblem": None, "awning_mat": None, "show_awning": False, "normal": (1.00, 0.01), "span": 7.8,
    },
    # schillstrasse_north
    "Building_DEHE06180000xfG6": {
        "text": "BMW NIEDERLASSUNG", "bg": (16, 20, 28), "fg": (244, 248, 254),
        "emblem": "bmw", "awning_mat": "AwningBlueDE", "normal": (0.48, 0.88), "span": 9.4,
    },
    "Building_DEHE06180000xfCZ": {
        "text": "Jim\u00e9nez & Batke", "bg": (152, 30, 26), "fg": (250, 248, 242),
        "emblem": None, "awning_mat": "AwningRedDE", "normal": (0.96, 0.29), "span": 9.2,
        "second_normal": (-0.62, 0.79), "second_span": 8.4,
    },
    "way/252798416": {
        "text": "Getr\u00e4nke K\u00f6hler", "bg": (156, 36, 28), "fg": (250, 248, 240),
        "emblem": None, "awning_mat": "AwningRedDE", "normal": (0.73, -0.69), "span": 9.6,
    },
    "way/252798442": {
        "text": "Angelcenter Kassel", "bg": (18, 62, 96), "fg": (248, 248, 240),
        "emblem": None, "awning_mat": "AwningBlueDE", "normal": (0.72, 0.69), "span": 9.0,
    },
    "Building_DEHE06180000xfKK": {
        "text": "AUDI ZENTRUM", "bg": (16, 18, 22), "fg": (246, 246, 246),
        "emblem": "audi", "awning_mat": None, "show_awning": False, "normal": (-0.58, 0.81), "span": 6.2,
    },
    # schillstrasse_south
    "Building_DEHE06180001aA2V": {
        "text": "Bapari's Mini Shop", "bg": (20, 92, 54), "fg": (248, 248, 240),
        "emblem": None, "awning_mat": "AwningGreenDE", "normal": (0.56, 0.83), "span": 9.0,
    },
    "Building_DEHE06180000xfS6": {
        "text": "Casa Bambini", "bg": (26, 52, 108), "fg": (250, 248, 240),
        "emblem": None, "awning_mat": "AwningCreamDE", "normal": (0.64, 0.77), "span": 9.4,
    },
}


def _shared_tinted_diff(mb, fname, tint, tag, max_dim=512, quality=82):
    """Render (or reuse) one shared tinted baseline-SOF0 JPEG diff map in the mat_bank cache."""
    from PIL import Image
    from mapkit.core import PBR_LIB_DIR

    src = os.path.join(PBR_LIB_DIR, fname)
    out_dir = getattr(mb, "cache_dir", None) or "/tmp"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"ks011_shared_{tag}_{int(max_dim)}_c420.jpg")
    if not os.path.exists(out_path):
        im = Image.open(src).convert("RGB")
        if max(im.size) > max_dim:
            im = im.resize((max_dim, max_dim), Image.Resampling.LANCZOS)
        arr = numpy.asarray(im, dtype=numpy.float32)
        arr[:, :, 0] = numpy.clip(arr[:, :, 0] * tint[0], 0, 255)
        arr[:, :, 1] = numpy.clip(arr[:, :, 1] * tint[1], 0, 255)
        arr[:, :, 2] = numpy.clip(arr[:, :, 2] * tint[2], 0, 255)
        out_im = Image.fromarray(arr.astype(numpy.uint8), mode="RGB")
        out_im.save(out_path, format="JPEG", quality=quality, optimize=True,
                    progressive=False, subsampling=2)
        with open(out_path, "rb") as f:
            assert b"\xff\xc2" not in f.read(), f"Progressive SOF2 in {out_path}"
    return out_path


def _build_shared_diff_mat(mb, name, spec, diff_path, factor_rgb):
    """Build a Blender material reusing a shared diff map via Base Color multiply factor."""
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
        n_path = mb._cached_polyhaven(spec["nor"], max_dim=int(spec.get("max_dim", 512)), quality=86)
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(n_path, check_existing=True)
        tex_n.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(spec.get("nor_strength", 0.75))
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if spec.get("rough") and os.path.exists(os.path.join(PBR_LIB_DIR, spec["rough"])):
        r_path = mb._cached_polyhaven(spec["rough"], max_dim=int(spec.get("max_dim", 512)), quality=82)
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = bpy.data.images.load(r_path, check_existing=True)
        tex_r.image.colorspace_settings.name = "Non-Color"
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    return mat


def setup_crisp_signs(sc):
    """Patch mat_bank.make_shop_sign_tex so signs render large, crisp LiberationSans-Bold text
    (with accent support via UTF-8 text, while keeping the source file ASCII)."""
    from PIL import Image, ImageDraw, ImageFont

    mb = sc.mat_bank
    font_paths = (
        "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/noto/NotoSans-Bold.ttf",
    )
    font_file = next((p for p in font_paths if os.path.exists(p)), None)

    def draw_centered(dr, box, text, font, fill):
        x0, y0, x1, y1 = box
        bb = dr.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((x0 + x1 - tw) // 2 - bb[0], (y0 + y1 - th) // 2 - bb[1]), text, font=font, fill=fill)

    def make_crisp(text, bg_rgb=(28, 68, 44), fg_rgb=(248, 246, 238), emblem=None):
        key = "ShopSign_" + hashlib.md5(f"{text}|{bg_rgb}|{fg_rgb}|{emblem}".encode("utf-8")).hexdigest()[:10]
        cache_dir = getattr(mb, "cache_dir", None) or "/tmp"
        os.makedirs(cache_dir, exist_ok=True)
        path = os.path.join(cache_dir, f"mk_{key}.jpg")
        mb._proc_files[key] = path
        W, H = 512, 96
        im = Image.new("RGB", (W, H), bg_rgb)
        dr = ImageDraw.Draw(im)
        dr.rectangle([4, 4, W - 5, H - 5], outline=fg_rgb, width=3)
        tx0, tx1 = 16, W - 16
        if emblem == "bmw":
            # vector BMW-style roundel on the left
            cx, cy, r_out, r_in = 48, H // 2, 32, 24
            dr.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], fill=(10, 12, 16))
            dr.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=(240, 244, 252))
            dr.pieslice([cx - r_in, cy - r_in, cx + r_in, cy + r_in], 0, 90, fill=(22, 92, 178))
            dr.pieslice([cx - r_in, cy - r_in, cx + r_in, cy + r_in], 180, 270, fill=(22, 92, 178))
            dr.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], outline=(235, 240, 248), width=2)
            tx0 = 88
        elif emblem == "barber":
            # classic red/white/blue barber pole icon
            cx, cy, r = 46, H // 2, 24
            dr.rounded_rectangle([cx - 20, cy - 32, cx + 20, cy + 32], radius=6, fill=(246, 248, 250), outline=(28, 28, 32), width=3)
            for k in range(-2, 3):
                dr.polygon([(cx - 18, cy + k * 16 - 6), (cx + 18, cy + k * 16 + 8),
                            (cx + 18, cy + k * 16 + 2), (cx - 18, cy + k * 16 - 12)], fill=(178, 26, 36))
            tx0 = 82
        elif emblem == "bike":
            cx, cy = 46, H // 2
            dr.ellipse([cx - 28, cy - 22, cx + 4, cy + 10], outline=fg_rgb, width=4)
            dr.ellipse([cx + 4, cy - 22, cx + 34, cy + 10], outline=fg_rgb, width=4)
            dr.line([(cx - 12, cy - 6), (cx + 2, cy - 24), (cx + 18, cy - 24), (cx + 2, cy - 6), (cx - 12, cy - 6)], fill=fg_rgb, width=3)
            dr.line([(cx + 18, cy - 24), (cx + 22, cy - 32)], fill=fg_rgb, width=3)
            tx0 = 92
        elif emblem == "audi":
            # four interlocking silver rings (Audi emblem)
            cy = H // 2
            for k in range(4):
                cx = 32 + k * 26
                dr.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], outline=(228, 232, 238), width=4)
            tx0 = 140
        dr.rectangle([tx0 - 10, 10, tx1 - 6, H - 11], outline=None)
        if font_file:
            fsize = 54
            font = None
            while fsize >= 20:
                font = ImageFont.truetype(font_file, fsize)
                bb = dr.textbbox((0, 0), text, font=font)
                tw, th = bb[2] - bb[0], bb[3] - bb[1]
                if tw <= (tx1 - tx0 - 8) and th <= (H - 24):
                    break
                fsize -= 2
            if font is None:
                font = ImageFont.truetype(font_file, 20)
            draw_centered(dr, (tx0, 8, tx1, H - 8), text, font, fg_rgb)
        else:
            draw_centered(dr, (tx0, 8, tx1, H - 8), text, ImageFont.load_default(), fg_rgb)
        im.save(path, format="JPEG", quality=88, optimize=True, progressive=False, subsampling=0)
        with open(path, "rb") as f:
            assert b"\xff\xc2" not in f.read(), f"Progressive SOF2 in {path}"
        mb._proc_files[key] = path
        return key

    mb.make_shop_sign_tex = make_crisp


def setup_materials(sc):
    """Cycle 4 material palette: shared tinted PBR diff maps via baseColorFactor (saves
    ~0.4 MiB/block), crisp LiberationSans-Bold signs, plus Car/Dolphin/Park/Trim solids."""
    mb = sc.mat_bank
    sh_brick = _shared_tinted_diff(mb, "red_brick_03_diff.jpg", (1.56, 1.12, 0.92), "brick", max_dim=384, quality=80)
    sh_slate = _shared_tinted_diff(mb, "roof_slates_02_diff.jpg", (0.82, 0.84, 0.88), "slate", max_dim=384, quality=78)
    sh_plaster = _shared_tinted_diff(mb, "painted_plaster_wall_diff.jpg", (1.22, 1.15, 0.99), "plaster", max_dim=384, quality=80)

    # Base specs (for normal/rough) and multiply factors relative to the shared diff map
    brick_spec = dict(mb._tex_specs["brick_red_de"], tint=None, max_dim=384)
    slate_spec = dict(mb._tex_specs["roof_slate_de"], tint=None, max_dim=384)
    plaster_spec = dict(mb._tex_specs["plaster_cream_de"], tint=None, max_dim=384)
    stone_spec = dict(mb._tex_specs["stone_wall_de"], tint=None, max_dim=384)

    shared_specs = {
        "brick_red_hero_de": (brick_spec, sh_brick, (1.000, 1.000, 1.000)),
        "brick_red_school_de": (brick_spec, sh_brick, (0.936, 0.964, 0.957)),
        "brick_red_de": (brick_spec, sh_brick, (0.859, 0.920, 0.935)),
        "klinker_dark_de": (brick_spec, sh_brick, (0.667, 0.732, 0.783)),
        "roof_slate_de": (slate_spec, sh_slate, (1.000, 1.000, 1.000)),
        "roof_copper_de": (slate_spec, sh_slate, (0.854, 1.000, 0.909)),
        "roof_slate_green_de": (slate_spec, sh_slate, (0.780, 0.952, 0.852)),
        "plaster_cream_de": (plaster_spec, sh_plaster, (1.000, 1.000, 1.000)),
        "plaster_warm_de": (plaster_spec, sh_plaster, (0.918, 0.852, 0.869)),
        "plaster_grey_de": (plaster_spec, sh_plaster, (0.689, 0.748, 0.889)),
    }
    # Remove so mapkit never generates separate tinted copies for these names
    for k in list(shared_specs.keys()):
        if k in mb._tex_specs:
            mb._tex_specs.pop(k, None)
    if "grass" in mb._tex_specs:
        mb._tex_specs["roof_sedum_de"] = dict(
            mb._tex_specs["grass"], tint=(0.48, 0.56, 0.40), roughness=0.92,
            metallic=0.0, max_dim=256,
        )
    # Cap secondary tiled materials at 384px (matches stone_wall_de) to reclaim ~25-35 KB/block
    # while keeping hero church slate roof diff at 384px for crisp Dachreiter & roof shadow detail.
    for cap_k in ("brick_sand_de", "roof_clay_de", "concrete_conc", "stone_wall_de",
                  "granite_de", "block_warm_de"):
        if cap_k in mb._tex_specs:
            mb._tex_specs[cap_k] = dict(mb._tex_specs[cap_k], max_dim=384)
    if "basalt_cobble" in mb._tex_specs:
        mb._tex_specs["basalt_cobble"] = dict(mb._tex_specs["basalt_cobble"], max_dim=320)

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

    mb.register_solid_mat("RM_TramRailSteelDE", (0.12, 0.13, 0.14), roughness=0.34, metallic=0.78, spec=0.52)
    mb.register_solid_mat("RM_ZebraWhiteDE", (0.89, 0.89, 0.87), roughness=0.72, metallic=0.0, spec=0.20)
    mb.register_solid_mat("RM_CycleRedDE", (0.48, 0.14, 0.10), roughness=0.80, metallic=0.0, spec=0.20)
    mb.register_solid_mat("BargeHullDarkDE", (0.08, 0.10, 0.13), roughness=0.42, metallic=0.18, spec=0.36)
    mb.register_solid_mat("BargeTimberDE", (0.40, 0.26, 0.14), roughness=0.78, metallic=0.0, spec=0.20)
    mb.register_solid_mat("BargeCabinWhiteDE", (0.87, 0.87, 0.83), roughness=0.52, metallic=0.0, spec=0.25)
    mb.register_solid_mat("CatenaryWireDE", (0.06, 0.06, 0.07), roughness=0.55, metallic=0.62, spec=0.30)
    mb.register_solid_mat("AwningGreenDE", (0.14, 0.34, 0.20), roughness=0.80, metallic=0.0, spec=0.18)
    mb.register_solid_mat("AwningCreamDE", (0.78, 0.72, 0.56), roughness=0.82, metallic=0.0, spec=0.18)
    mb.register_solid_mat("AwningRedDE", (0.56, 0.10, 0.09), roughness=0.80, metallic=0.0, spec=0.18)
    mb.register_solid_mat("AwningBlueDE", (0.06, 0.20, 0.48), roughness=0.80, metallic=0.0, spec=0.18)
    mb.register_solid_mat("AwningBurgundyDE", (0.38, 0.065, 0.10), roughness=0.80, metallic=0.0, spec=0.18)
    mb.register_solid_mat("AwningPinkDE", (0.58, 0.14, 0.34), roughness=0.82, metallic=0.0, spec=0.18)
    # Cycle 3 materials: solar PV glass, alu framing, barge weathering, lifebuoys, cafe terrace
    mb.register_solid_mat("SolarPanelPVDE", (0.035, 0.075, 0.17), roughness=0.22, metallic=0.28, spec=0.60)
    mb.register_solid_mat("SolarFrameAluDE", (0.62, 0.65, 0.68), roughness=0.36, metallic=0.72, spec=0.46)
    mb.register_solid_mat("BargeRustDE", (0.19, 0.11, 0.075), roughness=0.82, metallic=0.10, spec=0.18)
    mb.register_solid_mat("BargeLifebuoyDE", (0.82, 0.17, 0.04), roughness=0.44, metallic=0.0, spec=0.30)
    mb.register_solid_mat("CafeBistroDarkDE", (0.11, 0.11, 0.12), roughness=0.56, metallic=0.35, spec=0.32)
    mb.register_solid_mat("CafeTimberDE", (0.46, 0.30, 0.17), roughness=0.76, metallic=0.0, spec=0.20)
    mb.register_solid_mat("CafeCanvasGreenDE", (0.09, 0.27, 0.16), roughness=0.84, metallic=0.0, spec=0.16)
    mb.register_solid_mat("CafeCanvasCreamDE", (0.86, 0.80, 0.68), roughness=0.84, metallic=0.0, spec=0.16)
    # Cycle 4 materials: car paints/tires, parking stalls, church carved sandstone trim,
    # weathered timber dolphin piles, quay ladders
    mb.register_solid_mat("ParkLineWhiteDE", (0.88, 0.88, 0.84), roughness=0.72, metallic=0.0, spec=0.20)
    mb.register_solid_mat("ParkLineYellowDE", (0.76, 0.56, 0.06), roughness=0.74, metallic=0.0, spec=0.20)
    mb.register_solid_mat("TireRubberDE", (0.025, 0.025, 0.028), roughness=0.92, metallic=0.0, spec=0.12)
    mb.register_solid_mat("CarPaintSilverDE", (0.58, 0.60, 0.63), roughness=0.26, metallic=0.58, spec=0.55)
    mb.register_solid_mat("CarPaintWhiteDE", (0.84, 0.85, 0.84), roughness=0.28, metallic=0.18, spec=0.45)
    mb.register_solid_mat("CarPaintNavyDE", (0.045, 0.085, 0.19), roughness=0.26, metallic=0.45, spec=0.50)
    mb.register_solid_mat("CarPaintRedDE", (0.40, 0.045, 0.045), roughness=0.28, metallic=0.35, spec=0.48)
    mb.register_solid_mat("CarPaintDarkDE", (0.07, 0.075, 0.085), roughness=0.24, metallic=0.52, spec=0.52)
    mb.register_solid_mat("KonigStoneTrimDE", (0.64, 0.56, 0.45), roughness=0.84, metallic=0.0, spec=0.22)
    mb.register_solid_mat("KircheDoorOakDE", (0.16, 0.09, 0.05), roughness=0.74, metallic=0.0, spec=0.20)
    mb.register_solid_mat("KirchePortalRecessDE", (0.055, 0.045, 0.038), roughness=0.90, metallic=0.0, spec=0.12)
    mb.register_solid_mat("DolphinTimberDE", (0.16, 0.11, 0.075), roughness=0.86, metallic=0.0, spec=0.16)
    mb.register_solid_mat("DolphinTimberWetDE", (0.07, 0.055, 0.04), roughness=0.58, metallic=0.0, spec=0.26)
    mb.register_solid_mat("DolphinBandDE", (0.20, 0.13, 0.095), roughness=0.74, metallic=0.25, spec=0.28)
    # Cycle 5/6 materials: historic limestone grave slabs, bronze bell, alloy rims
    # (Cycle 6: merged KircheSandstoneShadowDE -> GraveSlabStoneDE and DachreiterWoodDE -> KircheDoorOakDE
    #  plus removed duplicate brick_sand_church_de image for ~140 KiB headroom.)
    mb.register_solid_mat("GraveSlabStoneDE", (0.42, 0.40, 0.35), roughness=0.88, metallic=0.0, spec=0.15)
    mb.register_solid_mat("GraveSlabDarkDE", (0.28, 0.29, 0.25), roughness=0.90, metallic=0.0, spec=0.12)
    mb.register_solid_mat("BellBronzeDE", (0.16, 0.12, 0.06), roughness=0.38, metallic=0.72, spec=0.45)
    mb.register_solid_mat("CarAlloyRimDE", (0.72, 0.74, 0.76), roughness=0.24, metallic=0.78, spec=0.60)
    mb.register_solid_mat("CarGlassDarkDE", (0.035, 0.055, 0.075), roughness=0.14, metallic=0.22, spec=0.64)
    mb.register_solid_mat("KircheSandstoneLightDE", (0.67, 0.62, 0.53), roughness=0.86, metallic=0.0, spec=0.20)
    setup_crisp_signs(sc)


# ==============================================================================
# Geometry / terrain clearance helpers
# ==============================================================================

def is_clear(scene, wx, wz, pad=1.0, min_y=0.0, avoid_bld=False):
    """True if (wx,wz) and 8 points at radius pad are strictly off GM_ASPHALT
    and above water/low terrain min_y (optionally clear of built building footprints)."""
    if scene.fsb.has_asphalt(wx, wz):
        return False
    if scene.ground_y(wx, wz) < min_y:
        return False
    if avoid_bld and pt_in_built_fp(wx, wz, pad * 0.85 + 0.15):
        return False
    if pad > 0.0:
        d = pad * 0.70710678
        for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
                       (d, d), (-d, d), (d, -d), (-d, -d)):
            tx, tz = wx + ox, wz + oz
            if scene.fsb.has_asphalt(tx, tz):
                return False
            if scene.ground_y(tx, tz) < min_y:
                return False
            if avoid_bld and pt_in_built_fp(tx, tz, 0.25):
                return False
    return True


def nearest_clear(scene, wx, wz, pad=1.2, max_r=26.0, step=1.6, min_y=137.7,
                  in_box=None, avoid_bld=True):
    """Spiral search for nearest clear point; returns (x,z) or None."""
    if is_clear(scene, wx, wz, pad=pad, min_y=min_y, avoid_bld=avoid_bld):
        if in_box is None or (in_box[0] <= wx <= in_box[1] and in_box[2] <= wz <= in_box[3]):
            return (wx, wz)
    r = step
    while r <= max_r:
        n_ang = max(8, int(2.0 * math.pi * r / 1.8))
        for k in range(n_ang):
            a = 2.0 * math.pi * k / n_ang
            tx = wx + r * math.cos(a)
            tz = wz + r * math.sin(a)
            if in_box is not None and not (in_box[0] <= tx <= in_box[1] and in_box[2] <= tz <= in_box[3]):
                continue
            if is_clear(scene, tx, tz, pad=pad, min_y=min_y, avoid_bld=avoid_bld):
                return (tx, tz)
        r += step
    return None


def poly_area_xz(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        a += x0 * z1 - x1 * z0
    return abs(a) * 0.5


def clip_poly_bbox(poly, bbox):
    x0, x1, z0, z1 = bbox

    def clip_edge(pts, inside, inter):
        out = []
        if not pts:
            return out
        prev = pts[-1]
        for cur in pts:
            cin, pin = inside(cur), inside(prev)
            if cin:
                if not pin:
                    out.append(inter(prev, cur))
                out.append(cur)
            elif pin:
                out.append(inter(prev, cur))
            prev = cur
        return out

    pts = [(float(p[0]), float(p[1])) for p in poly]
    pts = clip_edge(pts, lambda p: p[0] >= x0,
                    lambda a, b: (x0, a[1] + (b[1] - a[1]) * (x0 - a[0]) / (b[0] - a[0])))
    pts = clip_edge(pts, lambda p: p[0] <= x1,
                    lambda a, b: (x1, a[1] + (b[1] - a[1]) * (x1 - a[0]) / (b[0] - a[0])))
    pts = clip_edge(pts, lambda p: p[1] >= z0,
                    lambda a, b: (a[0] + (b[0] - a[0]) * (z0 - a[1]) / (b[1] - a[1]), z0))
    pts = clip_edge(pts, lambda p: p[1] <= z1,
                    lambda a, b: (a[0] + (b[0] - a[0]) * (z1 - a[1]) / (b[1] - a[1]), z1))
    # dedupe near-identical vertices
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 0.4:
            out.append(p)
    if len(out) >= 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 0.5:
        out.pop()
    return out


def footprint_clear(scene, pts, pad=0.90, check_interior=True, min_area=16.0):
    """Strict clearance check for a building footprint polygon against GM_ASPHALT."""
    n = len(pts)
    if n < 3 or poly_area_xz(pts) < min_area:
        return False
    cx = sum(p[0] for p in pts) / n
    cz = sum(p[1] for p in pts) / n
    if scene.fsb.has_asphalt(cx, cz):
        return False
    if check_interior and n == 4:
        # verify 3x3 interior samples (collision box safety)
        p0, p1, p2, p3 = pts
        for su in (-0.32, 0.0, 0.32):
            for sv in (-0.32, 0.0, 0.32):
                x = cx + su * (p1[0] - p0[0]) + sv * (p3[0] - p0[0])
                z = cz + su * (p1[1] - p0[1]) + sv * (p3[1] - p0[1])
                if scene.fsb.has_asphalt(x, z):
                    return False
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = dz / L, -dx / L
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if (mx + nx - cx) * nx + (mz + nz - cz) * nz < 0.0:
            nx, nz = -nx, -nz
        for t in (0.0, 0.25, 0.5, 0.75):
            x = a[0] + dx * t
            z = a[1] + dz * t
            if scene.fsb.has_asphalt(x, z):
                return False
            for d in (0.15, 0.45, pad):
                if scene.fsb.has_asphalt(x + nx * d, z + nz * d):
                    return False
    return True


def safe_footprint(scene, bld):
    """Return (footprint_xz, is_polygon, used_clipped) strictly clear of GM_ASPHALT."""
    bbox_inset = (SECTOR_BBOX[0] + 2.0, SECTOR_BBOX[1] - 2.0,
                  SECTOR_BBOX[2] + 2.0, SECTOR_BBOX[3] - 2.0)
    raw_poly = bld["polygon_world"]
    raw_area = poly_area_xz(raw_poly)
    corners_raw, metrics = kbk.oriented_rect_from_poly(raw_poly)
    rect_area = float(metrics.get("area") or 0.0)
    rect_ratio = (rect_area / raw_area) if raw_area > 1.0 else 1.0
    cx = sum(float(p[0]) for p in corners_raw) / 4.0
    cz = sum(float(p[1]) for p in corners_raw) / 4.0
    # Only use oriented-rectangle fitting when the building is genuinely rectangular
    # (composite/crescent/curved polygons inflate up to 66x and eat forecourts!)
    allow_rect = (rect_ratio <= 1.42) and not (len(raw_poly) > 8 and rect_ratio > 1.22)
    if allow_rect:
        # Try oriented rect shrink first (clean 4-wall buildings with real gable/hip roofs)
        for fac in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.75, 0.70, 0.64, 0.58):
            cand = []
            for p in corners_raw:
                x = max(bbox_inset[0], min(bbox_inset[1], cx + (float(p[0]) - cx) * fac))
                z = max(bbox_inset[2], min(bbox_inset[3], cz + (float(p[1]) - cz) * fac))
                cand.append((x, z))
            if footprint_clear(scene, cand, pad=0.90, check_interior=True):
                return cand, False, False
    # Polygon path: clipped real OSM/LoD2 polygon (tight true footprint)
    clipped = clip_poly_bbox(raw_poly, bbox_inset)
    if len(clipped) >= 3:
        if footprint_clear(scene, clipped, pad=0.70, check_interior=False):
            return clipped, True, True
        pcx = sum(p[0] for p in clipped) / len(clipped)
        pcz = sum(p[1] for p in clipped) / len(clipped)
        for fac in (0.94, 0.88, 0.82, 0.76, 0.70, 0.64, 0.58, 0.50, 0.42):
            cand = [(pcx + (p[0] - pcx) * fac, pcz + (p[1] - pcz) * fac) for p in clipped]
            if footprint_clear(scene, cand, pad=0.65, check_interior=False):
                return cand, True, True
        # Cycle 5 small-shed fallback: allow tight annexes down to 10 m2 with pad=0.55
        if not scene.fsb.has_asphalt(pcx, pcz):
            for fac in (0.96, 0.90, 0.84, 0.78, 0.72, 0.66, 0.60):
                cand = [(pcx + (p[0] - pcx) * fac, pcz + (p[1] - pcz) * fac) for p in clipped]
                if poly_area_xz(cand) >= 10.0 and footprint_clear(scene, cand, pad=0.55, check_interior=False):
                    return cand, True, True
        # Cycle 5 small clear-rect fallback inside composite/partially-asphalted building footprints
        xs = [p[0] for p in clipped]
        zs = [p[1] for p in clipped]
        best_rect = None
        best_score = 0.0
        for ix in range(7):
            for iz in range(7):
                px = min(xs) + (max(xs) - min(xs)) * ix / 6.0
                pz = min(zs) + (max(zs) - min(zs)) * iz / 6.0
                if not pt_in_poly_xz(px, pz, clipped) or scene.fsb.has_asphalt(px, pz):
                    continue
                for hw, hh in ((2.6, 1.8), (2.2, 1.6), (1.9, 1.4), (1.6, 1.2)):
                    for yaw_deg in (0.0, 30.0, -30.0):
                        r_y = math.radians(yaw_deg)
                        cs, sn = math.cos(r_y), math.sin(r_y)
                        cand = [(px + sx * hw * cs - sz * hh * sn, pz + sx * hw * sn + sz * hh * cs)
                                for sx, sz in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0))]
                        if footprint_clear(scene, cand, pad=0.42, check_interior=True, min_area=9.0):
                            sc_area = hw * hh
                            if sc_area > best_score:
                                best_score = sc_area
                                best_rect = cand
                            break
        if best_rect is not None:
            return best_rect, False, True
    return None, False, False


def pt_in_poly_xz(px, pz, poly):
    """Standard ray-casting point-in-polygon in world XZ."""
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / ((zj - zi) or 1e-9) + xi):
            inside = not inside
        j = i
    return inside


def inset_poly_xz(poly, margin=1.2):
    """Inward offset of a simple polygon approximate by shrinking toward centroid."""
    n = len(poly)
    cx = sum(p[0] for p in poly) / n
    cz = sum(p[1] for p in poly) / n
    avg_r = sum(math.hypot(p[0] - cx, p[1] - cz) for p in poly) / n
    fac = max(0.35, (avg_r - margin) / (avg_r or 1.0))
    return [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in poly]


# ==============================================================================
# Lightweight 3D facade windows / shopfronts / balconies
# ==============================================================================

def _quad_pt(scene, fr, u, y, d):
    p0x, p0z = fr["p0"]
    return (p0x + fr["ux"] * u + fr["nx"] * d, y, p0z + fr["uz"] * u + fr["nz"] * d)


def emit_facade_quad(scene, fr, u_a, u_b, y_a, y_b, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
    la = scene.to_local(*_quad_pt(scene, fr, u_a, y_a, d))
    lb = scene.to_local(*_quad_pt(scene, fr, u_b, y_a, d))
    lc = scene.to_local(*_quad_pt(scene, fr, u_b, y_b, d))
    ld = scene.to_local(*_quad_pt(scene, fr, u_a, y_b, d))
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * fr["nx"] + cny * (-fr["nz"]) >= 0.0:
        pts = (la, lb, lc, ld)
        uvs = [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])]
    else:
        pts = (lb, la, ld, lc)
        uvs = [(uv[2], uv[1]), (uv[0], uv[1]), (uv[0], uv[3]), (uv[2], uv[3])]
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, mat, uvs=uvs)


def _face_clear_band(scene, fr, u_a, u_b, out_dist=0.18, min_y=137.5):
    """Ensure facade span [u_a,u_b] plus outward protrusion out_dist never touches GM_ASPHALT."""
    n = max(2, int(math.hypot(u_b - u_a, 0.0) / 0.7) + 1)
    for k in range(n + 1):
        u = u_a + (u_b - u_a) * k / n
        for d in (0.02, out_dist):
            wx, _, wz = _quad_pt(scene, fr, u, 0.0, d)
            if scene.fsb.has_asphalt(wx, wz):
                return False
            if min_y and scene.ground_y(wx, wz) < min_y:
                return False
    return True


def emit_simple_window(scene, fr, uc, wy0, ww, wh):
    """2-tri THA7 window pane for secondary/rear facades."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    if not _face_clear_band(scene, fr, u0, u1, out_dist=0.10):
        return
    y0, y1 = wy0, wy0 + wh
    emit_facade_quad(scene, fr, u0, u1, y0, y1, 0.035, "THA7WindowAtlasDE",
                     uv=(0.05, 0.05, 0.45, 0.95))


def emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="casement"):
    """Lightweight 3D proud-framed German window (~30 verts): THA7 glass, 3D frame bars,
    center mullion, optional roller blind and projecting sill on main facades."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    if not _face_clear_band(scene, fr, u0 - 0.10, u1 + 0.10, out_dist=0.20):
        return
    y0, y1 = wy0, wy0 + wh
    # glass pane slightly behind outer frame plane
    emit_facade_quad(scene, fr, u0, u1, y0, y1, 0.030, "THA7WindowAtlasDE",
                     uv=(0.05, 0.05, 0.45, 0.95))
    fw = 0.09
    fd = 0.075
    # 4 outer frame bars
    emit_facade_quad(scene, fr, u0, u0 + fw, y0, y1, fd, frame_mat)
    emit_facade_quad(scene, fr, u1 - fw, u1, y0, y1, fd, frame_mat)
    emit_facade_quad(scene, fr, u0, u1, y1 - fw, y1, fd, frame_mat)
    emit_facade_quad(scene, fr, u0, u1, y0, y0 + fw, fd, frame_mat)
    if style != "simple":
        um = uc
        emit_facade_quad(scene, fr, um - 0.035, um + 0.035, y0 + fw, y1 - fw, 0.065, frame_mat)
        if style == "raffstore":
            emit_facade_quad(scene, fr, u0 + fw, u1 - fw, y1 - wh * 0.24, y1 - fw, 0.052, "RedSteelDE")
        # projecting sill
        emit_facade_quad(scene, fr, u0 - 0.07, u1 + 0.07, y0 - 0.10, y0 - 0.055, 0.14, frame_mat)


def emit_shopfront(scene, fr, ground_h, shop_text, awning_rgb=None, seed=0,
                   awning_mat=None, bg_rgb=None, fg_rgb=None, emblem=None,
                   sign_span=None, show_awning=True):
    """Cycle 4 German street-level shopfront: dark metal frame, tall THA7 glazing,
    crisp PIL fascia sign, optional striped-look fabric awning with valance,
    plus projecting glazed display / entry bay detail."""
    L = fr["L"]
    margin = min(0.75, L * 0.08)
    u0, u1 = margin, L - margin
    if u1 - u0 < 2.0:
        return
    g0 = 0.20
    g1 = max(2.45, min(ground_h - 0.72, 3.15))
    # dark base kickplate
    emit_facade_quad(scene, fr, u0, u1, 0.02, g0, 0.075, "plinth_dark_de")
    # main glazing band
    emit_facade_quad(scene, fr, u0 + 0.08, u1 - 0.08, g0, g1, 0.045, "THA7WindowAtlasDE",
                     uv=(0.05, 0.05, 0.45, 0.95))
    # vertical dark piers / mullions
    n_bays = max(2, int(round((u1 - u0) / 2.3)))
    emit_facade_quad(scene, fr, u0, u0 + 0.11, g0, g1, 0.085, "DarkMetalFrameDE")
    emit_facade_quad(scene, fr, u1 - 0.11, u1, g0, g1, 0.085, "DarkMetalFrameDE")
    for k in range(1, n_bays):
        um = u0 + (u1 - u0) * k / n_bays
        emit_facade_quad(scene, fr, um - 0.055, um + 0.055, g0, g1, 0.085, "DarkMetalFrameDE")
    # transom bar + lower door/glass rail
    emit_facade_quad(scene, fr, u0, u1, g1, g1 + 0.12, 0.095, "DarkMetalFrameDE")
    emit_facade_quad(scene, fr, u0 + 0.08, u1 - 0.08, 0.72, 0.79, 0.082, "DarkMetalFrameDE")
    # glazed entry door bay offset (slightly recessed frame)
    door_u = u0 + (u1 - u0) * (0.28 if seed % 2 == 0 else 0.72)
    emit_facade_quad(scene, fr, door_u - 0.60, door_u - 0.54, g0, g1 - 0.05, 0.092, "DarkMetalFrameDE")
    emit_facade_quad(scene, fr, door_u + 0.54, door_u + 0.60, g0, g1 - 0.05, 0.092, "DarkMetalFrameDE")
    emit_facade_quad(scene, fr, door_u - 0.54, door_u - 0.03, g0, g1 - 0.05, 0.092, "THA7WindowAtlasDE",
                     uv=(0.05, 0.05, 0.45, 0.95))
    emit_facade_quad(scene, fr, door_u + 0.03, door_u + 0.54, g0, g1 - 0.05, 0.092, "THA7WindowAtlasDE",
                     uv=(0.05, 0.05, 0.45, 0.95))
    # fascia sign band
    if shop_text:
        if bg_rgb is None:
            bg = (28, 68, 44) if seed % 3 == 0 else ((26, 52, 108) if seed % 3 == 1 else (152, 34, 34))
        else:
            bg = bg_rgb
        fg = fg_rgb if fg_rgb is not None else (248, 246, 238)
        sign_key = scene.mat_bank.make_shop_sign_tex(shop_text, bg_rgb=bg, fg_rgb=fg, emblem=emblem)
        s_a, s_b = u0 + 0.1, u1 - 0.1
        if sign_span is not None:
            s_w = min(u1 - u0 - 0.2, float(sign_span))
            uc_s = 0.5 * (u0 + u1)
            s_a, s_b = max(u0 + 0.1, uc_s - s_w * 0.5), min(u1 - 0.1, uc_s + s_w * 0.5)
        # 3D extruded lightbox / channel-letter frame box (top/bottom/side returns + front trim)
        emit_facade_quad(scene, fr, s_a - 0.10, s_b + 0.10, g1 + 0.06, g1 + 0.14, 0.15, "DarkMetalFrameDE")
        emit_facade_quad(scene, fr, s_a - 0.10, s_b + 0.10, g1 + 0.89, g1 + 0.97, 0.15, "DarkMetalFrameDE")
        emit_facade_quad(scene, fr, s_a - 0.10, s_a, g1 + 0.14, g1 + 0.89, 0.15, "DarkMetalFrameDE")
        emit_facade_quad(scene, fr, s_b, s_b + 0.10, g1 + 0.14, g1 + 0.89, 0.15, "DarkMetalFrameDE")
        emit_facade_quad(scene, fr, s_a, s_b, g1 + 0.15, g1 + 0.88, 0.155, sign_key,
                         uv=(0.0, 0.0, 1.0, 1.0))
    # optional fabric awning (3D projecting canopy with valance drop + side cheeks)
    if show_awning and (awning_rgb is not None or awning_mat is not None) and (awning_mat is not None or seed % 2 == 0):
        if awning_mat is None:
            aw_mat = ["AwningRedDE", "AwningGreenDE", "AwningCreamDE"][seed % 3]
        else:
            aw_mat = awning_mat
        aw_u0 = max(u0 - 0.12, 0.15)
        aw_u1 = min(u1 + 0.12, L - 0.15)
        emit_facade_quad(scene, fr, aw_u0, aw_u1, g1 - 0.02, g1 + 0.10, 0.86, aw_mat)
        # underside + valance drop + side cheeks so it reads 3D from street view
        emit_facade_quad(scene, fr, aw_u0, aw_u1, g1 - 0.30, g1 - 0.02, 0.86, aw_mat)
        emit_facade_quad(scene, fr, aw_u0, aw_u0 + 0.07, g1 - 0.02, g1 + 0.10, 0.86, "DarkMetalFrameDE")
        emit_facade_quad(scene, fr, aw_u1 - 0.07, aw_u1, g1 - 0.02, g1 + 0.10, 0.86, "DarkMetalFrameDE")
        # subtle white stripe band along valance for classic German shopfront look
        if seed % 2 == 0 and (aw_u1 - aw_u0) > 3.0:
            vm = 0.5 * (aw_u0 + aw_u1)
            emit_facade_quad(scene, fr, vm - 0.55, vm + 0.55, g1 - 0.27, g1 - 0.12, 0.875, "AwningCreamDE")


def emit_balcony(scene, fr, bay_u, y_floor, width, depth=1.15, flowers=True):
    """Lightweight concrete balcony slab + 3-bar metal railing + planter strip."""
    u0, u1 = bay_u - width * 0.5, bay_u + width * 0.5
    slab_h = 0.16
    par_h = 1.02
    # top slab quad
    p_a = _quad_pt(scene, fr, u0, y_floor, 0.02)
    p_b = _quad_pt(scene, fr, u1, y_floor, 0.02)
    p_c = _quad_pt(scene, fr, u1, y_floor, depth)
    p_d = _quad_pt(scene, fr, u0, y_floor, depth)
    la, lb, lc, ld = [scene.to_local(*p) for p in (p_a, p_b, p_c, p_d)]
    # ensure upward normal
    e1 = (lb[0] - la[0], lb[1] - la[1])
    e2 = (ld[0] - la[0], ld[1] - la[1])
    if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
        top = [la, lb, lc, ld]
    else:
        top = [la, ld, lc, lb]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in top], "concrete_conc",
                        uvs=[(0, 0), (1, 0), (2, 0), (0, 0)], smooth=False)
    # outer front skirt of slab
    emit_facade_quad(scene, fr, u0, u1, y_floor - slab_h, y_floor, depth, "concrete_conc")
    # side skirts
    for ue in (u0, u1):
        pa = _quad_pt(scene, fr, ue, y_floor - slab_h, 0.02)
        pb = _quad_pt(scene, fr, ue, y_floor - slab_h, depth)
        pc = _quad_pt(scene, fr, ue, y_floor, depth)
        pd = _quad_pt(scene, fr, ue, y_floor, 0.02)
        la2, lb2, lc2, ld2 = [scene.to_local(*p) for p in (pa, pb, pc, pd)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (la2, lb2, lc2, ld2)], "concrete_conc",
                            uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    # handrail + mid rail + corner posts (galv steel)
    for h_off in (0.0, 0.50, par_h):
        emit_facade_quad(scene, fr, u0, u1, y_floor + h_off, y_floor + h_off + 0.055, depth, "GalvSteelDE")
    for ue in (u0 + 0.03, 0.5 * (u0 + u1), u1 - 0.03):
        emit_facade_quad(scene, fr, ue - 0.03, ue + 0.03, y_floor, y_floor + par_h, depth, "GalvSteelDE")
    # side rail connectors
    for h_off in (0.0, par_h):
        for ue in (u0, u1):
            pa = _quad_pt(scene, fr, ue, y_floor + h_off, 0.02)
            pb = _quad_pt(scene, fr, ue, y_floor + h_off, depth)
            pc = _quad_pt(scene, fr, ue, y_floor + h_off + 0.055, depth)
            pd = _quad_pt(scene, fr, ue, y_floor + h_off + 0.055, 0.02)
            l2 = [scene.to_local(*p) for p in (pa, pb, pc, pd)]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in l2], "GalvSteelDE",
                                uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    if flowers:
        # planter strip on front of railing (alternating red / green foliage boxes)
        emit_facade_quad(scene, fr, u0 + 0.12, u1 - 0.12, y_floor + 0.68, y_floor + 0.86, depth + 0.08,
                         "AwningRedDE" if int(bay_u * 10) % 2 == 0 else "AwningGreenDE")


def face_band_clear(scene, fr, max_out, min_y=137.7):
    """Check whether facade face + outward band up to max_out is free of asphalt."""
    L = fr["L"]
    n_step = max(3, int(L / 1.0) + 1)
    for k in range(n_step + 1):
        u = L * k / n_step
        for d in (0.08, 0.25, 0.5, 0.85, max_out):
            wx, _, wz = _quad_pt(scene, fr, u, 0.0, d)
            if scene.fsb.has_asphalt(wx, wz):
                return False
            if scene.ground_y(wx, wz) < min_y:
                return False
    return True


def flip_clinker(name, shop_name, idx, btype):
    """Deterministic subset of residential blocks get full red-brick / dark-clinker facades."""
    if name or shop_name or btype in ("garages", "shed", "industrial", "church"):
        return False
    return (idx % 2 == 0) and (idx % 5 in (0, 1, 3))


# ==============================================================================
# Building builder (matched LoD2 + OSM)
# ==============================================================================

def build_building(scene, bld, bbox, idx, block_id, deep_hero=False):
    """Build a detailed 4-sided building matched to LoD2 height + OSM metadata
    under a tight vertex budget. Returns BuildingHandle or None."""
    fp, is_poly, used_clipped = safe_footprint(scene, bld)
    if fp is None:
        return None
    n_edges = len(fp)
    cx = sum(p[0] for p in fp) / n_edges
    cz = sum(p[1] for p in fp) / n_edges
    area = poly_area_xz(fp)
    h_total = max(3.4, float(bld.get("height_m") or 8.0))
    name = (bld.get("name") or "").strip()
    shop_name = (bld.get("shop_name") or "").strip()
    btype = (bld.get("building_type") or "").lower()
    rshape = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    rng = random.Random(idx * 131 + 17)

    is_commercial = (name in FLAT_ONLY_NAMES) or btype in ("commercial", "retail", "supermarket", "office")
    is_civic = (btype in ("civic", "government", "school", "kindergarten", "industrial")
                and name not in ("Haus der Jugend", "Steinmetz Maschke"))
    is_garage_shed = btype in ("garages", "shed")

    # Contextual Unterneustadt material palette: clinker/red brick + warm/cream stucco,
    # clay/slate roofs with green-slate/copper accent + sedum green flat roofs.
    clinker_band = False
    if is_garage_shed:
        wall_mat = ["plaster_grey_de", "plaster_cream_de", "brick_sand_de"][idx % 3]
        roof = "flat" if is_poly or n_edges != 4 else ("gable" if idx % 2 == 0 else "flat")
        roof_mat = ["concrete_conc", "roof_metal_de", "roof_sedum_de"][idx % 3]
    elif is_commercial:
        wall_mat = "plaster_grey_de" if name != "Finanzamt Kassel I" else "plaster_cream_de"
        roof = "flat"
        roof_mat = "roof_metal_de" if name == "Lidl" else ("roof_sedum_de" if idx % 2 == 0 else "concrete_conc")
    elif is_civic or (h_total >= 18.0 and not is_poly):
        wall_mat = ["plaster_cream_de", "plaster_warm_de", "brick_sand_de", "plaster_grey_de"][idx % 4]
        if n_edges == 4 and idx % 2 == 0 and h_total < 24.0:
            roof = "hip" if idx % 4 == 0 else "gable"
            roof_mat = ["roof_clay_de", "roof_slate_de", "roof_copper_de"][idx % 3]
        else:
            roof = "flat"
            roof_mat = ["roof_sedum_de", "concrete_conc", "roof_metal_de"][idx % 3]
    elif is_poly:
        wall_mat = WALL_MATS[(idx * 7 + 3) % len(WALL_MATS)]
        roof = "flat"
        roof_mat = ["roof_sedum_de", "roof_metal_de", "concrete_conc"][idx % 3]
    elif "hip" in rshape:
        wall_mat = WALL_MATS[(idx * 7 + 3) % len(WALL_MATS)]
        roof = "hip"
        roof_mat = "roof_slate_green_de" if ("slate" in rcol or "grey" in rcol) else (
            "roof_copper_de" if idx % 5 == 0 else "roof_clay_de")
    else:
        wall_mat = WALL_MATS[(idx * 7 + 3) % len(WALL_MATS)]
        roof = "gable" if idx % 6 != 0 else "hip"
        r_mod = idx % 10
        if r_mod in (0, 1, 4):
            roof_mat = "roof_clay_de"
        elif r_mod in (2, 5, 8):
            roof_mat = "roof_slate_de"
        elif r_mod in (3, 6):
            roof_mat = "roof_slate_green_de"
        elif r_mod == 7:
            roof_mat = "roof_copper_de"
        else:
            roof_mat = "roof_clay_de"
    if btype == "church":
        wall_mat = "brick_red_hero_de"
        roof = "gable"
        roof_mat = "roof_slate_green_de"

    # Compute storeys & roof rise estimation first
    roof_add = 0.55
    if roof != "flat":
        try:
            _corners, _m = kbk.oriented_rect_from_poly(fp)
            _e0 = math.hypot(_corners[1][0] - _corners[0][0], _corners[1][1] - _corners[0][1])
            _e1 = math.hypot(_corners[2][0] - _corners[1][0], _corners[2][1] - _corners[1][1])
            _smin = min(_e0, _e1)
            if roof == "hip":
                roof_add = min(3.4, max(1.5, _smin * 0.28))
            else:
                roof_add = min(3.6, max(1.6, _smin * 0.30))
        except Exception:
            roof_add = 2.4
    if roof == "flat":
        roof_add = 0.55 if n_edges == 4 else 1.15
        floor_h = 3.25 if h_total > 15.0 else 3.0
        floors = max(1, min(12, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.65, (h_total - 0.65 - roof_add) / float(floors))
    else:
        floor_h = 3.05 if h_total > 8.0 else 2.80
        floors = max(1, min(8, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.55, (h_total - 0.65 - roof_add) / float(floors))

    # Clinker ground-floor band / full red-brick apartment blocks along street corridors
    if (not is_commercial) and (not is_garage_shed) and (btype != "church"):
        if flip_clinker(name, shop_name, idx, btype):
            wall_mat = "brick_red_de" if idx % 2 == 0 else "klinker_dark_de"
        elif floors >= 2 and not is_poly and idx % 3 == 1:
            clinker_band = True

    bld_name = f"{block_id}_{idx:03d}"
    bh = scene.add_building(
        footprint_xz=fp,
        floors=floors,
        floor_h=round(floor_h, 3),
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=0.65,
        mask=False,
        collider=True,
        name=bld_name,
    )
    bh.flush_faces()

    # Clinker ground-floor plinth band wrapping the ground storey on clinker_band blocks
    if clinker_band and not (shop_name or name in ("Lidl", "Audi Zentrum Kassel")):
        clk_mat = "klinker_dark_de" if idx % 2 == 0 else "brick_red_de"
        band_y0 = bh.plinth_top_y - 0.10
        band_y1 = bh.plinth_top_y + min(2.85, bh.floor_h - 0.32)
        for ei in range(n_edges):
            fr_c = bh.faces[str(ei)]
            if fr_c["L"] >= 4.0 and face_band_clear(scene, fr_c, 0.12):
                emit_facade_quad(scene, fr_c, 0.02, fr_c["L"] - 0.02, band_y0, band_y1, 0.016, clk_mat)
                emit_facade_quad(scene, fr_c, 0.02, fr_c["L"] - 0.02, band_y1, band_y1 + 0.11, 0.032, "granite_de")

    edge_lens = [(ei, bh.faces[str(ei)]["L"]) for ei in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]

    # Cycle 4: authentic named OSM shop signage + awnings + glazed bays on matched facades
    has_shop = False
    shop_edges = set()
    ov = SHOP_OVERRIDES.get(str(bld.get("id") or ""))
    if ov is not None and floors >= 1:
        want_n = ov.get("normal") or (0.0, 1.0)
        best_e, best_dot = None, -2.0
        for ei in range(n_edges):
            fr_t = bh.faces[str(ei)]
            if fr_t["L"] < 5.5:
                continue
            dot = fr_t["nx"] * want_n[0] + fr_t["nz"] * want_n[1]
            if dot > best_dot and face_band_clear(scene, fr_t, 0.92):
                best_dot, best_e = dot, ei
        if best_e is not None and best_dot > 0.65:
            fr_s = bh.faces[str(best_e)]
            emit_shopfront(
                scene, fr_s, bh.plinth_h + bh.floor_h, ov["text"],
                awning_rgb=None, seed=idx + 3,
                awning_mat=ov.get("awning_mat"),
                bg_rgb=ov.get("bg"), fg_rgb=ov.get("fg"),
                emblem=ov.get("emblem"), sign_span=ov.get("span"),
                show_awning=ov.get("show_awning", True),
            )
            shop_edges.add(best_e)
            has_shop = True
            # Optional secondary facade sign (e.g. Jimenez & Batke corners)
            if ov.get("second_normal") is not None:
                wn2 = ov["second_normal"]
                be2, bd2 = None, -2.0
                for ei in range(n_edges):
                    if ei == best_e:
                        continue
                    fr_t = bh.faces[str(ei)]
                    if fr_t["L"] < 5.5:
                        continue
                    dot = fr_t["nx"] * wn2[0] + fr_t["nz"] * wn2[1]
                    if dot > bd2 and face_band_clear(scene, fr_t, 0.92):
                        bd2, be2 = dot, ei
                if be2 is not None and bd2 > 0.65:
                    emit_shopfront(
                        scene, bh.faces[str(be2)], bh.plinth_h + bh.floor_h, ov["text"],
                        awning_rgb=None, seed=idx + 5,
                        awning_mat=ov.get("awning_mat"),
                        bg_rgb=ov.get("bg"), fg_rgb=ov.get("fg"),
                        emblem=None, sign_span=ov.get("second_span", ov.get("span")),
                        show_awning=ov.get("show_awning", True),
                    )
                    shop_edges.add(be2)

    # Standard shopfront on main facade (if named shop/commercial and not already dressed)
    fr_main = bh.faces[str(main_edge)]
    Lm = float(fr_main["L"])
    if (not has_shop) and (shop_name or name in ("Lidl", "Audi Zentrum Kassel")) and floors >= 1 and fr_main["L"] >= 7.0:
        if face_band_clear(scene, fr_main, 1.2):
            s_text = (shop_name or name)[:22]
            aw = (152, 34, 34) if idx % 2 == 0 else None
            aw_m = ["AwningRedDE", "AwningGreenDE", "AwningBlueDE", "AwningBurgundyDE"][idx % 4]
            emit_shopfront(scene, fr_main, bh.plinth_h + bh.floor_h, s_text, awning_rgb=aw,
                           seed=idx, awning_mat=aw_m if idx % 2 == 0 else None,
                           emblem="audi" if name == "Audi Zentrum Kassel" else None)
            has_shop = True
            shop_edges.add(main_edge)
    elif (not has_shop) and floors >= 2 and fr_main["L"] >= 8.0 and (btype in ("commercial", "retail", "mixed") or idx % 4 == 0) and "church" not in btype:
        if face_band_clear(scene, fr_main, 1.1):
            emit_shopfront(scene, fr_main, bh.plinth_h + bh.floor_h, None, awning_rgb=None, seed=idx)
            has_shop = True
            shop_edges.add(main_edge)
    # Additional small neighborhood commercial glazed bay on secondary street edge for boxy apartments
    if (not has_shop) and btype in ("apartments", "yes") and floors >= 2 and n_edges <= 8:
        for ei in range(n_edges):
            if ei in shop_edges:
                continue
            fr_t = bh.faces[str(ei)]
            if 8.0 <= fr_t["L"] <= 34.0 and face_band_clear(scene, fr_t, 0.92) and is_clear(
                scene, fr_t["p0"][0] + fr_t["ux"] * fr_t["L"] * 0.5 + fr_t["nx"] * 4.0,
                fr_t["p0"][1] + fr_t["uz"] * fr_t["L"] * 0.5 + fr_t["nz"] * 4.0,
                pad=1.8, min_y=137.8,
            ) and (idx + ei) % 13 == 0:
                disp = ["B\u00e4ckerei", "Apotheke", "Fahrradladen", "W\u00e4scherei", "Bistro", "Blumenhaus"][(idx + ei) % 6]
                bgc = [(34, 62, 36), (26, 56, 108), (150, 34, 34), (42, 44, 48)][(idx + ei) % 4]
                awm = ["AwningGreenDE", "AwningRedDE", "AwningCreamDE", "AwningBlueDE"][(idx + ei) % 4]
                emit_shopfront(scene, fr_t, bh.plinth_h + bh.floor_h, disp, seed=idx + ei,
                               awning_mat=awm, bg_rgb=bgc, sign_span=6.4)
                shop_edges.add(ei)
                break

    # Windows on ALL 4 sides / all polygon edges
    for ei in range(n_edges):
        fr = bh.faces[str(ei)]
        L = fr["L"]
        if L < 3.6:
            continue
        is_main = (ei == main_edge)
        is_shop_edge = (ei in shop_edges)
        u_off = 0.95 if L > 6.0 else 0.45
        usable = max(1.0, L - 2.0 * u_off)
        bay_w = (4.6 if deep_hero else 5.2) if (is_main or is_shop_edge) else 6.0
        nb = max(1, min(6 if (is_main and deep_hero) else (4 if (is_main or is_shop_edge) else 3), int(round(usable / bay_w))))
        start_fl = 1 if is_shop_edge else 0
        if floors <= start_fl:
            continue
        ww = min(1.42 if (is_main or is_shop_edge) else 1.28, bay_w * 0.46)
        wh = min(1.52, bh.floor_h - 1.05)
        if wh < 0.72:
            continue
        wy_base = 0.82
        style = "raffstore" if ((is_main or is_shop_edge) and idx % 4 == 0) else "casement"
        # For deep_hero buildings, use mapkit recessed 3D windows on main facade (capped bays)
        if deep_hero and is_main and nb >= 2 and floors <= 4:
            try:
                bh.add_window_grid(str(ei), floors=list(range(start_fl, floors)),
                                   bays=min(nb, 4), style="casement_de" if style != "raffstore" else "raffstore_grey",
                                   recess=0.11, frame_mat=frame_mat)
                continue
            except Exception:
                pass
        for fl in range(start_fl, floors):
            fl_y0 = bh.plinth_top_y + fl * bh.floor_h
            wy0 = fl_y0 + wy_base
            if wy0 + wh > bh.eave_y - 0.20:
                wy0 = max(fl_y0 + 0.32, bh.eave_y - 0.20 - wh)
            for b_i in range(nb):
                uc = u_off + usable * (b_i + 0.5) / nb
                if is_main or is_shop_edge:
                    emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style=style)
                else:
                    emit_simple_window(scene, fr, uc, wy0, ww, wh)

    # Entry door on secondary facade (non-shop buildings)
    if not has_shop and floors >= 1 and edge_lens[1][1] >= 5.5 and idx % 2 == 0:
        fr_e = bh.faces[str(second_edge)]
        if face_band_clear(scene, fr_e, 0.8):
            uc = fr_e["L"] * 0.5
            emit_simple_window(scene, fr_e, uc, bh.plinth_top_y + 0.06, 1.18, 2.15)
            emit_facade_quad(scene, fr_e, uc - 0.68, uc + 0.68, bh.plinth_top_y + 2.21,
                             bh.plinth_top_y + 2.36, 0.52, "concrete_conc")

    # Lightweight balcony stack on residential multi-storey buildings
    if floors >= 2 and area >= 110.0 and (idx % 3 == 1 or (idx % 5 == 2 and area >= 150.0)) and "church" not in btype:
        fr_m = bh.faces[str(main_edge)]
        Lm = fr_m["L"]
        if Lm >= 7.0 and face_band_clear(scene, fr_m, 1.45):
            uc = Lm * (0.34 if idx % 2 == 0 else 0.66)
            b_idx = 0 if not has_shop else 1
            for fl in range(max(1, b_idx), min(floors, 4)):
                wy_b = bh.plinth_top_y + fl * bh.floor_h
                emit_balcony(scene, fr_m, uc, wy_b, width=min(2.3, Lm * 0.32), depth=1.12,
                             flowers=(fl % 2 == 0))

    # Cycle 3: projecting Erker (oriel bay window) on selected 3-5 storey corners
    if (not used_clipped) and 3 <= floors <= 6 and Lm >= 7.5 and idx % 9 == 2 and "church" not in btype:
        fr_m = bh.faces[str(main_edge)]
        uc_e = Lm * 0.50
        bay_w = 1.75
        if face_span_clear(scene, fr_m, uc_e - bay_w * 0.5 - 0.1, uc_e + bay_w * 0.5 + 0.1, 0.42):
            e_y0 = bh.plinth_top_y + (1 if has_shop else 0) * bh.floor_h + 0.35
            e_y1 = bh.eave_y - 0.28
            if e_y1 - e_y0 > 4.2:
                # bay sides + front glazing + stone cap/base
                for ue in (uc_e - bay_w * 0.5, uc_e + bay_w * 0.5):
                    p0 = _quad_pt(scene, fr_m, ue, e_y0, 0.02)
                    p1 = _quad_pt(scene, fr_m, ue, e_y0, 0.36)
                    p2 = _quad_pt(scene, fr_m, ue, e_y1, 0.36)
                    p3 = _quad_pt(scene, fr_m, ue, e_y1, 0.02)
                    lpts = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
                    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in lpts], wall_mat,
                                        uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
                emit_facade_quad(scene, fr_m, uc_e - bay_w * 0.5, uc_e + bay_w * 0.5, e_y0, e_y1, 0.37, wall_mat)
                emit_facade_quad(scene, fr_m, uc_e - bay_w * 0.55, uc_e + bay_w * 0.55, e_y1, e_y1 + 0.16, 0.42, "granite_de")
                emit_facade_quad(scene, fr_m, uc_e - bay_w * 0.52, uc_e + bay_w * 0.52, e_y0 - 0.16, e_y0, 0.40, "concrete_conc")
                n_efl = max(1, int((e_y1 - e_y0) / bh.floor_h))
                for fl in range(n_efl):
                    wy_e = e_y0 + 0.45 + fl * bh.floor_h
                    if wy_e + 1.25 < e_y1 - 0.1:
                        emit_facade_quad(scene, fr_m, uc_e - bay_w * 0.36, uc_e + bay_w * 0.36,
                                         wy_e, wy_e + 1.25, 0.40, "THA7WindowAtlasDE",
                                         uv=(0.05, 0.05, 0.45, 0.95))
                        emit_facade_quad(scene, fr_m, uc_e - 0.04, uc_e + 0.04,
                                         wy_e, wy_e + 1.25, 0.42, frame_mat)

    # Roof clutter: chimneys/dormers on gable/hip, HVAC/PV & skylights on flat roofs & grid-clipped roofs
    rng = random.Random(idx * 131 + 17)
    roof_top = bh.eave_y + (0.16 if roof == "flat" else bh.roof_h)
    if used_clipped and area >= 180.0 and is_clear(scene, cx, cz, pad=0.6, min_y=137.5):
        # Dressed industrial/hall grid roof: steel/aluminium ridge skylights + HVAC packs
        # along the main building axis so clipped polygon roofs never read as bare slabs
        _c, _m = kbk.oriented_rect_from_poly(fp)
        e0d = (_c[1][0] - _c[0][0], _c[1][1] - _c[0][1])
        e0L = math.hypot(*e0d) or 1.0
        uxr, uzr = e0d[0] / e0L, e0d[1] / e0L
        e1d = (_c[2][0] - _c[1][0], _c[2][1] - _c[1][1])
        e1L = math.hypot(*e1d) or 1.0
        vxr, vzr = e1d[0] / e1L, e1d[1] / e1L
        deck_y = roof_top + 0.02
        for s_off in (-0.22, 0.22):
            for t_i in range(-2, 3):
                t_u = t_i * min(5.0, e0L * 0.16)
                for seg in (-1, 1):
                    px = cx + uxr * (t_u + seg * 1.35) + vxr * (s_off * min(e1L, 24.0))
                    pz = cz + uzr * (t_u + seg * 1.35) + vzr * (s_off * min(e1L, 24.0))
                    if pt_in_poly_xz(px, pz, fp) and is_clear(scene, px, pz, pad=0.2, min_y=137.4):
                        # skylight frame + glass strip
                        add_world_box(scene, px - 0.68, deck_y, pz - 0.68, px + 0.68, deck_y + 0.30, pz + 0.68, "SolarFrameAluDE")
                        add_world_box(scene, px - 0.56, deck_y + 0.28, pz - 0.56, px + 0.56, deck_y + 0.36, pz + 0.56, "THA7WindowAtlasDE")
        # rooftop HVAC + duct packs centrally inside roof polygon
        for h_i, (u_off, v_off) in enumerate(((e0L * 0.24, 0.0), (-e0L * 0.22, e1L * 0.14))):
            hx = cx + uxr * u_off + vxr * v_off
            hz = cz + uzr * u_off + vzr * v_off
            if pt_in_poly_xz(hx, hz, fp):
                add_world_box(scene, hx - 1.6, deck_y, hz - 1.0, hx + 1.6, deck_y + 1.35, hz + 1.0, "GalvSteelDE")
                add_world_box(scene, hx - 1.1, deck_y + 1.35, hz - 0.6, hx + 1.1, deck_y + 1.55, hz + 0.6, "DarkMetalFrameDE")
        # perimeter steel walkway/parapet pucks
        for k_cc in range(0, len(fp), max(1, len(fp) // 5)):
            qx, qz = fp[k_cc]
            if is_clear(scene, qx, qz, pad=0.15, min_y=137.4):
                add_world_box(scene, qx - 0.35, roof_top - 0.1, qz - 0.35, qx + 0.35, roof_top + 0.55, qz + 0.35, "GalvSteelDE")
    if roof == "flat" and area >= 90.0 and is_clear(scene, cx, cz, pad=0.6, min_y=137.6):
        # Cycle 3: tilted solar PV arrays on sedum/green flat roofs
        if roof_mat == "roof_sedum_de" and area >= 180.0:
            add_rooftop_solar_pv(scene, cx, cz, roof_top, min(7.6, max(3.4, Lm * 0.38)),
                                 min(4.2, max(2.2, area / 160.0)), fp)
        # rooftop HVAC box
        if idx % 2 == 0:
            hx = cx + rng.uniform(-0.18, 0.18) * max(2.0, Lm * 0.5)
            hz = cz + rng.uniform(-0.18, 0.18) * max(2.0, Lm * 0.5)
            add_world_box(scene, hx - 1.3, roof_top, hz - 0.85, hx + 1.3, roof_top + 1.35, hz + 0.85, "GalvSteelDE")
        if area >= 420.0 and idx % 2 == 1:
            # stair penthouse
            add_world_box(scene, cx - 1.8, roof_top, cz - 1.5, cx + 1.8, roof_top + 2.1, cz + 1.5, wall_mat)
        if area >= 600.0:
            # roof skylight strips (THA7)
            add_world_box(scene, cx - 2.4, roof_top + 0.02, cz - 0.8, cx - 0.4, roof_top + 0.32, cz + 0.8, "THA7WindowAtlasDE")
            add_world_box(scene, cx + 0.4, roof_top + 0.02, cz - 0.8, cx + 2.4, roof_top + 0.32, cz + 0.8, "THA7WindowAtlasDE")
    elif roof in ("gable", "hip") and n_edges == 4 and area >= 35.0 and idx % 2 == 0:
        # Cycle 3: dormers on pitched roofs (selected residential/corner buildings)
        if roof == "gable" and Lm >= 8.5 and area >= 90.0 and idx % 3 != 0:
            add_pitched_roof_dormers(scene, fp, bh, roof_mat, wall_mat, frame_mat, Lm, idx)
        # chimney on ridge area
        chx = cx + rng.uniform(-0.12, 0.12) * max(1.0, fr_main["L"] * 0.4)
        chz = cz + rng.uniform(-0.12, 0.12) * max(1.0, fr_main["L"] * 0.4)
        add_world_box(scene, chx - 0.42, bh.eave_y + bh.roof_h * 0.35, chz - 0.42,
                      chx + 0.42, bh.eave_y + bh.roof_h + 0.75, chz + 0.42, "brick_red_de")
        add_world_box(scene, chx - 0.50, bh.eave_y + bh.roof_h + 0.72, chz - 0.50,
                      chx + 0.50, bh.eave_y + bh.roof_h + 0.88, chz + 0.50, "plinth_dark_de")

    # Downspouts at two corners on non-asphalt side
    if area >= 60.0:
        for p_corner in (fp[0], fp[n_edges // 2]):
            if is_clear(scene, p_corner[0], p_corner[1], pad=0.15, min_y=137.6):
                gy = scene.ground_y(p_corner[0], p_corner[1])
                add_world_box(scene, p_corner[0] - 0.06, gy - 0.3, p_corner[1] - 0.06,
                              p_corner[0] + 0.06, bh.eave_y - 0.05, p_corner[1] + 0.06, "GalvSteelDE")

    record_built_fp(bld_name, fp)
    return bh


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat, uv_scale=1.0):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat, uv_scale=uv_scale, skip_bottom=False)


def add_rooftop_solar_pv(scene, cx, cz, roof_top, span_u, span_v, fp=None, yaw_deg=18.0):
    """Photo-voltaic solar array mounted on flat/sedum roofs: rows of tilted
    blue PV modules on aluminium ballast frames."""
    r_yaw = math.radians(yaw_deg)
    ca, sa = math.cos(r_yaw), math.sin(r_yaw)
    n_rows = 2 if span_v >= 3.2 else 1
    n_cols = max(2, int(round(span_u / 1.85)))
    for r in range(n_rows):
        v_off = (r - (n_rows - 1) * 0.5) * 1.85
        for c in range(n_cols):
            u_off = (c - (n_cols - 1) * 0.5) * 1.72
            px = cx + u_off * ca - v_off * sa
            pz = cz + u_off * sa + v_off * ca
            if fp is not None and not pt_in_poly_xz(px, pz, fp):
                continue
            if not is_clear(scene, px, pz, pad=0.25, min_y=137.3):
                continue
            # module dimensions 1.56m wide x 1.44m tall tilted ~14 deg
            hw, ht = 0.76, 0.70
            h_lift = 0.28
            h_low = 0.12
            # 4 bottom corners & 4 top corners in local rotated frame
            def m_pt(du, dv, dy):
                wx = px + (du * ca - dv * sa)
                wz = pz + (du * sa + dv * ca)
                return (wx, roof_top + dy, wz)
            b0 = m_pt(-hw, -ht * 0.5, h_low)
            b1 = m_pt(hw, -ht * 0.5, h_low)
            b2 = m_pt(hw, ht * 0.5, h_lift)
            b3 = m_pt(-hw, ht * 0.5, h_lift)
            l0, l1, l2, l3 = [scene.to_local(*p) for p in (b0, b1, b2, b3)]
            # front/back edges so panel has thickness
            scene.mesh.add_quad_auto_uv(l0, l1, l2, l3, "SolarPanelPVDE", uv_scale=0.9)
            scene.mesh.add_quad_auto_uv(l3, l2, l1, l0, "SolarFrameAluDE", uv_scale=0.9)
            # ballast legs
            for du in (-hw + 0.12, hw - 0.12):
                for dv, dy in ((-ht * 0.5, h_low / 2.0), (ht * 0.5, h_lift / 2.0)):
                    qx = px + (du * ca - dv * sa)
                    qz = pz + (du * sa + dv * ca)
                    add_world_box(scene, qx - 0.04, roof_top - 0.02, qz - 0.04,
                                  qx + 0.04, roof_top + dy + 0.04, qz + 0.04, "SolarFrameAluDE")


def add_pitched_roof_dormers(scene, fp, bh, roof_mat, wall_mat, frame_mat, Lm, idx):
    """Add 2 gabled roof dormers (Gauben) on gable roofs, oriented cleanly along
    the ridge axis using the same corner geometry as mapkit."""
    corners, _m = kbk.oriented_rect_from_poly(fp)
    c_in = [(sum(p[0] for p in corners) / 4.0 + (p[0] - sum(q[0] for q in corners) / 4.0) * 0.96,
             sum(p[1] for p in corners) / 4.0 + (p[1] - sum(q[1] for q in corners) / 4.0) * 0.96) for p in corners]
    e01 = math.hypot(c_in[1][0] - c_in[0][0], c_in[1][1] - c_in[0][1])
    e12 = math.hypot(c_in[2][0] - c_in[1][0], c_in[2][1] - c_in[1][1])
    if e01 >= e12:
        a0, a1, b0, b1 = c_in[0], c_in[1], c_in[3], c_in[2]
        short_span = e12
    else:
        a0, a1, b0, b1 = c_in[1], c_in[2], c_in[0], c_in[3]
        short_span = e01
    e_len = max(e01, e12)
    if e_len < 7.5 or short_span < 5.0:
        return
    ux, uz = (a1[0] - a0[0]) / e_len, (a1[1] - a0[1]) / e_len
    # inward normal pointing from a-side to b-side
    nx, nz = -(a1[1] - a0[1]) / e_len, (a1[0] - a0[0]) / e_len
    mid_a = (0.5 * (a0[0] + a1[0]), 0.5 * (a0[1] + a1[1]))
    if (b0[0] - mid_a[0]) * nx + (b0[1] - mid_a[1]) * nz < 0.0:
        nx, nz = -nx, -nz
    # a-side faces outward opposite to (nx,nz)
    out_n = (-nx, -nz)
    eave_y = bh.eave_y
    rh = bh.roof_h
    # place 2 dormers along a-side roof slope at u = 0.30, 0.70
    half_s = 0.5 * short_span
    for frac in (0.30, 0.70):
        du = (frac - 0.5) * e_len * 0.82
        cx_d = mid_a[0] + ux * du
        cz_d = mid_a[1] + uz * du
        # distance from a-edge toward ridge ~ 32% of short_span
        in_dist = half_s * 0.34
        base_x = cx_d + nx * in_dist
        base_z = cz_d + nz * in_dist
        base_y = eave_y + rh * (in_dist / half_s) - 0.15
        hw = 0.72
        depth = 1.15
        h_dorm = 1.18
        # dormer front frame definition (called emit_facade_quad)
        fr_d = {
            "p0": (base_x - ux * hw + out_n[0] * depth, base_z - uz * hw + out_n[1] * depth),
            "ux": ux, "uz": uz, "nx": out_n[0], "nz": out_n[1], "L": 2.0 * hw,
        }
        # side cheeks
        for sgn in (-1.0, 1.0):
            ex = base_x + ux * (sgn * hw)
            ez = base_z + uz * (sgn * hw)
            fx = ex + out_n[0] * depth
            fz = ez + out_n[1] * depth
            p0l = scene.to_local(ex, base_y - 0.4, ez)
            p1l = scene.to_local(fx, base_y - 0.4, fz)
            p2l = scene.to_local(fx, base_y + h_dorm, fz)
            p3l = scene.to_local(ex, base_y + h_dorm, ez)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p0l, p1l, p2l, p3l)], wall_mat,
                                uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p3l, p2l, p1l, p0l)], wall_mat,
                                uvs=[(0, 1), (1, 1), (1, 0), (0, 0)])
        # front wall, window, sill, gable mini-roof
        emit_facade_quad(scene, fr_d, 0.0, 2.0 * hw, base_y - 0.4, base_y + h_dorm, depth, wall_mat)
        emit_facade_quad(scene, fr_d, 0.14, 2.0 * hw - 0.14, base_y + 0.10, base_y + h_dorm - 0.10, depth + 0.025,
                         "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
        emit_facade_quad(scene, fr_d, hw - 0.03, hw + 0.03, base_y + 0.10, base_y + h_dorm - 0.10, depth + 0.04, frame_mat)
        emit_facade_quad(scene, fr_d, -0.06, 2.0 * hw + 0.06, base_y - 0.45, base_y - 0.32, depth + 0.12, "granite_de")
        # small pitched cap roof
        rx = base_x + nx * (in_dist * 0.55)
        rz = base_z + nz * (in_dist * 0.55)
        f0 = (base_x - ux * (hw + 0.12) + out_n[0] * (depth + 0.12), base_z - uz * (hw + 0.12) + out_n[1] * (depth + 0.12))
        f1 = (base_x + ux * (hw + 0.12) + out_n[0] * (depth + 0.12), base_z + uz * (hw + 0.12) + out_n[1] * (depth + 0.12))
        apex_y = base_y + h_dorm + 0.52
        la = scene.to_local(f0[0], base_y + h_dorm, f0[1])
        lb = scene.to_local(f1[0], base_y + h_dorm, f1[1])
        lc = scene.to_local(rx + ux * (hw + 0.12), apex_y, rz + uz * (hw + 0.12))
        ld = scene.to_local(rx - ux * (hw + 0.12), apex_y, rz - uz * (hw + 0.12))
        scene.mesh.add_quad_auto_uv(la, lb, lc, ld, roof_mat, uv_scale=0.8)
        scene.mesh.add_quad_auto_uv(ld, lc, lb, la, roof_mat, uv_scale=0.8)
        # front gable triangle
        tf0 = scene.to_local(f0[0], base_y + h_dorm, f0[1])
        tf1 = scene.to_local(f1[0], base_y + h_dorm, f1[1])
        tfa = scene.to_local(0.5 * (f0[0] + f1[0]) + nx * 0.55, apex_y, 0.5 * (f0[1] + f1[1]) + nz * 0.55)
        scene.mesh.add_tri_world(tf0, tf1, tfa, wall_mat)
        scene.mesh.add_tri_world(tf1, tf0, tfa, wall_mat)


def sanitize_collision_boxes(scene):
    """Shrink/shift building collision boxes whose 3x3 interior grid touches GM_ASPHALT."""
    for box in scene.collision_boxes:
        if box.get("kind") not in ("building", "structure"):
            continue
        cx0, cz0 = float(box["cx"]), float(box["cz"])
        L0, W0 = float(box["length"]), float(box["width"])
        yaw = math.radians(float(box.get("yawDeg", 0.0)))
        ca, sa = math.cos(yaw), math.sin(yaw)

        def hits_at(cx, cz, Lv, Wv):
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    wx = cx + su * Lv * ca - sv * Wv * sa
                    wz = cz + su * Lv * sa + sv * Wv * ca
                    if scene.fsb.has_asphalt(wx, wz):
                        return True
            return False

        def apply_box(cx, cz, nl, nw):
            box["cx"] = round(cx, 2)
            box["cz"] = round(cz, 2)
            box["length"] = round(nl, 2)
            box["width"] = round(nw, 2)
            hl, hw = 0.5 * nl, 0.5 * nw
            rx = hl * abs(ca) + hw * abs(sa)
            rz = hl * abs(sa) + hw * abs(ca)
            box["aabb"] = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]

        if not hits_at(cx0, cz0, L0, W0):
            continue
        fixed = False
        # 1) Try shrinking in place
        for fac in (0.92, 0.85, 0.78, 0.72, 0.66, 0.60, 0.52, 0.45, 0.38, 0.30, 0.22):
            nl, nw = max(2.0, L0 * fac), max(2.0, W0 * fac)
            if not hits_at(cx0, cz0, nl, nw):
                apply_box(cx0, cz0, nl, nw)
                fixed = True
                break
        if fixed:
            continue
        # 2) Try shifting slightly + shrinking
        for r in (1.5, 3.0, 5.0, 8.0, 12.0):
            for k in range(12):
                ang = 2.0 * math.pi * k / 12.0
                nx_, nz_ = cx0 + r * math.cos(ang), cz0 + r * math.sin(ang)
                for fac in (0.60, 0.40, 0.25, 0.16):
                    nl, nw = max(2.0, L0 * fac), max(2.0, W0 * fac)
                    if not hits_at(nx_, nz_, nl, nw):
                        apply_box(nx_, nz_, nl, nw)
                        fixed = True
                        break
                if fixed:
                    break
            if fixed:
                break
        if not fixed:
            # 3) Compact 2x2 box at nearest clear point to centroid
            pt = nearest_clear(scene, cx0, cz0, pad=2.0, max_r=35.0, step=1.5, min_y=137.0)
            if pt is not None:
                apply_box(pt[0], pt[1], 2.0, 2.0)
            else:
                apply_box(cx0, cz0, 0.5, 0.5)


# ==============================================================================
# Promenades, quay walls, bridge parapets
# ==============================================================================

def add_promenade_strip(scene, pts_xz, width=3.2, paver=PROM_MAT, half_bias=0.0):
    """Terrain-conformed riverfront promenade paver strip with buried outer skirts.
    Skips any segment whose expanded corners/midpoint touch GM_ASPHALT or water."""
    clean = []
    for p in pts_xz:
        if is_clear(scene, p[0], p[1], pad=1.45, min_y=137.56):
            clean.append((float(p[0]), float(p[1])))
    if len(clean) < 2:
        return
    hw = 0.5 * float(width)
    for i in range(len(clean) - 1):
        ax, az = clean[i]
        bx, bz = clean[i + 1]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 1.0:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        # subdivide long segments (~4m) for terrain conformity
        n_sub = max(1, int(math.ceil(L / 4.0)))
        for k in range(n_sub):
            t0 = k / float(n_sub)
            t1 = (k + 1) / float(n_sub)
            xa, za = ax + dx * t0, az + dz * t0
            xb, zb = ax + dx * t1, az + dz * t1
            c00 = (xa + nx * (-hw + half_bias), za + nz * (-hw + half_bias))
            c01 = (xa + nx * (hw + half_bias), za + nz * (hw + half_bias))
            c10 = (xb + nx * (-hw + half_bias), zb + nz * (-hw + half_bias))
            c11 = (xb + nx * (hw + half_bias), zb + nz * (hw + half_bias))
            mid = (0.5 * (xa + xb), 0.5 * (za + zb))
            if any(scene.fsb.has_asphalt(q[0], q[1]) for q in (c00, c01, c10, c11, mid)):
                continue
            if any(scene.ground_y(q[0], q[1]) < 137.46 for q in (c00, c01, c10, c11)):
                continue
            # top surface at +0.04m above local ground
            ys = [scene.ground_y(q[0], q[1]) + 0.045 for q in (c00, c01, c10, c11)]
            v00 = scene.to_local(c00[0], ys[0], c00[1])
            v01 = scene.to_local(c01[0], ys[1], c01[1])
            v11 = scene.to_local(c11[0], ys[3], c11[1])
            v10 = scene.to_local(c10[0], ys[2], c10[1])
            scene.mesh.add_quad_auto_uv(v00, v10, v11, v01, paver, uv_scale=0.8, force_up=True)
            # buried outer skirts (both sides) to prevent any lift/shadow gap
            for side_s, qa, qb in ((1.0, c00, c10), (-1.0, c01, c11)):
                qa_y = scene.ground_y(qa[0], qa[1]) + 0.045
                qb_y = scene.ground_y(qb[0], qb[1]) + 0.045
                la = scene.to_local(qa[0], qa_y, qa[1])
                lb = scene.to_local(qb[0], qb_y, qb[1])
                la_b = scene.to_local(qa[0], qa_y - 0.85, qa[1])
                lb_b = scene.to_local(qb[0], qb_y - 0.85, qb[1])
                scene.mesh.add_quad_auto_uv(la_b, lb_b, lb, la, "plinth_dark_de", uv_scale=1.0)


def add_quay_wall(scene, pts_xz, wall_h=0.78, thick=0.65, drop=2.6, mat=QUAY_MAT):
    """Stone quay wall / embankment cap along riverbank points (placed on land side)."""
    clean = []
    for p in pts_xz:
        if is_clear(scene, p[0], p[1], pad=0.42, min_y=137.52):
            clean.append((float(p[0]), float(p[1])))
    if len(clean) < 2:
        return
    ht = 0.5 * float(thick)
    for i in range(len(clean) - 1):
        ax, az = clean[i]
        bx, bz = clean[i + 1]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 1.2:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        n_sub = max(1, int(math.ceil(L / 4.5)))
        for k in range(n_sub):
            t0 = k / float(n_sub)
            t1 = (k + 1) / float(n_sub)
            xa, za = ax + dx * t0, az + dz * t0
            xb, zb = ax + dx * t1, az + dz * t1
            c00 = (xa - nx * ht, za - nz * ht)
            c01 = (xa + nx * ht, za + nz * ht)
            c10 = (xb - nx * ht, zb - nz * ht)
            c11 = (xb + nx * ht, zb + nz * ht)
            mid = (0.5 * (xa + xb), 0.5 * (za + zb))
            if any(scene.fsb.has_asphalt(q[0], q[1]) for q in (c00, c01, c10, c11, mid)):
                continue
            gy = scene.ground_y(mid[0], mid[1])
            y_top = gy + wall_h
            y_bot = gy - drop
            # land-side retaining face (inland side), river-side face, top cap
            # top cap
            la = scene.to_local(c00[0], y_top, c00[1])
            lb = scene.to_local(c10[0], y_top, c10[1])
            lc = scene.to_local(c11[0], y_top, c11[1])
            ld = scene.to_local(c01[0], y_top, c01[1])
            scene.mesh.add_quad_auto_uv(la, lb, lc, ld, mat, uv_scale=0.9, force_up=True)
            # river-side vertical face
            scene.mesh.add_quad_auto_uv(
                scene.to_local(c00[0], y_bot, c00[1]), scene.to_local(c10[0], y_bot, c10[1]),
                lb, la, mat, uv_scale=0.9)
            # inland-side vertical face
            scene.mesh.add_quad_auto_uv(
                scene.to_local(c01[0], y_bot, c01[1]), scene.to_local(c11[0], y_bot, c11[1]),
                lc, ld, mat, uv_scale=0.9)


def add_quay_railing(scene, pts_xz, height=0.95, post_spacing=3.2):
    """Dark metal railing welded onto quay wall top along points."""
    clean = []
    for p in pts_xz:
        if is_clear(scene, p[0], p[1], pad=0.40, min_y=137.50):
            clean.append((float(p[0]), float(p[1])))
    for i in range(len(clean) - 1):
        ax, az = clean[i]
        bx, bz = clean[i + 1]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 1.5:
            continue
        n_post = max(1, int(round(L / post_spacing)))
        y_top = scene.ground_y(0.5 * (ax + bx), 0.5 * (az + bz)) + 0.78
        for k in range(n_post + 1):
            t = k / float(n_post)
            px, pz = ax + dx * t, az + dz * t
            y0 = scene.ground_y(px, pz) + 0.74
            la = scene.to_local(px, y0, pz)
            lb = scene.to_local(px, y0 + height, pz)
            scene.mesh.add_cylinder_world(la[0], la[1], la[2], lb[2], 0.032,
                                          "DarkMetalFrameDE", segs=5, cap_top=True)
        # top rail bar in 3 segments along polyline
        for h_off in (height - 0.03, height * 0.5):
            la = scene.to_local(ax, scene.ground_y(ax, az) + 0.78 + h_off, az)
            lb = scene.to_local(bx, scene.ground_y(bx, bz) + 0.78 + h_off, bz)
            mx = 0.5 * (la[0] + lb[0])
            my = 0.5 * (la[1] + lb[1])
            mz = 0.5 * (la[2] + lb[2])
            vx, vy, vz = lb[0] - la[0], lb[1] - la[1], lb[2] - la[2]
            seg_l = math.sqrt(vx * vx + vy * vy + vz * vz)
            if seg_l < 0.05:
                continue
            # thin horizontal bar box (axis-aligned approx in local -> use 4 long quads)
            r = 0.035
            ux, uy, uz = vx / seg_l, vy / seg_l, vz / seg_l
            # perpendicular in XZ
            px_, pz_ = -uz, ux
            pl = math.hypot(px_, pz_) or 1.0
            px_, pz_ = px_ / pl * r, pz_ / pl * r
            a0 = (la[0] - px_, la[1] - r, la[2] - pz_)
            a1 = (la[0] + px_, la[1] - r, la[2] + pz_)
            a2 = (la[0] + px_, la[1] + r, la[2] + pz_)
            a3 = (la[0] - px_, la[1] + r, la[2] - pz_)
            b0 = (lb[0] - px_, lb[1] - r, lb[2] - pz_)
            b1 = (lb[0] + px_, lb[1] - r, lb[2] + pz_)
            b2 = (lb[0] + px_, lb[1] + r, lb[2] + pz_)
            b3 = (lb[0] - px_, lb[1] + r, lb[2] - pz_)
            for quad in ((a0, a1, b1, b0), (a1, a2, b2, b1), (a2, a3, b3, b2), (a3, a0, b0, b3)):
                scene.mesh.add_quad_auto_uv(*quad, "DarkMetalFrameDE", uv_scale=1.0)


def add_fueldabruecke_parapets(scene):
    """Continuous stone parapet walls, coping and bollard piers flanking both
    embankments of the Fuldabruecke SW approach (x 7336..7392, z -6998..-6955).
    Each segment is built from chunky 0.55 m thick sandstone blocks + dark coping + buried skirt."""
    lines = [
        # south / upstream side (east-bound approach edge)
        [(7341.94, -6998.40), (7344.55, -6995.37), (7347.16, -6992.34), (7349.78, -6989.32),
         (7352.39, -6986.29), (7355.01, -6983.26), (7357.62, -6980.24), (7360.24, -6977.21),
         (7362.85, -6974.18), (7365.47, -6971.15), (7368.08, -6968.13), (7370.69, -6965.10),
         (7373.31, -6962.07), (7375.92, -6959.04), (7378.54, -6956.02), (7381.53, -6953.32),
         (7384.90, -6950.94), (7387.90, -6948.24)],
        # north / downstream side (west-bound approach edge)
        [(7356.46, -6963.38), (7359.45, -6960.67), (7362.82, -6958.30), (7365.44, -6955.27),
         (7368.05, -6952.25), (7370.67, -6949.22), (7373.28, -6946.19), (7375.90, -6943.16),
         (7378.51, -6940.14), (7381.13, -6937.11), (7383.74, -6934.08), (7386.35, -6931.06),
         (7388.97, -6928.03), (7391.58, -6925.00)],
    ]
    wall_h = 1.02
    half_t = 0.30
    for li, line in enumerate(lines):
        # keep only strictly dry, asphalt-free vertices
        pts = []
        for x, z in line:
            if not scene.fsb.has_asphalt(x, z) and scene.ground_y(x, z) >= 137.35:
                if is_clear(scene, x, z, pad=0.42, min_y=137.35):
                    pts.append((x, z))
        for i in range(len(pts) - 1):
            ax, az = pts[i]
            bx, bz = pts[i + 1]
            dx, dz = bx - ax, bz - az
            L = math.hypot(dx, dz)
            if L < 0.8:
                continue
            ux, uz = dx / L, dz / L
            nx, nz = -uz, ux
            # subdivide into 2.2m stone courses for terrain conformity
            n_sub = max(1, int(math.ceil(L / 2.2)))
            for k in range(n_sub):
                t0, t1 = k / float(n_sub), (k + 1) / float(n_sub)
                xa, za = ax + dx * t0, az + dz * t0
                xb, zb = ax + dx * t1, az + dz * t1
                # 4 corners of wall block
                c00 = (xa - nx * half_t, za - nz * half_t)
                c01 = (xa + nx * half_t, za + nz * half_t)
                c10 = (xb - nx * half_t, zb - nz * half_t)
                c11 = (xb + nx * half_t, zb + nz * half_t)
                if any(scene.fsb.has_asphalt(q[0], q[1]) for q in (c00, c01, c10, c11)):
                    continue
                mid = (0.5 * (xa + xb), 0.5 * (za + zb))
                gy = scene.ground_y(mid[0], mid[1])
                y_top = gy + wall_h
                y_bot = gy - 2.4
                # top cap (dark coping)
                la = scene.to_local(c00[0], y_top + 0.08, c00[1])
                lb = scene.to_local(c10[0], y_top + 0.08, c10[1])
                lc = scene.to_local(c11[0], y_top + 0.08, c11[1])
                ld = scene.to_local(c01[0], y_top + 0.08, c01[1])
                scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "plinth_dark_de", uv_scale=0.9, force_up=True)
                mt = scene.to_local(c00[0], y_top - 0.04, c00[1])
                mt2 = scene.to_local(c10[0], y_top - 0.04, c10[1])
                mt3 = scene.to_local(c11[0], y_top - 0.04, c11[1])
                mt4 = scene.to_local(c01[0], y_top - 0.04, c01[1])
                scene.mesh.add_quad_auto_uv(mt, mt2, mt3, mt4, "granite_de", uv_scale=0.9, force_up=True)
                # outer & inner sandstone faces
                scene.mesh.add_quad_auto_uv(
                    scene.to_local(c00[0], y_bot, c00[1]), scene.to_local(c10[0], y_bot, c10[1]),
                    mt2, mt, QUAY_MAT, uv_scale=0.85)
                scene.mesh.add_quad_auto_uv(
                    scene.to_local(c01[0], y_bot, c01[1]), scene.to_local(c11[0], y_bot, c11[1]),
                    mt3, mt4, QUAY_MAT, uv_scale=0.85)
                # end caps
                scene.mesh.add_quad_auto_uv(
                    scene.to_local(c00[0], y_bot, c00[1]), scene.to_local(c01[0], y_bot, c01[1]),
                    mt4, mt, QUAY_MAT, uv_scale=0.85)
                scene.mesh.add_quad_auto_uv(
                    scene.to_local(c10[0], y_bot, c10[1]), scene.to_local(c11[0], y_bot, c11[1]),
                    mt3, mt2, QUAY_MAT, uv_scale=0.85)
        # Stone bridge bollard piers with dark pyramid caps every ~14m (strict asphalt clearance)
        for pi in range(0, len(pts), 6):
            px, pz = pts[pi]
            if not is_clear(scene, px, pz, pad=0.72, min_y=137.35):
                continue
            gy = scene.ground_y(px, pz)
            add_world_box(scene, px - 0.44, gy - 2.2, pz - 0.44, px + 0.44, gy + 1.34, pz + 0.44,
                          QUAY_MAT, uv_scale=0.8)
            add_world_box(scene, px - 0.54, gy + 1.30, pz - 0.54, px + 0.54, gy + 1.48, pz + 0.54,
                          "plinth_dark_de", uv_scale=0.9)


# ==============================================================================
# Safe prop helpers
# ==============================================================================

def add_lamp_safe(scene, wx, wz, height=8.0, block_box=None):
    pt = nearest_clear(scene, wx, wz, pad=1.4, max_r=14.0, min_y=137.7, in_box=block_box)
    if pt is None:
        return False
    try:
        res = scene.add_lamp_row([pt], spacing=60.0, style="de_galv_led", min_dedup_m=11.0, height=height)
        return bool(res)
    except Exception as exc:
        print(f"  [warn] lamp skipped: {exc}")
        return False


def add_tree_safe(scene, wx, wz, species="linden", scale=0.95, yaw=35.0, block_box=None):
    pt = nearest_clear(scene, wx, wz, pad=2.0, max_r=18.0, min_y=137.8, in_box=block_box)
    if pt is None:
        return False
    tx, tz = pt
    # global tree separation >= 7.5m (audit requires >= 6.0m)
    for ox, oz in TREE_POSITIONS:
        if math.hypot(tx - ox, tz - oz) < 7.5:
            return False
    try:
        scene.add_tree((tx, tz), species=species, scale=scale, yaw_deg=yaw)
        TREE_POSITIONS.append((tx, tz))
        return True
    except Exception as exc:
        print(f"  [warn] tree skipped: {exc}")
        return False


def add_bench_safe(scene, wx, wz, yaw=0.0, length=1.8, block_box=None):
    pt = nearest_clear(scene, wx, wz, pad=1.1, max_r=12.0, min_y=137.7, in_box=block_box)
    if pt is None:
        return False
    try:
        furniture_de.add_german_park_bench(scene, pt, yaw=yaw, length=length)
        return True
    except Exception as exc:
        print(f"  [warn] bench skipped: {exc}")
        return False


def add_bollard_safe(scene, wx, wz, yaw=0.0, block_box=None):
    pt = nearest_clear(scene, wx, wz, pad=0.8, max_r=8.0, min_y=137.7, in_box=block_box)
    if pt is None:
        return False
    try:
        furniture_de.add_stvo_bollard(scene, pt, yaw=yaw, style="drop_post")
        return True
    except Exception as exc:
        return False


def add_planter_safe(scene, wx, wz, yaw=0.0, seed=42, block_box=None):
    pt = nearest_clear(scene, wx, wz, pad=1.3, max_r=10.0, min_y=137.7, in_box=block_box)
    if pt is None:
        return False
    try:
        furniture_de.add_hex_concrete_planter(scene, pt, yaw=yaw, with_shrub=True, seed=seed)
        return True
    except Exception as exc:
        return False


def add_stvo_safe(scene, wx, wz, yaw=0.0, code="Z205", block_box=None):
    pt = nearest_clear(scene, wx, wz, pad=0.9, max_r=10.0, min_y=137.7, in_box=block_box)
    if pt is None:
        return False
    try:
        scene.add_stvo_sign(pt, yaw=yaw, code=code, height=2.2)
        return True
    except Exception as exc:
        return False


def add_shelter_safe(scene, wx, wz, yaw=0.0, block_box=None):
    pt = nearest_clear(scene, wx, wz, pad=2.4, max_r=16.0, min_y=137.7, in_box=block_box)
    if pt is None:
        return False
    try:
        scene.add_bus_shelter(pt, yaw=yaw, bays=2, style="de_glass_dark")
        return True
    except Exception as exc:
        return False


def add_pylon_safe(scene, wx, wz, yaw=0.0, block_box=None):
    pt = nearest_clear(scene, wx, wz, pad=1.1, max_r=12.0, min_y=137.7, in_box=block_box)
    if pt is None:
        return False
    try:
        furniture_de.add_nvv_stop_pylon(scene, pt, yaw=yaw)
        return True
    except Exception as exc:
        return False


def add_hedge_safe(scene, pts_xz, height=1.10, width=0.78, seed=42, block_box=None):
    """Add organic hedge only along densely verified non-asphalt, land-side spans."""
    clean = []
    for p in pts_xz:
        if is_clear(scene, p[0], p[1], pad=1.45, min_y=137.85, avoid_bld=True):
            if block_box is None or (block_box[0] + 1.6 <= p[0] <= block_box[1] - 1.6 and
                                     block_box[2] + 1.6 <= p[1] <= block_box[3] - 1.6):
                clean.append((float(p[0]), float(p[1])))
    if len(clean) < 2:
        return False
    # Validate every 0.8m along the polyline with pad = width/2 + 0.95
    pad = 0.5 * float(width) + 1.0
    ok_pts = []
    for i in range(len(clean) - 1):
        ax, az = clean[i]
        bx, bz = clean[i + 1]
        L = math.hypot(bx - ax, bz - az)
        if L < 1.0:
            continue
        n_st = max(2, int(math.ceil(L / 0.8)))
        seg_ok = []
        for k in range(n_st + 1):
            t = k / float(n_st)
            sx, sz = ax + (bx - ax) * t, az + (bz - az) * t
            if is_clear(scene, sx, sz, pad=pad, min_y=137.85, avoid_bld=True):
                seg_ok.append((sx, sz))
            else:
                if len(seg_ok) >= 3:
                    ok_pts.append(seg_ok)
                seg_ok = []
        if len(seg_ok) >= 3:
            ok_pts.append(seg_ok)
    added = False
    for seg in ok_pts:
        # downsample to endpoints (mapkit resamples at 0.45m internally)
        if math.hypot(seg[-1][0] - seg[0][0], seg[-1][1] - seg[0][1]) < 2.5:
            continue
        # pass intermediate vertices every ~6m to follow bends
        poly = [seg[0]] + seg[6::7] + [seg[-1]]
        try:
            scene.add_hedge(poly, height=height, width=width, style="privet_trimmed", seed=seed)
            added = True
        except Exception as exc:
            print(f"  [warn] hedge skipped: {exc}")
    return added


# ==============================================================================
# Bespoke Unterneustaedter Kirche (hero landmark, Block 3)
# ==============================================================================

def add_kirche_churchyard(scene, church_fp, rcx, rcz):
    """Cycle 6: Historic Unterneustaedter Kirche churchyard dressing:
    - Dark basalt cobblestone paving aprons ('basalt_cobble', +0.045m above terrain, buried
      perimeter skirts) covering ALL 4 sides of the church so bright-green FSB foreground lawn
      in sv_commons_01/02/06/07/08 is replaced by weathered basalt cobble & light sandstone
      apron borders, strictly off GM_ASPHALT & building footprints.
    - Curved low weathered sandstone retaining wall (0.94m high, stone coping, buried skirt)
      along East/SE perimeter with parking entry gap, topped by a low historic wrought-iron
      railing (stanchions, top/mid rails, vertical pickets & spear finials).
    - 8 weathered historic grave slabs along East gable wall base.
    - 3 weathered wrought-iron lantern posts along the churchyard entrance path (stone plinth,
      fluted pole, scrolled bracket arm, hexagonal cage with cream opal panes & metal cap).
    - Carved sandstone memorial bench / plinth with recessed dark plaque beside East gable.
    - 3 flush-seated parked cars + painted stall lines + wheel stops in East churchyard bay."""
    # Nearby non-church building polygons to strictly exclude from paving
    _nearby_bld_polys = [
        [(7654.3, -6923.0), (7661.1, -6911.8), (7645.5, -6901.3), (7655.1, -6879.9),
         (7643.8, -6874.2), (7629.2, -6905.6), (7654.3, -6923.0)],
        [(7620.4, -6891.6), (7611.9, -6909.0), (7600.5, -6903.5), (7609.0, -6886.1), (7620.4, -6891.6)],
        [(7718.0, -6989.1), (7695.4, -6974.0), (7689.4, -6970.0), (7673.5, -6959.3),
         (7665.7, -6970.9), (7707.5, -6998.9), (7709.6, -6995.7), (7712.3, -6997.6), (7718.0, -6989.1)],
        [(7687.06, -6930.59), (7667.19, -6917.18), (7660.53, -6927.09), (7680.68, -6940.31)],
    ]

    def in_c(px, pz):
        if pt_in_poly_xz(px, pz, church_fp):
            return True
        for op in _nearby_bld_polys:
            if pt_in_poly_xz(px, pz, op):
                return True
        return pt_in_built_fp(px, pz, pad=0.12)

    def pave_patch(x0, x1, z0, z1, step=1.4, min_y=137.55, edge_skirts=True, max_drop=0.95):
        """Terrain-conformed basalt cobble paving patch with buried outer skirts."""
        nx_t = int(math.ceil((x1 - x0) / step))
        nz_t = int(math.ceil((z1 - z0) / step))
        placed = 0
        for ix in range(nx_t):
            for iz in range(nz_t):
                xa = x0 + ix * step
                xb = min(x1, xa + step)
                za = z0 + iz * step
                zb = min(z1, za + step)
                if (xb - xa) < 0.72 or (zb - za) < 0.72:
                    continue
                cs_pt = [(xa, za), (xb, za), (xb, zb), (xa, zb)]
                xm, zm = 0.5 * (xa + xb), 0.5 * (za + zb)
                ok = True
                for qx, qz in cs_pt + [(xm, zm)]:
                    if scene.fsb.has_asphalt(qx, qz) or scene.ground_y(qx, qz) < min_y or in_c(qx, qz):
                        ok = False
                        break
                if not ok:
                    continue
                # Extra asphalt & church plinth clearance at edge midpoints
                for ox, oz in ((0.18, 0.0), (-0.18, 0.0), (0.0, 0.18), (0.0, -0.18)):
                    qx, qz = xm + ox, zm + oz
                    if scene.fsb.has_asphalt(qx, qz) or in_c(qx, qz):
                        ok = False
                        break
                if not ok:
                    continue
                # Avoid tiny steep corner spikes (>max_drop height delta across a tile)
                ys_g = [scene.ground_y(q[0], q[1]) for q in cs_pt]
                if max(ys_g) - min(ys_g) > max_drop:
                    continue
                ys = [y + 0.045 for y in ys_g]
                lpts = [scene.to_local(cs_pt[i][0], ys[i], cs_pt[i][1]) for i in range(4)]
                scene.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], "basalt_cobble",
                                            uv_scale=0.55, force_up=True)
                if edge_skirts:
                    # buried perimeter skirts (local Z = elevation) prevent any lift/shadow gap
                    if ix == 0:
                        la, lb = lpts[3], lpts[0]
                        scene.mesh.add_quad_auto_uv((la[0], la[1], la[2] - 0.42), (lb[0], lb[1], lb[2] - 0.42),
                                                    lb, la, "plinth_dark_de", uv_scale=1.0)
                    if ix == nx_t - 1:
                        la, lb = lpts[1], lpts[2]
                        scene.mesh.add_quad_auto_uv((la[0], la[1], la[2] - 0.42), (lb[0], lb[1], lb[2] - 0.42),
                                                    lb, la, "plinth_dark_de", uv_scale=1.0)
                    if iz == 0:
                        la, lb = lpts[0], lpts[1]
                        scene.mesh.add_quad_auto_uv((la[0], la[1], la[2] - 0.42), (lb[0], lb[1], lb[2] - 0.42),
                                                    lb, la, "plinth_dark_de", uv_scale=1.0)
                    if iz == nz_t - 1:
                        la, lb = lpts[2], lpts[3]
                        scene.mesh.add_quad_auto_uv((la[0], la[1], la[2] - 0.42), (lb[0], lb[1], lb[2] - 0.42),
                                                    lb, la, "plinth_dark_de", uv_scale=1.0)
                placed += 1
        return placed

    # A) Extended basalt cobblestone churchyard paving on ALL 4 sides of church
    # 1. East & South-East churchyard apron (existing + expanded)
    pave_patch(7654.0, 7672.8, -6974.4, -6948.6, step=1.85, min_y=137.92, max_drop=1.05)
    # 2. North flank & NE approach (eliminates North green background in commons_06/01)
    pave_patch(7621.5, 7664.5, -6978.2, -6967.8, step=1.65, min_y=137.55, max_drop=1.05)
    # 3. West gable approach (eliminates West-side green strip in commons_02/08)
    pave_patch(7615.5, 7627.5, -6984.0, -6934.5, step=1.45, min_y=137.50, max_drop=1.10)
    # 4. South flank & SE forecourt apron (fills clear area south of nave & portal)
    pave_patch(7625.0, 7665.5, -6951.2, -6938.0, step=1.70, min_y=137.80, max_drop=1.05)
    # 5. South-West wedge foreground (eliminates bright-green foreground lawn in sv_commons_02)
    pave_patch(7619.5, 7636.0, -6953.0, -6930.5, step=1.12, min_y=137.55, max_drop=1.15)
    # 6. South foreground lawn wedge at sv_commons_01 (replaces bright-green lawn!)
    pave_patch(7611.5, 7647.0, -6926.5, -6900.0, step=1.25, min_y=137.76, max_drop=1.12)

    # B) Curved low weathered sandstone retaining wall along East/SE churchyard arc
    # with parking entry gap + low historic wrought-iron railing atop curved wall
    arc_south = [(7658.0, -6975.8), (7663.5, -6975.0), (7668.0, -6972.6), (7671.0, -6968.4),
                 (7672.5, -6963.8)]
    arc_north = [(7672.2, -6954.2), (7670.6, -6951.0), (7667.2, -6949.2), (7663.0, -6949.5),
                 (7658.5, -6950.5)]
    wall_h = 0.94
    half_t = 0.24
    for arc in (arc_south, arc_north):
        pts = [(x, z) for (x, z) in arc
               if (not scene.fsb.has_asphalt(x, z)) and (not in_c(x, z))]
        for i in range(len(pts) - 1):
            ax, az = pts[i]
            bx, bz = pts[i + 1]
            dx, dz = bx - ax, bz - az
            L = math.hypot(dx, dz)
            if L < 0.8:
                continue
            ux, uz = dx / L, dz / L
            nx, nz = -uz, ux
            n_sub = max(1, int(math.ceil(L / 1.8)))
            for k in range(n_sub):
                t0, t1 = k / float(n_sub), (k + 1) / float(n_sub)
                xa, za = ax + dx * t0, az + dz * t0
                xb, zb = ax + dx * t1, az + dz * t1
                c00 = (xa - nx * half_t, za - nz * half_t)
                c01 = (xa + nx * half_t, za + nz * half_t)
                c10 = (xb - nx * half_t, zb - nz * half_t)
                c11 = (xb + nx * half_t, zb + nz * half_t)
                mid = (0.5 * (xa + xb), 0.5 * (za + zb))
                if any(scene.fsb.has_asphalt(q[0], q[1]) or in_c(q[0], q[1]) for q in (c00, c01, c10, c11)):
                    continue
                gy = scene.ground_y(mid[0], mid[1])
                y_top = gy + wall_h
                y_bot = gy - 1.15
                la = scene.to_local(c00[0], y_top + 0.08, c00[1])
                lb = scene.to_local(c10[0], y_top + 0.08, c10[1])
                lc = scene.to_local(c11[0], y_top + 0.08, c11[1])
                ld = scene.to_local(c01[0], y_top + 0.08, c01[1])
                scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "KonigStoneTrimDE", uv_scale=0.9, force_up=True)
                mt = scene.to_local(c00[0], y_top - 0.03, c00[1])
                mt2 = scene.to_local(c10[0], y_top - 0.03, c10[1])
                mt3 = scene.to_local(c11[0], y_top - 0.03, c11[1])
                mt4 = scene.to_local(c01[0], y_top - 0.03, c01[1])
                scene.mesh.add_quad_auto_uv(
                    scene.to_local(c00[0], y_bot, c00[1]), scene.to_local(c10[0], y_bot, c10[1]),
                    mt2, mt, "stone_wall_de", uv_scale=0.85)
                scene.mesh.add_quad_auto_uv(
                    scene.to_local(c01[0], y_bot, c01[1]), scene.to_local(c11[0], y_bot, c11[1]),
                    mt3, mt4, "stone_wall_de", uv_scale=0.85)
                if i == 0 and k == 0:
                    scene.mesh.add_quad_auto_uv(
                        scene.to_local(c00[0], y_bot, c00[1]), scene.to_local(c01[0], y_bot, c01[1]),
                        mt4, mt, "stone_wall_de", uv_scale=0.85)
                if i == len(pts) - 2 and k == n_sub - 1:
                    scene.mesh.add_quad_auto_uv(
                        scene.to_local(c10[0], y_bot, c10[1]), scene.to_local(c11[0], y_bot, c11[1]),
                        mt3, mt2, "stone_wall_de", uv_scale=0.85)
                # Low historic wrought-iron railing mounted atop sandstone coping cap
                y_rail0 = y_top + 0.08
                h_rail = 0.66
                # Top & lower horizontal rails
                add_beam_world(scene, (xa, y_rail0 + h_rail, za), (xb, y_rail0 + h_rail, zb),
                               half_w=0.022, mat="DarkMetalFrameDE", half_h=0.022)
                add_beam_world(scene, (xa, y_rail0 + 0.16, za), (xb, y_rail0 + 0.16, zb),
                               half_w=0.018, mat="DarkMetalFrameDE", half_h=0.018)
                # Stanchions & vertical iron pickets every ~0.42m
                n_pick = max(2, int(round((L / n_sub) / 0.42)))
                for kp in range(n_pick + 1):
                    tp = kp / float(n_pick)
                    px, pz = xa + (xb - xa) * tp, za + (zb - za) * tp
                    is_post = (kp == 0 or kp == n_pick)
                    pr = 0.026 if is_post else 0.014
                    lx_p, ly_p, lz_p = scene.to_local(px, y_rail0, pz)
                    scene.mesh.add_cylinder_world(lx_p, ly_p, lz_p, lz_p + h_rail + (0.10 if is_post else 0.02),
                                                  pr, "DarkMetalFrameDE", segs=5, cap_top=True)
                    if is_post:
                        # Small decorative iron collar & finial orb
                        scene.mesh.add_cylinder_world(lx_p, ly_p, lz_p + h_rail + 0.08, lz_p + h_rail + 0.16,
                                                      0.036, "DarkMetalFrameDE", segs=5, cap_top=True)
        # Low stone gate-piers at entry gap ends
        for gx, gz in (pts[0], pts[-1]):
            gy = scene.ground_y(gx, gz)
            add_world_box(scene, gx - 0.28, gy - 0.5, gz - 0.28, gx + 0.28, gy + wall_h + 0.22, gz + 0.28,
                          "stone_wall_de", uv_scale=0.8)
            add_world_box(scene, gx - 0.34, gy + wall_h + 0.20, gz - 0.34, gx + 0.34, gy + wall_h + 0.34, gz + 0.34,
                          "KonigStoneTrimDE", uv_scale=0.8)
            # Carved stone ball finial on gate pier
            lxg, lyg, lzg = scene.to_local(gx, gy + wall_h + 0.34, gz)
            scene.mesh.add_cylinder_world(lxg, lyg, lzg, lzg + 0.28, 0.16, "KonigStoneTrimDE", segs=8, cap_top=True)

    # C) Historic weathered stone grave slabs lined along East gable wall base (verified clear)
    grave_pts = [
        (7656.2, -6953.2, 12.0, 0.82, 0.52, False),
        (7656.6, -6955.6, 10.0, 0.74, 0.48, True),
        (7657.0, -6958.1, 12.0, 0.88, 0.55, False),
        (7657.4, -6961.0, 8.0, 0.68, 0.44, True),
        (7657.6, -6963.8, 11.0, 0.80, 0.50, False),
        (7657.4, -6966.6, 9.0, 0.62, 0.52, True),
        (7657.0, -6969.2, 11.0, 0.76, 0.46, False),
        (7655.3, -6972.4, 14.0, 0.72, 0.48, False),
    ]
    for gi, (gx, gz, gyaw, gw, gd, lean) in enumerate(grave_pts):
        if scene.fsb.has_asphalt(gx, gz) or in_c(gx, gz):
            continue
        gy = scene.ground_y(gx, gz)
        gr = math.radians(gyaw)
        cs_, sn_ = math.cos(gr), math.sin(gr)
        gmat = "GraveSlabStoneDE" if gi % 2 == 0 else "GraveSlabDarkDE"
        gh = 0.96 + (gi % 3) * 0.14
        tilt = 0.12 if lean else -0.04
        hv = gd * 0.26

        def gp(u, v, dy):
            return (gx + u * cs_ - v * sn_, gy + dy, gz + u * sn_ + v * cs_)

        p_b0 = gp(-gw * 0.5, -hv, 0.02); p_b1 = gp(gw * 0.5, -hv, 0.02)
        p_b2 = gp(gw * 0.5, hv, 0.02); p_b3 = gp(-gw * 0.5, hv, 0.02)
        p_t0 = gp(-gw * 0.5 + tilt, -hv, gh); p_t1 = gp(gw * 0.5 + tilt, -hv, gh)
        p_t2 = gp(gw * 0.5 + tilt, hv, gh); p_t3 = gp(-gw * 0.5 + tilt, hv, gh)
        for quad in ((p_t0, p_t1, p_t2, p_t3), (p_t0, p_t1, p_b1, p_b0), (p_t1, p_t2, p_b2, p_b1),
                     (p_t2, p_t3, p_b3, p_b2), (p_t3, p_t0, p_b0, p_b3)):
            lq = [scene.to_local(*q) for q in quad]
            scene.mesh.add_quad_auto_uv(lq[0], lq[1], lq[2], lq[3], gmat, uv_scale=1.0)
        add_world_box(scene, gx - 0.32, gy - 0.15, gz - 0.22, gx + 0.32, gy + 0.08, gz + 0.22, "plinth_dark_de")

    # D) 3 Weathered Wrought-Iron Lantern Posts along churchyard entrance path
    lantern_pts = [
        (7656.5, -6951.8, 205.0),
        (7663.5, -6969.0, 245.0),
        (7645.5, -6947.2, 15.0),
    ]
    for (lx, lz, lyaw) in lantern_pts:
        if scene.fsb.has_asphalt(lx, lz) or in_c(lx, lz):
            continue
        gy = scene.ground_y(lx, lz)
        # Carved stone base plinth & chamfered cap
        add_world_box(scene, lx - 0.22, gy - 0.35, lz - 0.22, lx + 0.22, gy + 0.30, lz + 0.22,
                      "KonigStoneTrimDE", uv_scale=0.9)
        add_world_box(scene, lx - 0.27, gy + 0.28, lz - 0.27, lx + 0.27, gy + 0.40, lz + 0.27,
                      "KonigStoneTrimDE", uv_scale=0.9)
        # Tapered fluted wrought-iron pole + decorative rings
        ll = scene.to_local(lx, gy + 0.40, lz)
        scene.mesh.add_cylinder_world(ll[0], ll[1], ll[2], ll[2] + 2.42, 0.048, "DarkMetalFrameDE", segs=6, cap_top=True)
        for ry_off, rr in ((0.68, 0.082), (1.55, 0.070), (2.72, 0.068)):
            scene.mesh.add_cylinder_world(ll[0], ll[1], ll[2] + ry_off, ll[2] + ry_off + 0.07,
                                          rr, "DarkMetalFrameDE", segs=6, cap_top=True)
        # Scrolled bracket arm projecting 0.48m toward walkway
        r_ar = math.radians(lyaw)
        ax_w, az_w = math.cos(r_ar), math.sin(r_ar)
        p_arm0 = (lx, gy + 3.16, lz)
        p_arm1 = (lx + ax_w * 0.50, gy + 3.20, lz + az_w * 0.50)
        add_beam_world(scene, p_arm0, p_arm1, half_w=0.024, mat="DarkMetalFrameDE", half_h=0.024)
        # Diagonal scroll brace underneath arm
        add_beam_world(scene, (lx, gy + 2.76, lz),
                       (lx + ax_w * 0.32, gy + 3.15, lz + az_w * 0.32),
                       half_w=0.018, mat="DarkMetalFrameDE", half_h=0.018)
        # Hexagonal lantern head at arm end (local axes: X=East, Y=North(-Z), Z=Up/Elevation!)
        hx_l = lx + ax_w * 0.46
        hz_l = lz + az_w * 0.46
        hy0 = gy + 3.02
        h_cx, h_cy, h_cz = scene.to_local(hx_l, hy0, hz_l)
        # Cream opal glass core inside open dark metal cage frame
        scene.mesh.add_cylinder_world(h_cx, h_cy, h_cz + 0.02, h_cz + 0.40, 0.135, "AwningCreamDE", segs=6, cap_top=True, cap_bottom=True)
        # 6 slender dark metal corner ribs around hexagonal opal lantern head
        for k6 in range(6):
            aa = 2.0 * math.pi * k6 / 6.0
            rx_x = math.cos(aa) * 0.165
            rx_y = math.sin(aa) * 0.165
            p_rb = (hx_l + rx_x, hy0, hz_l + rx_y)
            p_rt = (hx_l + rx_x, hy0 + 0.44, hz_l + rx_y)
            add_beam_world(scene, p_rb, p_rt, half_w=0.018, mat="DarkMetalFrameDE", half_h=0.018)
        # Clean 6-sided dark metal cage ring top & bottom + conical cap + finial
        scene.mesh.add_cylinder_world(h_cx, h_cy, h_cz - 0.04, h_cz + 0.02, 0.185, "DarkMetalFrameDE", segs=6, cap_top=True, cap_bottom=True)
        scene.mesh.add_cylinder_world(h_cx, h_cy, h_cz + 0.42, h_cz + 0.48, 0.21, "DarkMetalFrameDE", segs=6, cap_top=True, cap_bottom=True)
        scene.mesh.add_cylinder_world(h_cx, h_cy, h_cz + 0.48, h_cz + 0.72, 0.06, "DarkMetalFrameDE", segs=6, cap_top=True)
        # Cap finial ball
        scene.mesh.add_cylinder_world(h_cx, h_cy, h_cz + 0.72, h_cz + 0.84, 0.045, "DarkMetalFrameDE", segs=6, cap_top=True)

    # E) Carved Sandstone Memorial Bench / Plinth beside East churchyard
    bx_b, bz_b, byaw = 7661.5, -6972.2, 65.0
    if (not scene.fsb.has_asphalt(bx_b, bz_b)) and not in_c(bx_b, bz_b):
        gyb = scene.ground_y(bx_b, bz_b)
        rb = math.radians(byaw)
        cb, sb = math.cos(rb), math.sin(rb)

        def bp_b(u, v, dy):
            return (bx_b + u * cb - v * sb, gyb + dy, bz_b + u * sb + v * cb)

        def emit_bquad(q4, mat, uv_s=0.85, up=False):
            lq = [scene.to_local(*q) for q in q4]
            scene.mesh.add_quad_auto_uv(lq[0], lq[1], lq[2], lq[3], mat, uv_scale=uv_s, force_up=up)

        # Two carved sandstone corbel monolith legs (depth -0.25..+0.35, width 0.34)
        for u_leg in (-0.62, 0.62):
            # top, front, back, sides
            emit_bquad([bp_b(u_leg - 0.17, -0.06, 0.64), bp_b(u_leg + 0.17, -0.06, 0.64),
                        bp_b(u_leg + 0.17, 0.32, 0.64), bp_b(u_leg - 0.17, 0.32, 0.64)], "KonigStoneTrimDE", up=True)
            emit_bquad([bp_b(u_leg - 0.17, -0.10, 0.64), bp_b(u_leg + 0.17, -0.10, 0.64),
                        bp_b(u_leg + 0.17, -0.10, 0.72), bp_b(u_leg - 0.17, -0.10, 0.72)], "KonigStoneTrimDE")
            emit_bquad([bp_b(u_leg - 0.17, 0.36, 0.64), bp_b(u_leg + 0.17, 0.36, 0.64),
                        bp_b(u_leg + 0.17, 0.36, 0.72), bp_b(u_leg - 0.17, 0.36, 0.72)], "KonigStoneTrimDE")
            emit_bquad([bp_b(u_leg - 0.17, -0.10, 0.64), bp_b(u_leg - 0.17, 0.36, 0.64),
                        bp_b(u_leg - 0.17, 0.36, 0.72), bp_b(u_leg - 0.17, -0.10, 0.72)], "stone_wall_de")
            emit_bquad([bp_b(u_leg + 0.17, -0.10, 0.64), bp_b(u_leg + 0.17, 0.36, 0.64),
                        bp_b(u_leg + 0.17, 0.36, 0.72), bp_b(u_leg + 0.17, -0.10, 0.72)], "stone_wall_de")
            # Recessed dark shadow reveal under seat slab
            emit_bquad([bp_b(u_leg - 0.12, -0.04, 0.60), bp_b(u_leg + 0.12, -0.04, 0.60),
                        bp_b(u_leg + 0.12, -0.04, 0.66), bp_b(u_leg - 0.12, -0.04, 0.66)], "GraveSlabDarkDE")
        # Chamfered carved sandstone seat slab (1.72m x 0.54m x 0.13m at +0.72..0.85)
        emit_bquad([bp_b(-0.86, -0.14, 0.85), bp_b(0.86, -0.14, 0.85),
                    bp_b(0.88, 0.40, 0.85), bp_b(-0.88, 0.40, 0.85)], "KonigStoneTrimDE", up=True)
        emit_bquad([bp_b(-0.86, -0.14, 0.72), bp_b(0.86, -0.14, 0.72),
                    bp_b(0.86, -0.14, 0.85), bp_b(-0.86, -0.14, 0.85)], "KonigStoneTrimDE")
        emit_bquad([bp_b(-0.86, 0.40, 0.72), bp_b(0.86, 0.40, 0.72),
                    bp_b(0.86, 0.40, 0.85), bp_b(-0.86, 0.40, 0.85)], "KonigStoneTrimDE")
        emit_bquad([bp_b(-0.86, -0.14, 0.72), bp_b(-0.86, 0.40, 0.72),
                    bp_b(-0.86, 0.40, 0.85), bp_b(-0.86, -0.14, 0.85)], "KonigStoneTrimDE")
        emit_bquad([bp_b(0.86, -0.14, 0.72), bp_b(0.86, 0.40, 0.72),
                    bp_b(0.86, 0.40, 0.85), bp_b(0.86, -0.14, 0.85)], "KonigStoneTrimDE")
        # Memorial back plinth stele with recessed dark bronze plaque & carved cap
        for mat_s, v0, v1, y0_, y1_ in (("stone_wall_de", 0.34, 0.58, 0.0, 1.12),):
            emit_bquad([bp_b(-0.74, v0, y0_), bp_b(0.74, v0, y0_), bp_b(0.74, v0, y1_), bp_b(-0.74, v0, y1_)], mat_s)
            emit_bquad([bp_b(-0.74, v1, y0_), bp_b(0.74, v1, y0_), bp_b(0.74, v1, y1_), bp_b(-0.74, v1, y1_)], mat_s)
            emit_bquad([bp_b(-0.74, v0, y0_), bp_b(-0.74, v1, y0_), bp_b(-0.74, v1, y1_), bp_b(-0.74, v0, y1_)], mat_s)
            emit_bquad([bp_b(0.74, v0, y0_), bp_b(0.74, v1, y0_), bp_b(0.74, v1, y1_), bp_b(0.74, v0, y1_)], mat_s)
        emit_bquad([bp_b(-0.84, 0.30, 1.12), bp_b(0.84, 0.30, 1.12), bp_b(0.84, 0.62, 1.12), bp_b(-0.84, 0.62, 1.12)],
                   "KonigStoneTrimDE", up=True)
        # Recessed dark commemorative plaque panel on front face
        emit_bquad([bp_b(-0.50, 0.335, 0.90), bp_b(0.50, 0.335, 0.90), bp_b(0.50, 0.335, 1.06), bp_b(-0.50, 0.335, 1.06)],
                   "BellBronzeDE")
        # Buried footing pad
        add_world_box(scene, bx_b - 0.85, gyb - 0.35, bz_b - 0.55, bx_b + 0.85, gyb + 0.04, bz_b + 0.55, "plinth_dark_de")

    # F) East churchyard parking bay: painted stall lines + wheel stops + 3 flush-seated parked cars
    for li, lx in enumerate((7659.1, 7662.3, 7665.5, 7668.7)):
        pts_l = [(lx, -6960.2), (lx - 0.6, -6969.8)]
        for k in range(4):
            t0, t1 = k / 4.0, (k + 1) / 4.0
            ax_ = pts_l[0][0] + (pts_l[1][0] - pts_l[0][0]) * t0
            az_ = pts_l[0][1] + (pts_l[1][1] - pts_l[0][1]) * t0
            bx_ = pts_l[0][0] + (pts_l[1][0] - pts_l[0][0]) * t1
            bz_ = pts_l[0][1] + (pts_l[1][1] - pts_l[0][1]) * t1
            if scene.fsb.has_asphalt(ax_, az_) or in_c(ax_, az_) or scene.fsb.has_asphalt(bx_, bz_) or in_c(bx_, bz_):
                continue
            ya_ = scene.ground_y(ax_, az_) + 0.06
            yb_ = scene.ground_y(bx_, bz_) + 0.06
            add_beam_world(scene, (ax_, ya_, az_), (bx_, yb_, bz_), half_w=0.065, mat="ParkLineWhiteDE", half_h=0.012)

    add_parked_car(scene, 7660.8, -6967.2, yaw_deg=82.0, paint_mat="CarPaintSilverDE", kind="hatch")
    add_parked_car(scene, 7664.0, -6965.0, yaw_deg=82.0, paint_mat="CarPaintNavyDE", kind="sedan")
    add_parked_car(scene, 7667.0, -6962.8, yaw_deg=82.0, paint_mat="CarPaintWhiteDE", kind="suv")
    add_wheel_stop(scene, 7660.3, -6970.6, along_x=True)
    add_wheel_stop(scene, 7663.4, -6968.5, along_x=True)
    add_wheel_stop(scene, 7666.4, -6966.3, along_x=True)


def add_kirche_north_terrace(scene):
    """Cycle 6 (Block 4 hafen_sued_ufer): Historic dark basalt cobblestone churchyard
    north/NW terrace (x 7611..7665, z -6999..-6975.2) replacing the bright-green FSB
    lawn visible in foreground of sv_commons_07 & sv_commons_08, with weathered light
    sandstone retaining curb wall on the north edge (buried skirts, 0 GM_ASPHALT)."""
    _ch_fp = [(7626.5, -6973.5), (7654.3, -6970.0), (7651.9, -6950.1), (7624.1, -6953.6)]
    # Simple axis-aligned exclusions for neighboring blocks north/east of churchyard terrace
    _north_bboxes = [
        (7641.0, 7756.0, -7054.0, -6996.0),  # way/197664540 & 541 blocks
    ]

    def in_excluded(px, pz):
        if pt_in_poly_xz(px, pz, _ch_fp):
            return True
        for (bx0, bx1, bz0, bz1) in _north_bboxes:
            if bx0 <= px <= bx1 and bz0 <= pz <= bz1:
                return True
        return pt_in_built_fp(px, pz, pad=0.12)

    def pave_patch_n(x0, x1, z0, z1, step=1.55, min_y=136.72, max_drop=1.12):
        nx_t = int(math.ceil((x1 - x0) / step))
        nz_t = int(math.ceil((z1 - z0) / step))
        placed = 0
        for ix in range(nx_t):
            for iz in range(nz_t):
                xa = x0 + ix * step
                xb = min(x1, xa + step)
                za = z0 + iz * step
                zb = min(z1, za + step)
                if (xb - xa) < 0.78 or (zb - za) < 0.78:
                    continue
                cs_pt = [(xa, za), (xb, za), (xb, zb), (xa, zb)]
                xm, zm = 0.5 * (xa + xb), 0.5 * (za + zb)
                ok = True
                for qx, qz in cs_pt + [(xm, zm)]:
                    if scene.fsb.has_asphalt(qx, qz) or scene.ground_y(qx, qz) < min_y or in_excluded(qx, qz):
                        ok = False
                        break
                if not ok:
                    continue
                for ox, oz in ((0.18, 0.0), (-0.18, 0.0), (0.0, 0.18), (0.0, -0.18)):
                    if scene.fsb.has_asphalt(xm + ox, zm + oz) or in_excluded(xm + ox, zm + oz):
                        ok = False
                        break
                if not ok:
                    continue
                ys_g = [scene.ground_y(q[0], q[1]) for q in cs_pt]
                if max(ys_g) - min(ys_g) > max_drop:
                    continue
                ys = [y + 0.048 for y in ys_g]
                lpts = [scene.to_local(cs_pt[i][0], ys[i], cs_pt[i][1]) for i in range(4)]
                scene.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], "basalt_cobble",
                                            uv_scale=0.55, force_up=True)
                # buried outer skirts on south/north edges (local Z = elevation)
                if iz == nz_t - 1:
                    la, lb = lpts[2], lpts[3]
                    scene.mesh.add_quad_auto_uv((la[0], la[1], la[2] - 0.45), (lb[0], lb[1], lb[2] - 0.45),
                                                lb, la, "plinth_dark_de", uv_scale=1.0)
                if iz == 0:
                    la, lb = lpts[0], lpts[1]
                    scene.mesh.add_quad_auto_uv((la[0], la[1], la[2] - 0.45), (lb[0], lb[1], lb[2] - 0.45),
                                                lb, la, "plinth_dark_de", uv_scale=1.0)
                placed += 1
        return placed

    # Main north & NW churchyard terrace (covers foreground of sv_commons_07 & sv_commons_08)
    # Two-tier step (coarse 1.6 + fine 1.18 border) closes diagonal asphalt & slope gaps cleanly!
    pave_patch_n(7608.5, 7666.0, -7003.4, -6974.8, step=1.65, min_y=136.68, max_drop=1.18)
    pave_patch_n(7610.5, 7664.0, -6999.5, -6974.8, step=1.18, min_y=136.68, max_drop=1.18)
    # Densified inner rim right against church north wall (gy >= 137.45)
    pave_patch_n(7622.0, 7656.0, -6977.5, -6974.8, step=1.35, min_y=137.45, max_drop=1.15)

    # Low weathered sandstone retaining curb wall along the northern terrace boundary (z ~ -6998..-6980)
    # x 7638..7660 along the slope above the low pocket, strictly on clear land
    slope_curb = [(7637.5, -6989.0), (7641.5, -6986.5), (7645.5, -6983.5), (7649.5, -6980.8),
                  (7654.0, -6978.8), (7659.0, -6977.8)]
    clean_c = [(x, z) for (x, z) in slope_curb
               if (not scene.fsb.has_asphalt(x, z)) and (not in_excluded(x, z))]
    cwh = 0.48
    ct = 0.20
    for i in range(len(clean_c) - 1):
        ax, az = clean_c[i]; bx, bz = clean_c[i + 1]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 0.8:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        c00 = (ax - nx * ct, az - nz * ct); c01 = (ax + nx * ct, az + nz * ct)
        c10 = (bx - nx * ct, bz - nz * ct); c11 = (bx + nx * ct, bz + nz * ct)
        mid = (0.5 * (ax + bx), 0.5 * (az + bz))
        if any(scene.fsb.has_asphalt(q[0], q[1]) or in_excluded(q[0], q[1]) for q in (c00, c01, c10, c11)):
            continue
        gy = scene.ground_y(mid[0], mid[1])
        y_top = gy + cwh
        y_bot = gy - 0.9
        la = scene.to_local(c00[0], y_top + 0.06, c00[1])
        lb = scene.to_local(c10[0], y_top + 0.06, c10[1])
        lc = scene.to_local(c11[0], y_top + 0.06, c11[1])
        ld = scene.to_local(c01[0], y_top + 0.06, c01[1])
        scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "KonigStoneTrimDE", uv_scale=0.9, force_up=True)
        mt = scene.to_local(c00[0], y_top - 0.02, c00[1]); mt2 = scene.to_local(c10[0], y_top - 0.02, c10[1])
        mt3 = scene.to_local(c11[0], y_top - 0.02, c11[1]); mt4 = scene.to_local(c01[0], y_top - 0.02, c01[1])
        scene.mesh.add_quad_auto_uv(scene.to_local(c00[0], y_bot, c00[1]), scene.to_local(c10[0], y_bot, c10[1]),
                                    mt2, mt, "stone_wall_de", uv_scale=0.85)
        scene.mesh.add_quad_auto_uv(scene.to_local(c01[0], y_bot, c01[1]), scene.to_local(c11[0], y_bot, c11[1]),
                                    mt3, mt4, "stone_wall_de", uv_scale=0.85)


def add_unterneustadt_kirche(scene, bld):
    """Bespoke Cycle-5 Unterneustaedter Kirche (1952-53, Werner Hasper) 1:1 fidelity:
    - Warm weathered grey-beige sandstone ashlar block walls ('stone_wall_de' + 'brick_sand_church_de')
      with stepped sandstone plinth, water-table stringcourse & shadow-eave cornice (NO red brick!)
    - DOP20-aligned E-W nave oriented rectangle 28.0m x 20.0m (yaw +7.1 deg) centered (7639.2,-6961.8)
    - Steep dark slate gable roof ('roof_slate_de', ridge +6.0m) with weathered sandstone verge coping
      along both gable rakes, stone apex crosses, and copper/slate ridge cresting
    - Signature open slate-clad timber ridge bell-turret (Dachreiter) rising +7.6m above ridge:
      timber corner posts, louvered belfry windows, visible dark bronze bell silhouette, steep slate
      pyramidal spirelet, metal orb & weather-cross finial
    - CRITICAL WINDOW FIX: high-set rectangular sandstone-framed clerestory windows beneath the eaves
      with 4-sided stone jambs/sill/lintel (NO solid slab quad covering glass!) + crisp recessed
      THA7WindowAtlasDE glazing at d=0.065 behind thin sandstone mullions/transoms at d=0.105,
      plus lower rectangular windows and an authentic arched side portal doorway with oak doors & steps
    - Churchyard dark basalt cobblestone paving apron replacing bare green lawn, curved low
      weathered sandstone retaining wall with entry gap, historic stone grave slabs along the base."""
    # DOP20-aligned E-W nave rect (verified footprint_clear at pad=0.90):
    # NW=(7626.5,-6973.5), NE=(7654.3,-6970.0), SE=(7651.9,-6950.1), SW=(7624.1,-6953.6)
    fp = [(7626.5, -6973.5), (7654.3, -6970.0), (7651.9, -6950.1), (7624.1, -6953.6)]
    n = len(fp)
    rcx = sum(p[0] for p in fp) / n
    rcz = sum(p[1] for p in fp) / n
    wall_mat = "stone_wall_de"
    wall_alt_mat = "stone_wall_de"
    slate_mat = "roof_slate_de"
    trim_mat = "KonigStoneTrimDE"
    sand_light = "KircheSandstoneLightDE"
    sand_warm = "GraveSlabStoneDE"
    sand_dark = "GraveSlabDarkDE"

    bh = scene.add_building(
        fp, floors=2, floor_h=4.35, roof="flat",
        roof_mat=slate_mat, wall_mat=wall_mat,
        plinth_h=1.25, mask=False, collider=True,
        name="unterneustadt_kirche_nave",
    )
    bh.flush_faces()
    eave_y = bh.eave_y
    eave_top = eave_y + 0.50

    south_edge = 2
    east_gable = 1
    west_gable = 3
    portal_edge = south_edge
    for ei in range(bh.n_edges):
        fr_p = bh.faces[str(ei)]
        if abs(fr_p["nz"] - 0.99) < 0.25 and fr_p["L"] > 22.0:
            portal_edge = ei
            break

    # 1) Sandstone plinth, stringcourse, eave cornice, stronger raking buttresses & windows on all 4 edges
    for ei in range(bh.n_edges):
        fr = bh.faces[str(ei)]
        L = fr["L"]
        is_long = (L > 23.0)
        is_gable = (ei == east_gable)
        is_wgable = (ei == west_gable)
        # Stepped dark weathered sandstone plinth course with deep shadow reveal
        emit_facade_quad(scene, fr, 0.0, L, bh.plinth_top_y - 0.18, bh.plinth_top_y + 0.08, 0.13, sand_dark)
        emit_facade_quad(scene, fr, 0.0, L, bh.plinth_top_y + 0.08, bh.plinth_top_y + 0.24, 0.17, trim_mat)
        # Mid water-table sandstone stringcourse + dark undercut shadow line
        emit_facade_quad(scene, fr, 0.0, L, bh.plinth_top_y + 2.02, bh.plinth_top_y + 2.14, 0.14, sand_dark)
        emit_facade_quad(scene, fr, 0.0, L, bh.plinth_top_y + 2.14, bh.plinth_top_y + 2.32, 0.14, trim_mat)
        # Eave projecting cornice & deep shadow reveal under roof eave
        emit_facade_quad(scene, fr, 0.0, L, eave_y - 0.56, eave_y - 0.34, 0.16, sand_dark)
        emit_facade_quad(scene, fr, 0.0, L, eave_y - 0.34, eave_y + 0.02, 0.27, trim_mat)

        # Stronger raking sandstone buttress piers on long flanks & gable corners with dark shadow flanks
        if is_long:
            for ub in (1.0, L * 0.30, L * 0.62, L - 1.0):
                if face_span_clear(scene, fr, ub - 0.48, ub + 0.48, 0.62):
                    # dark cast-shadow side strip on east/right edge of buttress for crisp relief
                    emit_facade_quad(scene, fr, ub + 0.42, ub + 0.52, bh.plinth_top_y, eave_y - 0.34, 0.10, sand_dark)
                    # projecting buttress shaft
                    emit_facade_quad(scene, fr, ub - 0.42, ub + 0.42, bh.plinth_top_y, eave_y - 0.42, 0.38, wall_alt_mat)
                    # stepped sloped/pier cap & water-table collar
                    emit_facade_quad(scene, fr, ub - 0.50, ub + 0.50, eave_y - 0.62, eave_y - 0.40, 0.46, trim_mat)
                    emit_facade_quad(scene, fr, ub - 0.48, ub + 0.48, bh.plinth_top_y + 1.98, bh.plinth_top_y + 2.20, 0.45, trim_mat)
                    emit_facade_quad(scene, fr, ub - 0.46, ub + 0.46, bh.plinth_top_y - 0.12, bh.plinth_top_y + 0.14, 0.44, sand_dark)
        elif is_gable or is_wgable:
            for ub in (0.65, L - 0.65):
                if face_span_clear(scene, fr, ub - 0.46, ub + 0.46, 0.60):
                    emit_facade_quad(scene, fr, ub - 0.40, ub + 0.40, bh.plinth_top_y, eave_y - 0.42, 0.36, wall_alt_mat)
                    emit_facade_quad(scene, fr, ub - 0.48, ub + 0.48, eave_y - 0.62, eave_y - 0.40, 0.44, trim_mat)
                    emit_facade_quad(scene, fr, ub - 0.44, ub + 0.44, bh.plinth_top_y - 0.12, bh.plinth_top_y + 0.14, 0.40, sand_dark)

        # High-set rectangular sandstone-framed clerestory windows with deep embrasure shadows
        u_off = 1.85 if is_long else 1.35
        usable = L - 2.0 * u_off
        nb = 4 if is_long else 3
        ww = min(1.28, usable / nb * 0.55)
        wh = 2.35 if is_long else 2.15
        wy_cl = eave_y - 0.74 - wh
        for k in range(nb):
            uc = u_off + usable * (k + 0.5) / nb
            if is_long and ei == portal_edge and k == 1:
                continue
            # Deep embrasure shadow frame behind and around glass (d=0.060, dark backing only outside opening)
            emit_facade_quad(scene, fr, uc - ww * 0.62, uc + ww * 0.62, wy_cl - 0.14, wy_cl + wh + 0.14, 0.060, sand_dark)
            # Recessed dark THA7 glazing pane at d=0.078
            emit_facade_quad(scene, fr, uc - ww * 0.50, uc + ww * 0.50, wy_cl, wy_cl + wh, 0.078,
                             "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
            # 4-sided projecting sandstone surround frame bars at d=0.155 (leaves glass opening 100% open!)
            bar_w = 0.19
            uL = uc - ww * 0.50 - bar_w
            uR = uc + ww * 0.50 + bar_w
            yB = wy_cl
            yT = wy_cl + wh
            emit_facade_quad(scene, fr, uL, uc - ww * 0.50, yB, yT + bar_w, 0.155, sand_light)
            emit_facade_quad(scene, fr, uc + ww * 0.50, uR, yB, yT + bar_w, 0.155, sand_light)
            emit_facade_quad(scene, fr, uc - ww * 0.50, uc + ww * 0.50, yT, yT + bar_w, 0.155, sand_light)
            emit_facade_quad(scene, fr, uL - 0.12, uR + 0.12, yT + bar_w, yT + bar_w + 0.14, 0.205, trim_mat)
            emit_facade_quad(scene, fr, uL - 0.10, uR + 0.10, yT + bar_w - 0.04, yT + bar_w + 0.02, 0.175, sand_dark)
            emit_facade_quad(scene, fr, uL - 0.10, uR + 0.10, yB - 0.15, yB, 0.220, trim_mat)
            # Thin sandstone center mullion + 2 transoms at d=0.112
            emit_facade_quad(scene, fr, uc - 0.046, uc + 0.046, yB, yT, 0.112, sand_light)
            for ty_f in (0.34, 0.68):
                ty_ = yB + wh * ty_f
                emit_facade_quad(scene, fr, uc - ww * 0.50, uc + ww * 0.50, ty_ - 0.044, ty_ + 0.044, 0.108, sand_light)

        # Lower-level rectangular windows: LARGER on flanks with deep embrasure surrounds
        wy_lo = bh.plinth_top_y + 0.54
        wh_lo = 1.16 if is_long else 2.05
        nb_lo = 3 if is_long else 1
        ww_lo = min(1.14, usable / max(3, nb_lo * 2) * 0.98) if is_long else 1.48
        if is_long:
            for k in range(nb_lo):
                uc = u_off + usable * (k + 0.5) / nb_lo
                if ei == portal_edge and k == 1:
                    continue
                # Deep embrasure dark reveal behind surround
                emit_facade_quad(scene, fr, uc - ww_lo * 0.64, uc + ww_lo * 0.64, wy_lo - 0.16, wy_lo + wh_lo + 0.18, 0.060, sand_dark)
                # Recessed dark THA7 glazing
                emit_facade_quad(scene, fr, uc - ww_lo * 0.50, uc + ww_lo * 0.50, wy_lo, wy_lo + wh_lo, 0.078,
                                 "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
                bw = 0.18
                emit_facade_quad(scene, fr, uc - ww_lo * 0.5 - bw, uc - ww_lo * 0.5, wy_lo, wy_lo + wh_lo + bw, 0.150, sand_light)
                emit_facade_quad(scene, fr, uc + ww_lo * 0.5, uc + ww_lo * 0.5 + bw, wy_lo, wy_lo + wh_lo + bw, 0.150, sand_light)
                emit_facade_quad(scene, fr, uc - ww_lo * 0.5, uc + ww_lo * 0.5, wy_lo + wh_lo, wy_lo + wh_lo + bw, 0.150, sand_light)
                emit_facade_quad(scene, fr, uc - ww_lo * 0.5 - 0.12, uc + ww_lo * 0.5 + 0.12, wy_lo + wh_lo + bw, wy_lo + wh_lo + bw + 0.13, 0.200, trim_mat)
                emit_facade_quad(scene, fr, uc - ww_lo * 0.5 - 0.10, uc + ww_lo * 0.5 + 0.10, wy_lo - 0.14, wy_lo, 0.210, trim_mat)
                emit_facade_quad(scene, fr, uc - 0.042, uc + 0.042, wy_lo, wy_lo + wh_lo, 0.108, sand_light)
                ty_m = wy_lo + wh_lo * 0.50
                emit_facade_quad(scene, fr, uc - ww_lo * 0.50, uc + ww_lo * 0.50, ty_m - 0.04, ty_m + 0.04, 0.104, sand_light)
        elif is_gable or is_wgable:
            uc = L * 0.50
            # For West gable, reserve lower bay for carved sandstone entrance portal & oak doors;
            # place a tall upper West gable lancet window above the portal instead!
            if is_wgable:
                y0g = bh.plinth_top_y + 4.15
                y1g = min(eave_y - 0.45, y0g + 2.65)
                y0w = bh.plinth_top_y
            else:
                y0g = wy_lo + 0.20
                y1g = y0g + wh_lo + 0.45
                y0w = bh.plinth_top_y
            # Deep embrasure backing around tall gable window
            emit_facade_quad(scene, fr, uc - ww_lo * (0.58 if is_wgable else 0.66),
                             uc + ww_lo * (0.58 if is_wgable else 0.66), y0g - 0.16, y1g + 0.20, 0.062, sand_dark)
            wwg = ww_lo * (0.82 if is_wgable else 1.0)
            emit_facade_quad(scene, fr, uc - wwg * 0.50, uc + wwg * 0.50, y0g, y1g, 0.080,
                             "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
            bw = 0.20
            emit_facade_quad(scene, fr, uc - wwg * 0.5 - bw, uc - wwg * 0.5, y0g, y1g + bw, 0.155, sand_light)
            emit_facade_quad(scene, fr, uc + wwg * 0.5, uc + wwg * 0.5 + bw, y0g, y1g + bw, 0.155, sand_light)
            emit_facade_quad(scene, fr, uc - wwg * 0.5, uc + wwg * 0.5, y1g, y1g + bw, 0.155, sand_light)
            emit_facade_quad(scene, fr, uc - wwg * 0.5 - 0.14, uc + wwg * 0.5 + 0.14, y1g + bw, y1g + bw + 0.14, 0.205, trim_mat)
            emit_facade_quad(scene, fr, uc - wwg * 0.5 - 0.12, uc + wwg * 0.5 + 0.12, y0g - 0.15, y0g, 0.215, trim_mat)
            emit_facade_quad(scene, fr, uc - 0.046, uc + 0.046, y0g, y1g, 0.112, sand_light)
            for ty_f in (0.36, 0.70):
                ty_ = y0g + (y1g - y0g) * ty_f
                emit_facade_quad(scene, fr, uc - wwg * 0.50, uc + wwg * 0.50, ty_ - 0.042, ty_ + 0.042, 0.108, sand_light)

            # WEST GABLE PORTAL / WINDOW INSET (Carved sandstone entrance portal + recessed oak double doors)
            if is_wgable:
                y0w = bh.plinth_top_y
                # Projecting sandstone portal jambs + stepped lintel hood
                for sgn in (-1.0, 1.0):
                    u_jw = uc + sgn * 1.05
                    emit_facade_quad(scene, fr, u_jw - 0.30, u_jw + 0.30, y0w - 0.16, y0w + 2.95, 0.28, trim_mat)
                    emit_facade_quad(scene, fr, u_jw - 0.38, u_jw + 0.38, y0w - 0.16, y0w + 0.40, 0.36, sand_dark)
                # Dark portal recess & double oak doors inset
                emit_facade_quad(scene, fr, uc - 0.78, uc + 0.78, y0w - 0.10, y0w + 2.75, 0.060, "KirchePortalRecessDE")
                emit_facade_quad(scene, fr, uc - 0.72, uc - 0.04, y0w + 0.04, y0w + 2.35, 0.085, "KircheDoorOakDE")
                emit_facade_quad(scene, fr, uc + 0.04, uc + 0.72, y0w + 0.04, y0w + 2.35, 0.085, "KircheDoorOakDE")
                emit_facade_quad(scene, fr, uc - 0.05, uc + 0.05, y0w + 0.04, y0w + 2.38, 0.140, trim_mat)
                # Iron strap hinges & bronze handles
                for du in (-0.38, 0.38):
                    for hy in (0.55, 1.25, 1.95):
                        emit_facade_quad(scene, fr, uc + du - 0.26, uc + du + 0.26, y0w + hy, y0w + hy + 0.065, 0.130, "DarkMetalFrameDE")
                # Projecting stepped sandstone lintel & hood mould over West portal
                emit_facade_quad(scene, fr, uc - 1.42, uc + 1.42, y0w + 2.95, y0w + 3.18, 0.34, trim_mat)
                emit_facade_quad(scene, fr, uc - 1.18, uc + 1.18, y0w + 3.18, y0w + 3.46, 0.26, sand_light)
                emit_facade_quad(scene, fr, uc - 0.78, uc + 0.78, y0w + 3.46, y0w + 3.68, 0.20, trim_mat)
                # 3 projecting stone entrance steps
                for stp in range(3):
                    d1 = 0.48 + 0.28 * stp
                    sy0 = y0w - 0.25 * (stp + 1)
                    emit_facade_quad(scene, fr, uc - 1.30 - 0.14 * stp, uc + 1.30 + 0.14 * stp, sy0, sy0 + 0.12, d1, sand_dark)

    # 2) Authentic Arched Side Portal Doorway on portal_edge (South flank)
    if portal_edge is not None:
        fr_p = bh.faces[str(portal_edge)]
        Lp = fr_p["L"]
        uc = Lp * 0.50
        y0 = bh.plinth_top_y
        # Projecting sandstone portal surround piers + stepped arch surround
        emit_facade_quad(scene, fr_p, uc - 1.48, uc + 1.48, y0 + 2.35, y0 + 3.15, 0.16, sand_light)
        emit_facade_quad(scene, fr_p, uc - 1.05, uc + 1.05, y0 + 3.15, y0 + 3.85, 0.19, sand_light)
        emit_facade_quad(scene, fr_p, uc - 0.56, uc + 0.56, y0 + 3.85, y0 + 4.38, 0.22, sand_light)
        # Dark portal recess backing (never occluding door)
        emit_facade_quad(scene, fr_p, uc - 1.05, uc + 1.05, y0 - 0.15, y0 + 3.25, 0.055, "KirchePortalRecessDE")
        # Flanking stone piers (4-sided surrounds leaving doorway open)
        for sgn in (-1.0, 1.0):
            u_j = uc + sgn * 1.22
            emit_facade_quad(scene, fr_p, u_j - 0.34, u_j + 0.34, y0 - 0.20, y0 + 3.25, 0.24, trim_mat)
            emit_facade_quad(scene, fr_p, u_j - 0.42, u_j + 0.42, y0 - 0.20, y0 + 0.46, 0.32, sand_dark)
            emit_facade_quad(scene, fr_p, u_j - 0.30, u_j + 0.30, y0 + 3.25, y0 + 3.55, 0.20, trim_mat)
        # Recessed double oak doors with stone center mullion & iron hinges at d=0.08
        emit_facade_quad(scene, fr_p, uc - 0.86, uc - 0.04, y0 + 0.04, y0 + 2.46, 0.080, "KircheDoorOakDE")
        emit_facade_quad(scene, fr_p, uc + 0.04, uc + 0.86, y0 + 0.04, y0 + 2.46, 0.080, "KircheDoorOakDE")
        emit_facade_quad(scene, fr_p, uc - 0.055, uc + 0.055, y0 + 0.04, y0 + 2.48, 0.135, trim_mat)
        for du in (-0.45, 0.45):
            for hy in (0.55, 1.25, 1.95):
                emit_facade_quad(scene, fr_p, uc + du - 0.32, uc + du + 0.32, y0 + hy, y0 + hy + 0.07, 0.125, "DarkMetalFrameDE")
        # Tympanum dark stone inset + carved stone rosette boss
        emit_facade_quad(scene, fr_p, uc - 0.82, uc + 0.82, y0 + 2.58, y0 + 2.92, 0.095, "KirchePortalRecessDE")
        emit_facade_quad(scene, fr_p, uc - 0.54, uc + 0.54, y0 + 2.92, y0 + 3.22, 0.105, "KirchePortalRecessDE")
        emit_facade_quad(scene, fr_p, uc - 0.28, uc + 0.28, y0 + 2.74, y0 + 3.04, 0.13, sand_light)
        # Portal gable hood-mould & finial cross
        emit_facade_quad(scene, fr_p, uc - 1.65, uc + 1.65, y0 + 4.38, y0 + 4.62, 0.24, trim_mat)
        emit_facade_quad(scene, fr_p, uc - 0.04, uc + 0.04, y0 + 4.62, y0 + 5.25, 0.25, "DarkMetalFrameDE")
        emit_facade_quad(scene, fr_p, uc - 0.22, uc + 0.22, y0 + 4.92, y0 + 5.00, 0.25, "DarkMetalFrameDE")
        # 3 sandstone entrance steps projecting outward
        for stp in range(3):
            d1 = 0.52 + 0.30 * stp
            sy0 = y0 - 0.26 * (stp + 1)
            emit_facade_quad(scene, fr_p, uc - 1.38 - 0.16 * stp, uc + 1.38 + 0.16 * stp, sy0, sy0 + 0.13, d1, sand_dark)

    # 3) Steep Dark Slate Gable Roof (ridge runs E-W along length 28m)
    corners, metrics = kbk.oriented_rect_from_poly(fp)
    # corners are a rectangle; find long edges (28m) = E-W; short edges (20m) = E-W gable ends
    c_in = [(rcx + (p[0] - rcx) * 0.985, rcz + (p[1] - rcz) * 0.985) for p in corners]
    e01 = math.hypot(c_in[1][0] - c_in[0][0], c_in[1][1] - c_in[0][1])
    e12 = math.hypot(c_in[2][0] - c_in[1][0], c_in[2][1] - c_in[1][1])
    if e01 >= e12:
        # long edges are c0->c1 and c3->c2; ridge runs between midpoint(c0,c3) and midpoint(c1,c2)
        a0, a1, b0, b1 = c_in[0], c_in[1], c_in[3], c_in[2]
        g0_pair, g1_pair = (c_in[0], c_in[3]), (c_in[1], c_in[2])
    else:
        a0, a1, b0, b1 = c_in[1], c_in[2], c_in[0], c_in[3]
        g0_pair, g1_pair = (c_in[1], c_in[0]), (c_in[2], c_in[3])
    mx_a = 0.5 * (a0[0] + b0[0]); mz_a = 0.5 * (a0[1] + b0[1])
    mx_b = 0.5 * (a1[0] + b1[0]); mz_b = 0.5 * (a1[1] + b1[1])
    ridge_h = 6.15
    ry = eave_top + ridge_h
    r0 = (mx_a, ry, mz_a)
    r1 = (mx_b, ry, mz_b)

    def roof_quad(w0, w1, w2, w3, n_hint):
        l0, l1, l2, l3 = [scene.to_local(*p) for p in (w0, w1, w2, w3)]
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l3[0] - l0[0], l3[1] - l0[1], l3[2] - l0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        en = (n_hint[0], -n_hint[2], n_hint[1])
        if nx * en[0] + ny * en[1] + nz * en[2] >= 0.0:
            scene.mesh.add_quad_auto_uv(l0, l1, l2, l3, slate_mat, uv_scale=0.75)
        else:
            scene.mesh.add_quad_auto_uv(l0, l3, l2, l1, slate_mat, uv_scale=0.75)

    # Roof slope normals
    nx_a = -(a1[1] - a0[1]); nz_a = (a1[0] - a0[0])
    nl_a = math.hypot(nx_a, nz_a) or 1.0
    nx_a, nz_a = nx_a / nl_a, nz_a / nl_a
    if (0.5 * (a0[0] + a1[0]) - rcx) * nx_a + (0.5 * (a0[1] + a1[1]) - rcz) * nz_a < 0:
        nx_a, nz_a = -nx_a, -nz_a
    roof_quad((a0[0], eave_top, a0[1]), (a1[0], eave_top, a1[1]), r1, r0, (nx_a, 0.85, nz_a))
    roof_quad((b0[0], eave_top, b0[1]), (b1[0], eave_top, b1[1]), r1, r0, (-nx_a, 0.85, -nz_a))

    # Sandstone gable triangles (weathered ashlar, NOT red brick!)
    def gable_tri(w0, w1, wr, mat=wall_alt_mat):
        l0, l1, l2 = [scene.to_local(*p) for p in (w0, w1, wr)]
        scene.mesh.add_tri_world(l0, l1, l2, mat)
        scene.mesh.add_tri_world(l1, l0, l2, mat)
    gable_tri((a0[0], eave_top, a0[1]), (b0[0], eave_top, b0[1]), r0)
    gable_tri((a1[0], eave_top, a1[1]), (b1[0], eave_top, b1[1]), r1)

    # Sandstone verge coping boards along both sloped gable rakes + gable ornamental windows/crosses
    for (gp0, gp1, gr) in ((a0, b0, r0), (a1, b1, r1)):
        g_mid = (0.5 * (gp0[0] + gp1[0]), 0.5 * (gp0[1] + gp1[1]))
        gnx, gnz = g_mid[0] - rcx, g_mid[1] - rcz
        gnl = math.hypot(gnx, gnz) or 1.0
        gnx, gnz = gnx / gnl, gnz / gnl
        gtx, gtz = -gnz, gnx
        # Verge coping beam along each roof rake edge
        for side_p in (gp0, gp1):
            p_eave = (side_p[0], eave_top + 0.08, side_p[1])
            p_ridge = (gr[0], ry + 0.08, gr[2])
            add_beam_world(scene, p_eave, p_ridge, half_w=0.16, mat=trim_mat, half_h=0.14)
        # Small sandstone gable apex cross
        for dz_off, col in ((0.0, sand_light),):
            cx_g = gr[0] + gnx * 0.08
            cz_g = gr[2] + gnz * 0.08
            add_beam_world(scene, (cx_g, ry - 0.10, cz_g), (cx_g, ry + 1.35, cz_g), half_w=0.075, mat=sand_light, half_h=0.075)
            add_beam_world(scene, (cx_g + gtx * 0.48, ry + 0.88, cz_g + gtz * 0.48),
                           (cx_g - gtx * 0.48, ry + 0.88, cz_g - gtz * 0.48), half_w=0.065, mat=sand_light, half_h=0.065)
        # Slender gable lancet/rectangular glazing below apex (dark recessed glass in stone frame)
        g_y = eave_top + ridge_h * 0.28
        fr_g = {"p0": (g_mid[0] - gtx * 2.0, g_mid[1] - gtz * 2.0), "ux": gtx, "uz": gtz,
                "nx": gnx, "nz": gnz, "L": 4.0}
        uc_g = 2.0
        # Deep embrasure shadow surround behind gable lancet
        emit_facade_quad(scene, fr_g, uc_g - 0.74, uc_g + 0.74, g_y - 1.44, g_y + 1.70, 0.060, sand_dark)
        emit_facade_quad(scene, fr_g, uc_g - 0.56, uc_g + 0.56, g_y - 1.25, g_y + 1.45, 0.080,
                         "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
        emit_facade_quad(scene, fr_g, uc_g - 0.76, uc_g - 0.56, g_y - 1.35, g_y + 1.55, 0.150, sand_light)
        emit_facade_quad(scene, fr_g, uc_g + 0.56, uc_g + 0.76, g_y - 1.35, g_y + 1.55, 0.150, sand_light)
        emit_facade_quad(scene, fr_g, uc_g - 0.56, uc_g + 0.56, g_y + 1.45, g_y + 1.62, 0.150, sand_light)
        emit_facade_quad(scene, fr_g, uc_g - 0.86, uc_g + 0.86, g_y + 1.62, g_y + 1.76, 0.195, trim_mat)
        emit_facade_quad(scene, fr_g, uc_g - 0.84, uc_g + 0.84, g_y - 1.46, g_y - 1.30, 0.195, trim_mat)
        emit_facade_quad(scene, fr_g, uc_g - 0.045, uc_g + 0.045, g_y - 1.25, g_y + 1.45, 0.112, sand_light)
        for ty_gf in (0.35, 0.68):
            ty_gg = g_y - 1.25 + 2.70 * ty_gf
            emit_facade_quad(scene, fr_g, uc_g - 0.56, uc_g + 0.56, ty_gg - 0.042, ty_gg + 0.042, 0.108, sand_light)

        # East gable carved sandstone oculus / rose window in upper gable triangle
        if (gp0 == a1 and gp1 == b1) or (gp0 == b1 and gp1 == a1) or (abs(g_mid[0] - 7653.1) < 2.5 and abs(g_mid[1] + 6960.1) < 2.5):
            g_y2 = eave_top + ridge_h * 0.62
            cy_o = g_y2
            u_o = 2.0
            r_out = 1.08
            # Octagonal carved sandstone surround ring + dark recessed oculus glazing + 8 radial stone spokes
            emit_facade_quad(scene, fr_g, u_o - r_out, u_o + r_out, cy_o - r_out, cy_o + r_out, 0.060, sand_dark)
            # Glazing backing octagonal core
            emit_facade_quad(scene, fr_g, u_o - 0.80, u_o + 0.80, cy_o - 0.80, cy_o + 0.80, 0.078,
                             "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
            # Carved circular/octagonal sandstone outer ring segments (8 quads forming faceted ring)
            r_inner = 0.80
            for k8 in range(8):
                aa0 = 2.0 * math.pi * k8 / 8.0
                aa1 = 2.0 * math.pi * (k8 + 1) / 8.0
                # Corner factor for octagon/ring
                c_f = 1.0 / max(0.7071, abs(math.cos(aa0 + 0.3927)) + abs(math.sin(aa0 + 0.3927)) * 0.4142)
                x0, y0 = u_o + r_out * math.cos(aa0), cy_o + r_out * math.sin(aa0)
                x1, y1 = u_o + r_out * math.cos(aa1), cy_o + r_out * math.sin(aa1)
                xi0, yi0 = u_o + r_inner * math.cos(aa0), cy_o + r_inner * math.sin(aa0)
                xi1, yi1 = u_o + r_inner * math.cos(aa1), cy_o + r_inner * math.sin(aa1)
                # Triangle/quad sandstone ring highlight at d=0.155
                emit_facade_quad(scene, fr_g, xi0, x0, min(yi0, y0) - 0.04, max(yi0, y0) + 0.04, 0.150, sand_light)
                # Radial sandstone mullion spoke between inner & outer ring
                a_mid = 0.5 * (aa0 + aa1)
                ux_m, uy_m = math.cos(a_mid), math.sin(a_mid)
                emit_facade_quad(scene, fr_g,
                                 u_o + 0.05 * math.cos(aa0) - 0.04, u_o + 0.05 * math.cos(aa1) + 0.04,
                                 cy_o + 0.05 * math.sin(aa0) - 0.04, cy_o + 0.05 * math.sin(aa1) + 0.04, 0.105, sand_dark)
            # Central carved stone boss & octagonal outer ring blocks (top/bottom/left/right/4 diag)
            for k8 in range(8):
                aa = k8 * math.pi / 4.0 + math.pi / 8.0
                cx_r = u_o + (r_out - 0.11) * math.cos(aa)
                cy_r = cy_o + (r_out - 0.11) * math.sin(aa)
                emit_facade_quad(scene, fr_g, cx_r - 0.14, cx_r + 0.14, cy_r - 0.14, cy_r + 0.14, 0.165, trim_mat)
            # Central carved sandstone medallion boss
            emit_facade_quad(scene, fr_g, u_o - 0.22, u_o + 0.22, cy_o - 0.22, cy_o + 0.22, 0.140, trim_mat)
            # Radial sandstone spokes (horizontal, vertical, diagonals) across oculus glass at d=0.110
            emit_facade_quad(scene, fr_g, u_o - 0.80, u_o + 0.80, cy_o - 0.038, cy_o + 0.038, 0.112, sand_light)
            emit_facade_quad(scene, fr_g, u_o - 0.038, u_o + 0.038, cy_o - 0.80, cy_o + 0.80, 0.112, sand_light)
            for sgn_d in (-1.0, 1.0):
                emit_facade_quad(scene, fr_g, u_o - 0.56, u_o + 0.56,
                                 cy_o + sgn_d * 0.56 - 0.032, cy_o + sgn_d * 0.56 + 0.032, 0.110, sand_light)

    # Ridge cap / cresting along peak
    add_world_box(scene, min(r0[0], r1[0]) - 0.10, ry - 0.10, min(r0[2], r1[2]) - 0.10,
                  max(r0[0], r1[0]) + 0.10, ry + 0.14, max(r0[2], r1[2]) + 0.10, "DarkMetalFrameDE")

    # 4) Signature Open Slate-Clad Wooden Ridge Bell-Turret (Dachreiter) near East-center of ridge
    t_frac = 0.22
    if mx_b < mx_a:
        t_frac = 0.22
    dtx = r0[0] + (r1[0] - r0[0]) * t_frac
    dtz = r0[2] + (r1[2] - r0[2]) * t_frac
    dhw = 1.28
    base_ring_y = ry - 0.85
    turret_y0 = ry + 0.55
    belfry_y1 = ry + 4.85
    wood_mat = "KircheDoorOakDE"
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            px_t = dtx + sx * (dhw - 0.14)
            pz_t = dtz + sz * (dhw - 0.14)
            add_beam_world(scene, (px_t, base_ring_y, pz_t), (px_t, belfry_y1, pz_t),
                           half_w=0.14, mat=wood_mat, half_h=0.14)
    # Lower solid slate-clad skirt box (ry-0.85 .. ry+1.35) with timber corner trim
    add_world_box(scene, dtx - dhw, base_ring_y, dtz - dhw, dtx + dhw, ry + 1.35, dtz + dhw, slate_mat, uv_scale=0.9)
    # Belt cornice trim at top of lower skirt
    add_world_box(scene, dtx - dhw - 0.12, ry + 1.32, dtz - dhw - 0.12,
                  dtx + dhw + 0.12, ry + 1.48, dtz + dhw + 0.12, wood_mat)
    # Open belfry stage (ry+1.48 .. belfry_y1): horizontal timber tie beams + louvered top panels
    for ty_b in (ry + 1.55, ry + 3.20):
        for sgn in (-1.0, 1.0):
            add_beam_world(scene, (dtx - dhw, ty_b, dtz + sgn * (dhw - 0.14)),
                           (dtx + dhw, ty_b, dtz + sgn * (dhw - 0.14)),
                           half_w=0.10, mat=wood_mat, half_h=0.12)
            add_beam_world(scene, (dtx + sgn * (dhw - 0.14), ty_b, dtz - dhw),
                           (dtx + sgn * (dhw - 0.14), ty_b, dtz + dhw),
                           half_w=0.10, mat=wood_mat, half_h=0.12)
    # Diagonal cross braces in belfry corners
    for sgn in (-1.0, 1.0):
        for side_b in (0.0, 1.0):
            p_a = (dtx - dhw + 0.12, ry + 1.55, dtz + sgn * (dhw - 0.14)) if side_b == 0 else (dtx + sgn * (dhw - 0.14), ry + 1.55, dtz - dhw + 0.12)
            p_b = (dtx + dhw - 0.12, ry + 3.15, dtz + sgn * (dhw - 0.14)) if side_b == 0 else (dtx + sgn * (dhw - 0.14), ry + 3.15, dtz + dhw - 0.12)
            add_beam_world(scene, p_a, p_b, half_w=0.055, mat=wood_mat, half_h=0.055)
    # Upper louvered belfry slats (ry+3.35 .. belfry_y1-0.10) on 4 sides
    for sgn in (-1.0, 1.0):
        for sl in range(4):
            sy_ = ry + 3.42 + sl * 0.30
            add_world_box(scene, dtx - dhw + 0.08, sy_, dtz + sgn * (dhw - 0.06) - 0.04,
                          dtx + dhw - 0.08, sy_ + 0.14, dtz + sgn * (dhw - 0.06) + 0.04, wood_mat)
            add_world_box(scene, dtx + sgn * (dhw - 0.06) - 0.04, sy_, dtz - dhw + 0.08,
                          dtx + sgn * (dhw - 0.06) + 0.04, sy_ + 0.14, dtz + dhw - 0.08, wood_mat)
    # Visible dark bronze bell silhouette suspended centrally inside open belfry (ry+2.35..ry+3.25)
    bell_p0 = scene.to_local(dtx, ry + 2.20, dtz)
    bell_p1 = scene.to_local(dtx, ry + 2.85, dtz)
    bell_p2 = scene.to_local(dtx, ry + 3.25, dtz)
    scene.mesh.add_cylinder_world(bell_p0[0], bell_p0[1], bell_p0[2], bell_p1[2], 0.52, "BellBronzeDE", segs=10, cap_top=True, cap_bottom=True)
    scene.mesh.add_cylinder_world(bell_p1[0], bell_p1[1], bell_p1[2], bell_p2[2], 0.28, "BellBronzeDE", segs=8, cap_top=True, cap_bottom=True)
    # Timber bell yoke beam across belfry top
    add_beam_world(scene, (dtx - dhw + 0.08, ry + 3.28, dtz), (dtx + dhw - 0.08, ry + 3.28, dtz),
                   half_w=0.09, mat=wood_mat, half_h=0.10)
    # Steep dark slate-capped spirelet (8-sided pyramid) crowning Dachreiter
    spire_base_y = belfry_y1 + 0.12
    sp_eave_r = dhw * 1.44
    sp_h = 3.95
    apex_t = scene.to_local(dtx, spire_base_y + sp_h, dtz)
    # Eave slab
    add_world_box(scene, dtx - sp_eave_r * 0.78, belfry_y1 - 0.04, dtz - sp_eave_r * 0.78,
                  dtx + sp_eave_r * 0.78, spire_base_y + 0.06, dtz + sp_eave_r * 0.78, slate_mat)
    n_sp = 8
    ring_t = []
    for k in range(n_sp):
        aa = 2.0 * math.pi * k / n_sp + math.pi / 8.0
        ring_t.append(scene.to_local(dtx + sp_eave_r * math.cos(aa), spire_base_y, dtz + sp_eave_r * math.sin(aa)))
    for k in range(n_sp):
        kn = (k + 1) % n_sp
        scene.mesh.add_tri_world(ring_t[k], ring_t[kn], apex_t, slate_mat)
        scene.mesh.add_tri_world(ring_t[kn], ring_t[k], apex_t, slate_mat)
    # Metal orb & weather-cross finial atop Dachreiter spirelet
    fin_base = (dtx, spire_base_y + sp_h - 0.15, dtz)
    fin_top = (dtx, spire_base_y + sp_h + 2.25, dtz)
    add_beam_world(scene, fin_base, fin_top, half_w=0.065, mat="DarkMetalFrameDE", half_h=0.065)
    orb_l = scene.to_local(dtx, spire_base_y + sp_h + 0.42, dtz)
    scene.mesh.add_cylinder_world(orb_l[0], orb_l[1] - 0.12, orb_l[2], orb_l[2] + 0.34, 0.24, "BellBronzeDE", segs=8, cap_top=True, cap_bottom=True)
    # Weather-cross arm & cardinal ring
    add_beam_world(scene, (dtx - 0.68, spire_base_y + sp_h + 1.62, dtz),
                   (dtx + 0.68, spire_base_y + sp_h + 1.62, dtz), half_w=0.055, mat="DarkMetalFrameDE", half_h=0.055)
    add_beam_world(scene, (dtx, spire_base_y + sp_h + 1.62, dtz - 0.48),
                   (dtx, spire_base_y + sp_h + 1.62, dtz + 0.48), half_w=0.050, mat="DarkMetalFrameDE", half_h=0.050)
    record_built_fp("unterneustadt_kirche", fp)

    # 5) Churchyard Dark Basalt Cobblestone Paving (replaces bare bright-green lawn!)
    # Covers the churchyard apron around the E/S/N of church clear of GM_ASPHALT, church & curved wall
    add_kirche_churchyard(scene, fp, rcx, rcz)
    return bh


def add_unterneustaedter_schule(scene, bld):
    """Bespoke historic red-brick Unterneustaedter Schule (Leipziger Strasse 13,
    Building_DEHE06180000xfCM, 23.35 m): 4-storey red-brick masonry block with
    sandstone surrounds/stringcourses, tall arched windows, projecting entrance
    bay with steps, steep slate gable/hip roof with clock gable, dormers and
    brick chimneys."""
    fp, _ = safe_footprint(scene, bld)[:2]
    if fp is None:
        return None
    n = len(fp)
    cx = sum(p[0] for p in fp) / n
    cz = sum(p[1] for p in fp) / n
    wall_mat = "brick_red_school_de"
    floors = 4
    bh = scene.add_building(
        fp, floors=floors, floor_h=3.55, roof="flat",
        roof_mat="roof_slate_de", wall_mat=wall_mat,
        plinth_h=1.05, mask=False, collider=True,
        name="unterneustaedter_schule",
    )
    bh.flush_faces()
    eave_y = bh.eave_y
    eave_top = eave_y + 0.45

    # Sandstone base course, mid stringcourse & cornice + arched windows on all edges
    for ei in range(bh.n_edges):
        fr = bh.faces[str(ei)]
        L = fr["L"]
        if L < 3.2:
            continue
        emit_facade_quad(scene, fr, 0.0, L, bh.plinth_top_y - 0.16, bh.plinth_top_y + 0.04, 0.10, "granite_de")
        for sy_c in (bh.plinth_top_y + 2 * bh.floor_h - 0.06, eave_y - 0.30):
            emit_facade_quad(scene, fr, 0.0, L, sy_c, sy_c + 0.20, 0.10, "granite_de")
        nb = max(2, min(6, int(round(L / 3.8))))
        u_off = 1.0
        usable = max(0.8, L - 2.0 * u_off)
        ww = min(1.28, usable / nb * 0.48)
        for fl in range(floors):
            wh = 2.45 if fl == 0 else 2.05
            wy = bh.plinth_top_y + fl * bh.floor_h + (0.30 if fl == 0 else 0.62)
            if wy + wh > eave_y - 0.35:
                continue
            for k in range(nb):
                uc = u_off + usable * (k + 0.5) / nb
                # sandstone reveal + keystone arch + tall THA7 glazing
                emit_facade_quad(scene, fr, uc - ww * 0.66, uc + ww * 0.66, wy - 0.10, wy + wh + 0.26, 0.06, "granite_de")
                emit_facade_quad(scene, fr, uc - ww * 0.54, uc + ww * 0.54, wy + wh + 0.26, wy + wh + 0.52, 0.085, "granite_de")
                emit_fast_window(scene, fr, uc, wy, ww, wh, "granite_de", style="casement")
                emit_facade_quad(scene, fr, uc - ww * 0.72, uc + ww * 0.72, wy - 0.17, wy - 0.05, 0.16, "granite_de")

    # Projecting entrance bay + stone steps on the longest (SE) facade
    corners, _m = kbk.oriented_rect_from_poly(fp)
    rcx = sum(p[0] for p in corners) / 4.0
    rcz = sum(p[1] for p in corners) / 4.0
    edge_list = []
    for ei in range(n):
        fr = bh.faces[str(ei)]
        edge_list.append((fr["L"], ei, fr))
    edge_list.sort(key=lambda t: -t[0])
    main_fr = edge_list[0][2]
    Lm = main_fr["L"]
    uc = Lm * 0.50
    if face_band_clear(scene, main_fr, 1.55):
        bx_ = main_fr["p0"][0] + main_fr["ux"] * uc + main_fr["nx"] * 0.42
        bz_ = main_fr["p0"][1] + main_fr["uz"] * uc + main_fr["nz"] * 0.42
        # projecting portal risalit in red brick with sandstone portal frame
        y_p0 = bh.plinth_top_y
        y_p1 = bh.plinth_top_y + bh.floor_h + 0.55
        emit_facade_quad(scene, main_fr, uc - 2.35, uc + 2.35, y_p0 - 0.4, y_p1, 0.55, wall_mat)
        emit_facade_quad(scene, main_fr, uc - 2.55, uc + 2.55, y_p1, y_p1 + 0.22, 0.72, "granite_de")
        emit_facade_quad(scene, main_fr, uc - 1.35, uc + 1.35, y_p0, y_p0 + 3.15, 0.60, "granite_de")
        emit_facade_quad(scene, main_fr, uc - 1.15, uc + 1.15, y_p0 + 0.05, y_p0 + 2.95, 0.64, "THA7WindowAtlasDE",
                         uv=(0.06, 0.04, 0.94, 0.96))
        emit_facade_quad(scene, main_fr, uc - 0.07, uc + 0.07, y_p0 + 0.05, y_p0 + 2.95, 0.68, "DarkMetalFrameDE")
        emit_facade_quad(scene, main_fr, uc - 1.15, uc + 1.15, y_p0 + 2.08, y_p0 + 2.22, 0.68, "DarkMetalFrameDE")
        # entrance steps projecting outward
        for stp in range(3):
            d1 = 1.05 + 0.34 * stp
            sy0 = y_p0 - 0.34 * (stp + 1)
            emit_facade_quad(scene, main_fr, uc - 1.65 - 0.2 * stp, uc + 1.65 + 0.2 * stp, sy0, sy0 + 0.16, d1, "granite_de")
        # gable pediment above portal
        emit_facade_quad(scene, main_fr, uc - 1.9, uc + 1.9, y_p1 + 0.22, y_p1 + 0.95, 0.64, wall_mat)
        emit_facade_quad(scene, main_fr, uc - 2.05, uc + 2.05, y_p1 + 0.95, y_p1 + 1.10, 0.78, "granite_de")

    # Steep slate gable roof over the 5-vertex footprint: ridge along long axis
    c_in = [(rcx + (p[0] - rcx) * 0.995, rcz + (p[1] - rcz) * 0.995) for p in corners]
    e01 = math.hypot(c_in[1][0] - c_in[0][0], c_in[1][1] - c_in[0][1])
    e12 = math.hypot(c_in[2][0] - c_in[1][0], c_in[2][1] - c_in[1][1])
    if e01 >= e12:
        a0, a1 = c_in[0], c_in[1]
        b0, b1 = c_in[3], c_in[2]
    else:
        a0, a1 = c_in[1], c_in[2]
        b0, b1 = c_in[0], c_in[3]
    ridge_h = 5.95
    ry = eave_top + ridge_h
    # trimmed ridge (inset ends for half-hip look)
    ins = 0.18
    r0 = (a0[0] + (b0[0] - a0[0]) * 0.5 + (a1[0] - a0[0]) * ins, ry, a0[1] + (b0[1] - a0[1]) * 0.5 + (a1[1] - a0[1]) * ins)
    r1 = (a1[0] + (b1[0] - a1[0]) * 0.5 - (a1[0] - a0[0]) * ins, ry, a1[1] + (b1[1] - a1[1]) * 0.5 - (a1[1] - a0[1]) * ins)

    def roof_quad(w0, w1, w2, w3, n_hint, mat="roof_slate_de"):
        l0 = scene.to_local(*w0); l1 = scene.to_local(*w1)
        l2 = scene.to_local(*w2); l3 = scene.to_local(*w3)
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l3[0] - l0[0], l3[1] - l0[1], l3[2] - l0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        en = (n_hint[0], -n_hint[2], n_hint[1])
        if nx * en[0] + ny * en[1] + nz * en[2] >= 0.0:
            scene.mesh.add_quad_auto_uv(l0, l1, l2, l3, mat, uv_scale=0.7)
        else:
            scene.mesh.add_quad_auto_uv(l0, l3, l2, l1, mat, uv_scale=0.7)

    nx_a = -(a1[1] - a0[1]); nz_a = (a1[0] - a0[0])
    nl_a = math.hypot(nx_a, nz_a) or 1.0
    nx_a, nz_a = nx_a / nl_a, nz_a / nl_a
    if (0.5 * (a0[0] + a1[0]) - rcx) * nx_a + (0.5 * (a0[1] + a1[1]) - rcz) * nz_a < 0:
        nx_a, nz_a = -nx_a, -nz_a
    roof_quad((a0[0], eave_top, a0[1]), (a1[0], eave_top, a1[1]), r1, r0, (nx_a, 0.85, nz_a))
    roof_quad((b0[0], eave_top, b0[1]), (b1[0], eave_top, b1[1]), r1, r0, (-nx_a, 0.85, -nz_a))
    # hip triangles on both ends
    roof_quad((a0[0], eave_top, a0[1]), (b0[0], eave_top, b0[1]), r0, r0, (a0[0] - rcx, 0.5, a0[1] - rcz))
    roof_quad((a1[0], eave_top, a1[1]), (b1[0], eave_top, b1[1]), r1, r1, (a1[0] - rcx, 0.5, a1[1] - rcz))
    # dormers along both long roof slopes
    mid_a = (0.5 * (a0[0] + a1[0]), 0.5 * (a0[1] + a1[1]))
    mid_b = (0.5 * (b0[0] + b1[0]), 0.5 * (b0[1] + b1[1]))
    # roof dormers oriented along long edge direction
    u_ax = (a1[0] - a0[0], a1[1] - a0[1])
    u_len = math.hypot(*u_ax) or 1.0
    ux_r, uz_r = u_ax[0] / u_len, u_ax[1] / u_len
    for side_mid, side_out in ((mid_a, (nx_a, nz_a)), (mid_b, (-nx_a, -nz_a))):
        for frac in (0.27, 0.50, 0.73):
            dx = side_mid[0] + ux_r * (frac - 0.5) * u_len + side_out[0] * 4.2
            dz = side_mid[1] + uz_r * (frac - 0.5) * u_len + side_out[1] * 4.2
            dy = eave_top + ridge_h * 0.30
            # dormer box (0.9m wide along u, 1.4m out, 1.25m tall)
            hw_u = 0.85
            hw_o = 0.95
            c0 = (dx - ux_r * hw_u - uz_r * hw_o * 0.5, dz - uz_r * hw_u + ux_r * hw_o * 0.5)
            c1 = (dx + ux_r * hw_u - uz_r * hw_o * 0.5, dz + uz_r * hw_u + ux_r * hw_o * 0.5)
            c2 = (dx + ux_r * hw_u + uz_r * hw_o * 0.5, dz + uz_r * hw_u - ux_r * hw_o * 0.5)
            c3 = (dx - ux_r * hw_u + uz_r * hw_o * 0.5, dz - uz_r * hw_u - ux_r * hw_o * 0.5)
            # front face with glass
            fr_d = {"p0": c0, "ux": ux_r, "uz": uz_r, "nx": side_out[0], "nz": side_out[1], "L": 2.0 * hw_u}
            emit_facade_quad(scene, fr_d, 0.08, 2.0 * hw_u - 0.08, dy - 0.35, dy + 0.85, hw_o, "THA7WindowAtlasDE",
                             uv=(0.05, 0.05, 0.45, 0.95))
            emit_facade_quad(scene, fr_d, 0.0, 2.0 * hw_u, dy - 0.48, dy - 0.34, hw_o + 0.04, "granite_de")
            emit_facade_quad(scene, fr_d, -0.1, 2.0 * hw_u + 0.1, dy + 0.85, dy + 1.12, hw_o + 0.12, "roof_slate_de")
    # brick chimneys along ridge
    for frac in (0.22, 0.78):
        chx = r0[0] + (r1[0] - r0[0]) * frac
        chz = r0[2] + (r1[2] - r0[2]) * frac
        add_world_box(scene, chx - 0.48, eave_top + ridge_h * 0.55, chz - 0.48,
                      chx + 0.48, ry + 1.05, chz + 0.48, wall_mat, uv_scale=1.2)
        add_world_box(scene, chx - 0.58, ry + 1.00, chz - 0.58,
                      chx + 0.58, ry + 1.20, chz + 0.58, "plinth_dark_de")
    # ridge cresting
    add_world_box(scene, min(r0[0], r1[0]) - 0.09, ry - 0.12, min(r0[2], r1[2]) - 0.09,
                  max(r0[0], r1[0]) + 0.09, ry + 0.22, max(r0[2], r1[2]) + 0.09, "DarkMetalFrameDE")
    record_built_fp("unterneustaedter_schule", fp)
    return bh


def face_span_clear(scene, fr, u_a, u_b, out_dist=0.4):
    n = max(2, int(math.hypot(u_b - u_a, 0.0) / 0.6) + 1)
    for k in range(n + 1):
        u = u_a + (u_b - u_a) * k / n
        for d in (0.02, out_dist):
            wx, _, wz = _quad_pt(scene, fr, u, 0.0, d)
            if scene.fsb.has_asphalt(wx, wz):
                return False
    return True


# ==============================================================================
# Cycle-2 streetscape helpers: beams/wires, catenary masts, tram rails,
# RM crosswalks, granite curb ribbons, harbor barge, tree scatter, curbs
# ==============================================================================

def add_beam_world(sc, p0, p1, half_w=0.05, mat="DarkMetalFrameDE", half_h=None):
    """Square/rectangular 3D beam between two world points."""
    if half_h is None:
        half_h = half_w
    d = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    L = math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2])
    if L < 1e-4:
        return
    ux, uy, uz = d[0] / L, d[1] / L, d[2] / L
    # side vector perpendicular in XZ or general
    if abs(uy) > 0.98:
        ax, ay, az = 1.0, 0.0, 0.0
    else:
        # cross(u, up)
        ax, ay, az = -uz, 0.0, ux
        al = math.hypot(ax, az) or 1.0
        ax, az = ax / al, az / al
    # second perpendicular = cross(u, a)
    bx, by, bz = uy * az - uz * ay, uz * ax - ux * az, ux * ay - uy * ax
    bl = math.sqrt(bx * bx + by * by + bz * bz) or 1.0
    bx, by, bz = bx / bl * half_h, by / bl * half_h, bz / bl * half_h
    ax, ay, az = ax * half_w, ay * half_w, az * half_w
    corners = []
    for pnt in (p0, p1):
        corners.append([
            (pnt[0] + ax + bx, pnt[1] + ay + by, pnt[2] + az + bz),
            (pnt[0] - ax + bx, pnt[1] - ay + by, pnt[2] - az + bz),
            (pnt[0] - ax - bx, pnt[1] - ay - by, pnt[2] - az - bz),
            (pnt[0] + ax - bx, pnt[1] + ay - by, pnt[2] + az - bz),
        ])
    c0, c1 = corners
    # All beam materials (DarkMetalFrameDE, GalvSteelDE, Dolphin*, WhiteFrameDE, CatenaryWireDE,
    # CafeBistroDarkDE, KonigStoneTrimDE) export doubleSided=True in glTF; emit 1 quad per face
    # instead of duplicated front+back quads -> cuts beam geometry & GLB size ~50% with zero visual loss!
    for k in range(4):
        kn = (k + 1) % 4
        q = [sc.to_local(*c0[k]), sc.to_local(*c1[k]), sc.to_local(*c1[kn]), sc.to_local(*c0[kn])]
        sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], mat, uv_scale=0.8)


def add_wire_polyline(sc, pts_w, mat="CatenaryWireDE", half_w=0.022, half_h=0.026):
    for i in range(len(pts_w) - 1):
        a, b = pts_w[i], pts_w[i + 1]
        if math.hypot(b[0] - a[0], b[2] - a[2]) < 0.05:
            continue
        add_beam_world(sc, a, b, half_w=half_w, mat=mat, half_h=half_h)


def add_catenary_mast(sc, mx, mz, arm_targets):
    """Concrete-footed steel catenary mast with outreach arms to track wire anchors."""
    gy = sc.ground_y(mx, mz)
    lx, ly, lz = sc.to_local(mx, gy, mz)
    sc.mesh.add_cylinder_world(lx, ly, lz - 1.8, lz + 0.42, 0.23, "concrete_conc", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz - 0.40, lz + 7.35, 0.105, "DarkMetalFrameDE", segs=8, cap_top=True)
    # small foundation collar
    add_world_box(sc, mx - 0.32, gy + 0.36, mz - 0.32, mx + 0.32, gy + 0.58, mz + 0.32, "concrete_conc")
    # Arms reach to wire anchor points (above tracks)
    for (tx, ty, tz) in arm_targets:
        add_beam_world(sc, (mx, ty + 0.22, mz), (tx, ty + 0.22, tz), half_w=0.045, mat="DarkMetalFrameDE", half_h=0.055)
        # diagonal stay strut
        add_beam_world(sc, (mx, ty - 0.55, mz), (mx + (tx - mx) * 0.55, ty + 0.18, mz + (tz - mz) * 0.55),
                       half_w=0.030, mat="DarkMetalFrameDE", half_h=0.035)
    # insulator discs on pole top
    sc.mesh.add_cylinder_world(lx, ly, lz + 7.10, lz + 7.35, 0.15, "granite_de", segs=6, cap_top=True)


def add_tram_corridor(sc, gt, block_box, mast_pts=None):
    """3D twin steel tram rails (RM_* flush at +0.016m) following live FSB tram tracks
    inside this block's bbox, plus overhead contact wires for all local track parts."""
    bx0, bx1, bz0, bz1 = block_box
    rail_mat = "RM_TramRailSteelDE"
    gauge_half = 0.7175
    # Pre-find track points for wire anchors
    tracks = {}
    for tr in gt["fsb"].get("tram_rails") or []:
        ridx = tr["rail_idx"]
        pts = [(float(p[0]), float(p[2])) for p in tr.get("pts") or []]
        if len(pts) < 2:
            continue
        tracks[ridx] = pts
        # densify track polyline to ~2.5m steps
        dense = []
        for i in range(len(pts) - 1):
            ax, az = pts[i]; bx, bz = pts[i + 1]
            seg = math.hypot(bx - ax, bz - az)
            if seg < 0.05:
                continue
            n = max(1, int(math.ceil(seg / 2.4)))
            for k in range(n):
                t = k / float(n)
                dense.append((ax + (bx - ax) * t, az + (bz - az) * t))
        if pts:
            dense.append(pts[-1])
        # emit twin rails
        for side in (-1.0, 1.0):
            off = side * gauge_half
            prev = None
            for i, (x, z) in enumerate(dense):
                if i + 1 < len(dense):
                    nx0, nz0 = dense[i + 1]
                else:
                    nx0, nz0 = x + 1.0, z
                if i > 0:
                    px0, pz0 = dense[i - 1]
                else:
                    px0, pz0 = x - 1.0, z
                dx, dz = nx0 - px0, nz0 - pz0
                L = math.hypot(dx, dz) or 1.0
                npx, npz = -dz / L, dx / L
                rx, rz = x + npx * off, z + npz * off
                # rail cross-strip ends: perpendicular to track dir? strip width along track perp is 0.032 each side
                lx_, lz_ = rx - npx * 0.036, rz - npz * 0.036
                rx_, rz_ = rx + npx * 0.036, rz + npz * 0.036
                # Skip steep bridge ramp / bank discontinuities where road triangles jump
                gy_c = sc.ground_y(x, z)
                y_l = sc.fsb.surface_y(lx_, lz_, mode="road")
                y_r = sc.fsb.surface_y(rx_, rz_, mode="road")
                if abs(y_l - gy_c) > 0.55 or abs(y_r - gy_c) > 0.55 or abs(y_l - y_r) > 0.045:
                    prev = None
                    continue
                if not (sc.fsb.has_asphalt(lx_, lz_) and sc.fsb.has_asphalt(rx_, rz_)):
                    prev = None
                    continue
                L_pt = (lx_, y_l + 0.016, lz_)
                R_pt = (rx_, y_r + 0.016, rz_)
                if prev is not None:
                    mid_x = 0.5 * (prev[0][0] + L_pt[0])
                    mid_z = 0.5 * (prev[0][2] + L_pt[2])
                    dy_max = max(abs(prev[0][1] - L_pt[1]), abs(prev[1][1] - R_pt[1]))
                    if bx0 <= mid_x < bx1 and bz0 <= mid_z < bz1 and dy_max <= 0.055:
                        q = [sc.to_local(*prev[0]), sc.to_local(*prev[1]), sc.to_local(*R_pt), sc.to_local(*L_pt)]
                        e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
                        e2 = (q[3][0] - q[0][0], q[3][1] - q[0][1], q[3][2] - q[0][2])
                        ny = e1[2] * e2[0] - e1[0] * e2[2]
                        if ny < 0:
                            q = [q[0], q[3], q[2], q[1]]
                        sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], rail_mat, uv_scale=1.0)
                prev = (L_pt, R_pt)
        # contact wire along track centerline at road_y + 5.75
        wire_pts = []
        for i, (x, z) in enumerate(dense):
            mid_x = 0.5 * (x + (dense[i + 1][0] if i + 1 < len(dense) else x))
            mid_z = 0.5 * (z + (dense[i + 1][1] if i + 1 < len(dense) else z))
            if not (bx0 - 1.0 <= mid_x < bx1 + 1.0 and bz0 - 1.0 <= mid_z < bz1 + 1.0):
                if len(wire_pts) >= 2:
                    add_wire_polyline(sc, wire_pts)
                wire_pts = []
                continue
            ry = sc.fsb.surface_y(x, z, mode="road") + 5.75
            wire_pts.append((x, ry, z))
        if len(wire_pts) >= 2:
            add_wire_polyline(sc, wire_pts)
        # vertical droppers every ~6 pts so wire visually ties down near masts? kept exempt as wire only
    # Catenary masts in this block
    if mast_pts:
        for (mx, mz, side_hint) in mast_pts:
            if not (bx0 + 2.0 <= mx <= bx1 - 2.0 and bz0 + 2.0 <= mz <= bz1 - 2.0):
                continue
            # find nearest points on both tracks (619, 1128) within 12m
            arms = []
            for rid in (619, 1128):
                pts = tracks.get(rid) or []
                best = None
                for p in pts:
                    d = math.hypot(p[0] - mx, p[1] - mz)
                    if best is None or d < best[0]:
                        best = (d, p[0], p[1])
                if best is not None and best[0] < 14.0:
                    tx, tz = best[1], best[2]
                    ty = sc.fsb.surface_y(tx, tz, mode="road") + 5.98
                    arms.append((tx, ty, tz))
            if arms:
                add_catenary_mast(sc, mx, mz, arms)


def add_crosswalk_safe(sc, p0, p1, width=3.2, style="zebra"):
    """Flush RM_* zebra / cycle crossing stripes at +0.018 m above live GM_ASPHALT."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 3.0 or L > 17.0:
        return False
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    if style == "zebra":
        stripe_w = 0.50
        gap = 0.50
        n = max(1, int(W / (stripe_w + gap)))
        total = n * stripe_w + (n - 1) * gap
        start = -total * 0.5
        for k in range(n):
            o0 = start + k * (stripe_w + gap)
            o1 = o0 + stripe_w
            for si in range(2):
                t0, t1 = si / 2.0, (si + 1) / 2.0
                ax, az = x0 + dx * t0, z0 + dz * t0
                bx, bz = x0 + dx * t1, z0 + dz * t1
                qs = [(ax + vx * o0, az + vz * o0), (ax + vx * o1, az + vz * o1),
                      (bx + vx * o1, bz + vz * o1), (bx + vx * o0, bz + vz * o0)]
                if not all(sc.fsb.has_asphalt(q[0], q[1]) for q in qs):
                    continue
                ys = [sc.fsb.surface_y(q[0], q[1], mode="road") + 0.018 for q in qs]
                if max(ys) - min(ys) > 0.45:
                    continue
                lpts = [sc.to_local(q[0], ys[i], q[1]) for i, q in enumerate(qs)]
                e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
                e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1], lpts[3][2] - lpts[0][2])
                ny = e1[2] * e2[0] - e1[0] * e2[2]
                if ny < 0:
                    lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
                sc.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], "RM_ZebraWhiteDE", uv_scale=0.6)
        return True
    else:
        # cycle crossing: brick-red band + white border lines
        cw_w = min(W, 2.1)
        nu = max(3, int(math.ceil(L / 1.6)))
        ok_any = False
        for iu in range(nu):
            u_a, u_b = L * iu / nu, L * (iu + 1) / nu
            for v_a, v_b, mat in ((-cw_w * 0.5, cw_w * 0.5, "RM_CycleRedDE"),
                                  (cw_w * 0.5, cw_w * 0.5 + 0.14, "RM_ZebraWhiteDE"),
                                  (-cw_w * 0.5 - 0.14, -cw_w * 0.5, "RM_ZebraWhiteDE")):
                qs = [(x0 + ux * u_a + vx * v_a, z0 + uz * u_a + vz * v_a),
                      (x0 + ux * u_a + vx * v_b, z0 + uz * u_a + vz * v_b),
                      (x0 + ux * u_b + vx * v_b, z0 + uz * u_b + vz * v_b),
                      (x0 + ux * u_b + vx * v_a, z0 + uz * u_b + vz * v_a)]
                if not all(sc.fsb.has_asphalt(q[0], q[1]) for q in qs):
                    continue
                ys = [sc.fsb.surface_y(q[0], q[1], mode="road") + 0.018 for q in qs]
                if max(ys) - min(ys) > 0.45:
                    continue
                lpts = [sc.to_local(q[0], ys[i], q[1]) for i, q in enumerate(qs)]
                e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
                e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1], lpts[3][2] - lpts[0][2])
                ny = e1[2] * e2[0] - e1[0] * e2[2]
                if ny < 0:
                    lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
                sc.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], mat, uv_scale=0.6)
                ok_any = True
        return ok_any


def add_curb_safe(sc, pts):
    """Add a beveled granite Hochbordstein curb ribbon along verified asphalt-free shoulder."""
    clean = []
    for x, z in pts:
        if sc.fsb.has_asphalt(x, z) or sc.ground_y(x, z) < 137.62:
            continue
        if any(sc.fsb.has_asphalt(x + 0.36 * math.cos(k * math.pi / 4.0),
                                  z + 0.36 * math.sin(k * math.pi / 4.0)) for k in range(8)):
            continue
        clean.append((float(x), float(z)))
    if len(clean) < 3:
        return False
    total = sum(math.hypot(clean[i + 1][0] - clean[i][0], clean[i + 1][1] - clean[i][1]) for i in range(len(clean) - 1))
    if total < 10.0 or total > 27.0:
        return False
    try:
        sc.add_curb_ribbon(clean, curb_h=0.12, width=0.18, skirt_depth=0.30,
                           style="granite_de", guard_asphalt=True, bevel=0.03)
        return True
    except Exception as exc:
        print(f"  [warn] curb skipped: {exc}")
        return False


def add_harbor_barge(sc):
    """Bespoke Cycle-6 MVZ MS Fulda river clinic barge moored FLUSH against the north harbor quay wall
    (x 7755..7776, z -7082..-7072 aligned yaw -11.42 deg parallel to QUAY_BQ, center (7765.48,-7076.78)),
    with dark steel hull, narrow waterline antifouling boot stripe, timber deck, white clinic cabin
    with THA7 ribbon windows, raised wheelhouse, roof railing/HVAC, bollards and short quay gangway.
    Keel buried to y=135.3 below terrain (~137.0) so 0 levitation & sits in live Sierra water with
    zero opaque water quads."""
    cx, cz = 7765.48, -7076.78
    yaw = -11.42
    L_half = 10.2
    B_half = 2.55
    y_deck = 137.82
    y_keel = 135.30
    r_yaw = math.radians(yaw)
    cs, sn = math.cos(r_yaw), math.sin(r_yaw)

    def bp(u, v, y):
        return (cx + u * cs - v * sn, y, cz + u * sn + v * cs)

    # Hull plan stations (stern -10.2 wide, bow tapered +10.2)
    stations = [
        (-L_half, B_half * 0.86),
        (-L_half + 1.2, B_half),
        (4.2, B_half),
        (8.4, B_half * 0.76),
        (9.7, B_half * 0.36),
        (L_half, 0.28),
    ]

    def quad_w(p0, p1, p2, p3, mat, uv_scale=1.0):
        q = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
        sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], mat, uv_scale=uv_scale)
        sc.mesh.add_quad_auto_uv(q[3], q[2], q[1], q[0], mat, uv_scale=uv_scale)

    # Hull sides (port +v, starboard -v) from keel up to deck
    for side in (1.0, -1.0):
        for i in range(len(stations) - 1):
            ua, wa = stations[i]
            ub, wb = stations[i + 1]
            p0 = bp(ua, side * wa, y_keel)
            p1 = bp(ub, side * wb, y_keel)
            p2 = bp(ub, side * wb * 1.02, y_deck)
            p3 = bp(ua, side * wa * 1.02, y_deck)
            quad_w(p0, p1, p2, p3, "BargeHullDarkDE", uv_scale=1.4)
            # Narrow waterline boot stripe hugging the live water surface (dark oxide/white)
            quad_w(bp(ua, side * wa * 1.03, 137.02), bp(ub, side * wb * 1.03, 137.02),
                   bp(ub, side * wb * 1.03, 137.16), bp(ua, side * wa * 1.03, 137.16),
                   "BargeRustDE", uv_scale=1.0)
            quad_w(bp(ua, side * wa * 1.032, 137.16), bp(ub, side * wb * 1.032, 137.16),
                   bp(ub, side * wb * 1.032, 137.22), bp(ua, side * wa * 1.032, 137.22),
                   "BargeCabinWhiteDE", uv_scale=1.0)
    # Stern transom & bow stem faces
    u0s, w0s = stations[0]
    quad_w(bp(u0s, -w0s, y_keel), bp(u0s, w0s, y_keel), bp(u0s, w0s, y_deck), bp(u0s, -w0s, y_deck),
           "BargeHullDarkDE", uv_scale=1.4)
    u1s, w1s = stations[-1]
    quad_w(bp(u1s, -w1s, y_keel), bp(u1s, w1s, y_keel), bp(u1s, w1s, y_deck), bp(u1s, -w1s, y_deck),
           "BargeHullDarkDE", uv_scale=1.4)
    # Lower hull bottom plate closing watertight for grounding
    pts_bot = [bp(u, side * w * 0.96, y_keel) for (u, w) in stations for side in (1.0, -1.0)]
    for i in range(len(stations) - 1):
        ua, wa = stations[i]; ub, wb = stations[i + 1]
        quad_w(bp(ua, -wa * 0.96, y_keel), bp(ub, -wb * 0.96, y_keel),
               bp(ub, wb * 0.96, y_keel), bp(ua, wa * 0.96, y_keel), "BargeHullDarkDE", uv_scale=1.4)
    # Timber deck top (fan strips) inset slightly
    for i in range(len(stations) - 1):
        ua, wa = stations[i]; ub, wb = stations[i + 1]
        quad_w(bp(ua, -wa * 0.97, y_deck + 0.03), bp(ub, -wb * 0.97, y_deck + 0.03),
               bp(ub, wb * 0.97, y_deck + 0.03), bp(ua, wa * 0.97, y_deck + 0.03),
               "BargeTimberDE", uv_scale=1.2)
    # Bulwark / handrail posts along both sides + top rail
    for side in (1.0, -1.0):
        rail_pts = []
        for (u, w) in stations:
            px, _, pz = bp(u, side * w * 0.96, y_deck)
            lx, ly, lz = sc.to_local(px, y_deck, pz)
            sc.mesh.add_cylinder_world(lx, ly, lz, lz + 1.0, 0.035, "DarkMetalFrameDE", segs=5, cap_top=True)
            rail_pts.append((px, y_deck + 1.0, pz))
        for i in range(len(rail_pts) - 1):
            add_beam_world(sc, rail_pts[i], rail_pts[i + 1], half_w=0.035, mat="DarkMetalFrameDE", half_h=0.035)
            p0 = (rail_pts[i][0], y_deck + 0.55, rail_pts[i][2])
            p1 = (rail_pts[i + 1][0], y_deck + 0.55, rail_pts[i + 1][2])
            add_beam_world(sc, p0, p1, half_w=0.024, mat="DarkMetalFrameDE", half_h=0.024)
    # White clinic superstructure cabin (u -8.2..+4.0, v +-2.05), y 137.87..140.15
    def cabin_box(u0, u1, v0, v1, y0, y1, mat):
        # 4 side walls + top
        quad_w(bp(u0, v0, y0), bp(u1, v0, y0), bp(u1, v0, y1), bp(u0, v0, y1), mat)
        quad_w(bp(u0, v1, y0), bp(u1, v1, y0), bp(u1, v1, y1), bp(u0, v1, y1), mat)
        quad_w(bp(u0, v0, y0), bp(u0, v1, y0), bp(u0, v1, y1), bp(u0, v0, y1), mat)
        quad_w(bp(u1, v0, y0), bp(u1, v1, y0), bp(u1, v1, y1), bp(u1, v0, y1), mat)
        quad_w(bp(u0, v0, y1), bp(u1, v0, y1), bp(u1, v1, y1), bp(u0, v1, y1), mat)

    y_c0 = y_deck + 0.03
    y_c1 = y_c0 + 2.32
    cabin_box(-8.2, 4.0, -2.08, 2.08, y_c0, y_c1, "BargeCabinWhiteDE")
    # roof overhang / trim band (dark slate grey)
    cabin_box(-8.45, 4.25, -2.24, 2.24, y_c1, y_c1 + 0.14, "plinth_dark_de")
    # THA7 ribbon windows & mullions on both long cabin sides
    for side in (1.0, -1.0):
        v = side * 2.10
        for k in range(6):
            ua = -7.6 + k * 1.85
            ub = ua + 1.42
            quad_w(bp(ua, v, y_c0 + 0.95), bp(ub, v, y_c0 + 0.95),
                   bp(ub, v, y_c1 - 0.32), bp(ua, v, y_c1 - 0.32),
                   "THA7WindowAtlasDE", uv_scale=1.0)
            # mullion
            quad_w(bp(ub - 0.05, v + side * 0.02, y_c0 + 0.90), bp(ub + 0.05, v + side * 0.02, y_c0 + 0.90),
                   bp(ub + 0.05, v + side * 0.02, y_c1 - 0.28), bp(ub - 0.05, v + side * 0.02, y_c1 - 0.28),
                   "DarkMetalFrameDE")
    # solar panels / HVAC pods on cabin roof
    for k, uu in enumerate((-6.4, -3.6, -0.8)):
        uc = uu + (4 * k) * 0.0
        p0 = bp(uc - 1.1, -1.5, y_c1 + 0.18)
        p1 = bp(uc + 1.1, -1.5, y_c1 + 0.18)
        p2 = bp(uc + 1.1, 1.5, y_c1 + 0.18)
        p3 = bp(uc - 1.1, 1.5, y_c1 + 0.18)
        quad_w(p0, p1, p2, p3, "DarkMetalFrameDE", uv_scale=1.0)
        add_world_box(sc, min(p0[0], p2[0]), y_c1 + 0.14, min(p0[2], p2[2]),
                      max(p0[0], p2[0]), y_c1 + 0.34, max(p0[2], p2[2]), "DarkMetalFrameDE")
    # Raised wheelhouse bridge forward (u 4.6..8.0, v +-1.42, y_c0..y_c0+3.25)
    y_w1 = y_c0 + 3.18
    cabin_box(4.55, 7.85, -1.45, 1.45, y_c0, y_w1, "BargeCabinWhiteDE")
    cabin_box(4.40, 8.05, -1.62, 1.62, y_w1, y_w1 + 0.16, "plinth_dark_de")
    for side in (1.0, -1.0):
        v = side * 1.47
        quad_w(bp(4.85, v, y_c0 + 1.55), bp(7.55, v, y_c0 + 1.55),
               bp(7.55, v, y_w1 - 0.26), bp(4.85, v, y_w1 - 0.26),
               "THA7WindowAtlasDE", uv_scale=1.0)
    # front bridge windscreen
    quad_w(bp(4.85, -1.22, y_c0 + 1.55), bp(4.85, 1.22, y_c0 + 1.55),
           bp(4.85, 1.22, y_w1 - 0.26), bp(4.85, -1.22, y_w1 - 0.26),
           "THA7WindowAtlasDE", uv_scale=1.0)
    # roof deck railing around bridge roof
    for side in (1.0, -1.0):
        pa = bp(4.42, side * 1.60, y_w1 + 0.16 + 0.85)
        pb = bp(8.03, side * 1.60, y_w1 + 0.16 + 0.85)
        add_beam_world(sc, pa, pb, half_w=0.035, mat="DarkMetalFrameDE", half_h=0.035)
    # mast, radar dome & twin exhaust stacks on bridge roof
    p_m0 = bp(6.3, 0.0, y_w1 + 0.16)
    p_m1 = bp(6.3, 0.0, y_w1 + 2.5)
    add_beam_world(sc, p_m0, p_m1, half_w=0.055, mat="GalvSteelDE", half_h=0.055)
    lxm, lym, lzm = sc.to_local(*p_m1)
    sc.mesh.add_cylinder_world(lxm, lym, lzm, lzm + 0.35, 0.26, "WhiteFrameDE", segs=8, cap_top=True)
    for vx in (-0.55, 0.55):
        p_e0 = bp(7.55, vx, y_w1 + 0.16)
        p_e1 = bp(7.55, vx, y_w1 + 1.35)
        add_beam_world(sc, p_e0, p_e1, half_w=0.12, mat="DarkMetalFrameDE", half_h=0.12)
    # Medical green cross emblem panel on cabin side facing quay (+v)
    v_top = 2.16
    uc_g = -4.9
    quad_w(bp(uc_g - 0.72, v_top, y_c1 - 0.88), bp(uc_g + 0.72, v_top, y_c1 - 0.88),
           bp(uc_g + 0.72, v_top, y_c1 - 0.06), bp(uc_g - 0.72, v_top, y_c1 - 0.06),
           "AwningGreenDE")
    # white cross bars
    quad_w(bp(uc_g - 0.16, v_top + 0.03, y_c1 - 0.64), bp(uc_g + 0.16, v_top + 0.03, y_c1 - 0.64),
           bp(uc_g + 0.16, v_top + 0.03, y_c1 - 0.30), bp(uc_g - 0.16, v_top + 0.03, y_c1 - 0.30),
           "WhiteFrameDE")
    quad_w(bp(uc_g - 0.46, v_top + 0.03, y_c1 - 0.55), bp(uc_g + 0.46, v_top + 0.03, y_c1 - 0.55),
           bp(uc_g + 0.46, v_top + 0.03, y_c1 - 0.39), bp(uc_g - 0.46, v_top + 0.03, y_c1 - 0.39),
           "WhiteFrameDE")
    # Bow mooring bollards & anchor winch
    for vv in (-1.1, 1.1):
        px, _, pz = bp(8.9, vv, y_deck + 0.03)
        add_world_box(sc, px - 0.18, y_deck + 0.03, pz - 0.18,
                      px + 0.18, y_deck + 0.46, pz + 0.18, "DarkMetalFrameDE")
    # Gangway ramp from barge quay-facing side (+v=B_half) at u=1.8 across 0.3m gap to quay wall top
    gx0, gz0 = bp(1.8, B_half * 0.96, y_deck + 0.05)[0], bp(1.8, B_half * 0.96, y_deck + 0.05)[2]
    gx1, gz1 = bp(1.8, B_half + 0.82, y_deck + 0.05)[0], bp(1.8, B_half + 0.82, y_deck + 0.05)[2]
    gy_end_ground = sc.ground_y(gx1, gz1)
    y_g1 = max(y_deck + 0.04, gy_end_ground + 0.14)
    # ramp deck (0.9m wide)
    rdx, rdz = gx1 - gx0, gz1 - gz0
    rlen = math.hypot(rdx, rdz) or 1.0
    rpx, rpz = -rdz / rlen * 0.45, rdx / rlen * 0.45
    quad_w((gx0 - rpx, y_deck + 0.06, gz0 - rpz), (gx0 + rpx, y_deck + 0.06, gz0 + rpz),
           (gx1 + rpx, y_g1, gz1 + rpz), (gx1 - rpx, y_g1, gz1 - rpz),
           "GalvSteelDE", uv_scale=1.0)
    # gangway side stringers & railings
    for sgn in (-1.0, 1.0):
        pa = (gx0 + sgn * rpx, y_deck + 0.05, gz0 + sgn * rpz)
        pb = (gx1 + sgn * rpx, y_g1, gz1 + sgn * rpz)
        add_beam_world(sc, pa, pb, half_w=0.035, mat="DarkMetalFrameDE", half_h=0.06)
        add_beam_world(sc, (pa[0], pa[1] + 0.95, pa[2]), (pb[0], pb[1] + 0.95, pb[2]),
                       half_w=0.030, mat="DarkMetalFrameDE", half_h=0.030)
        for tt in (0.33, 0.66):
            mx = pa[0] + (pb[0] - pa[0]) * tt
            my = pa[1] + (pb[1] - pa[1]) * tt
            mz = pa[2] + (pb[2] - pa[2]) * tt
            add_beam_world(sc, (mx, my, mz), (mx, my + 0.95, mz), half_w=0.03, mat="DarkMetalFrameDE", half_h=0.03)
    # gangway landing support post into ground/quay at shore side
    add_world_box(sc, gx1 - 0.35, y_g1 - 1.2, gz1 - 0.35, gx1 + 0.35, y_g1 - 0.1, gz1 + 0.35, "concrete_conc")

    # ------------------------------------------------------------------
    # Cycle 3 barge superstructure & hull upgrades:
    #   - weathered hull streaks + scum stripe above boot stripe
    #   - 4 red lifebuoy rings with white bands on cabin/bridge walls
    #   - 2 timber deck benches + storage locker on aft deck
    #   - bow & stern mooring lines to quay bollards with realistic sag
    #   - MVZ MS FULDA signboards on quay-facing cabin & stern transom
    #   - ventilation grilles, water hatch & stern flag mast
    # ------------------------------------------------------------------
    # Weathered hull patches / rust streaks on both sides (subtle dark oxidation)
    for (ua, ub, y_top) in ((-7.6, -6.3, 137.68), (-2.10, -0.85, 137.62), (2.45, 3.70, 137.68),
                            (-9.5, -8.35, 137.60), (5.20, 6.35, 137.66)):
        for side in (1.0, -1.0):
            w_a = B_half * 1.03
            quad_w(bp(ua, side * w_a, 137.24), bp(ub, side * w_a, 137.24),
                   bp(ub, side * w_a, y_top), bp(ua, side * w_a, y_top),
                   "BargeRustDE", uv_scale=1.2)
    # Narrow waterline scum/weathered band just above boot stripe
    for side in (1.0, -1.0):
        quad_w(bp(-9.4, side * B_half * 1.028, 137.22), bp(9.6, side * B_half * 1.028, 137.22),
               bp(9.6, side * B_half * 1.028, 137.27), bp(-9.4, side * B_half * 1.028, 137.27),
               "BargeRustDE", uv_scale=1.0)

    def add_lifebuoy(u_m, v_m, y_m, face_normal):
        """Red lifebuoy ring (8-segment flat cylinder + white strap blocks) mounted on cabin wall."""
        px, py, pz = bp(u_m, v_m, y_m)
        lx, ly, lz = sc.to_local(px, py, pz)
        # local offset perpendicular to wall along face_normal (in barge frame: 'u' or 'v')
        ox_w = (cs if face_normal == "u" else -sn) * 0.06
        oz_w = (sn if face_normal == "u" else cs) * 0.06
        lx2, ly2, lz2 = sc.to_local(px + ox_w, py, pz + oz_w)
        # Outer red ring body (short fat cylinder pointing horizontally)
        ux_l, uy_l, uz_l = cs, 0.0, sn  # along barge length u
        vx_l, vy_l, vz_l = -sn, 0.0, cs  # across barge width v
        if face_normal == "v":
            axis = (0.0, ux_l, uz_l) if abs(sn) > 0.5 else (1.0, 0.0, 0.0)
        else:
            axis = (vx_l, 0.0, vz_l) if abs(sn) > 0.5 else (0.0, 0.0, 1.0)
        # Build 8-sided torus-like ring in local XZ plane aligned to wall plane
        R_out, R_in, th = 0.36, 0.20, 0.055
        # Wall tangent direction in world XZ
        if face_normal == "v":
            tx, tz = cs, sn  # tangent along u
            nxw, nzw = -sn, cs  # wall outward normal
        else:
            tx, tz = -sn, cs  # tangent along v
            nxw, nzw = cs, sn
        # Clamp outward normal sign so it points away from cabin
        # (v==+2.10 -> +v is outward; u==-10.2 -> -u is outward)
        if face_normal == "v":
            if (v_m < 0):
                nxw, nzw = -nxw, -nzw
        else:
            if (v_m > 0):
                nxw, nzw = -nxw, -nzw
        n_seg = 8
        for seg_i in range(n_seg):
            a0 = 2.0 * math.pi * seg_i / n_seg
            a1 = 2.0 * math.pi * (seg_i + 1) / n_seg
            am = 0.5 * (a0 + a1)
            # chord center & width
            c_a = (math.cos(a0), math.sin(a0))
            c_b = (math.cos(a1), math.sin(a1))
            # Ring built as 8 small tilted quads around circumference using outer/inner radius
            p_ao = (px + tx * (R_out * c_a[0]) + nxw * 0.08, py + R_out * c_a[1], pz + tz * (R_out * c_a[0]) + nzw * 0.08)
            p_bo = (px + tx * (R_out * c_b[0]) + nxw * 0.08, py + R_out * c_b[1], pz + tz * (R_out * c_b[0]) + nzw * 0.08)
            p_ai = (px + tx * (R_in * c_a[0]) + nxw * 0.08, py + R_in * c_a[1], pz + tz * (R_in * c_a[0]) + nzw * 0.08)
            p_bi = (px + tx * (R_in * c_b[0]) + nxw * 0.08, py + R_in * c_b[1], pz + tz * (R_in * c_b[0]) + nzw * 0.08)
            p_ao2 = (p_ao[0] + nxw * 0.05, p_ao[1], p_ao[2] + nzw * 0.05)
            p_bo2 = (p_bo[0] + nxw * 0.05, p_bo[1], p_bo[2] + nzw * 0.05)
            p_ai2 = (p_ai[0] + nxw * 0.05, p_ai[1], p_ai[2] + nzw * 0.05)
            p_bi2 = (p_bi[0] + nxw * 0.05, p_bi[1], p_bi[2] + nzw * 0.05)
            ring_mat = "WhiteFrameDE" if seg_i in (1, 5) else "BargeLifebuoyDE"
            quad_w(p_ao, p_bo, p_bo2, p_ao2, ring_mat, uv_scale=1.0)
            quad_w(p_ai2, p_bi2, p_bi, p_ai, ring_mat, uv_scale=1.0)

    # 4 lifebuoys: quay-facing cabin (+v), harbor basin side (-v), wheelhouse (+v), bow bulwark (-v)
    add_lifebuoy(-6.2, 2.13, y_c0 + 1.55, "v")
    add_lifebuoy(1.4, 2.13, y_c0 + 1.55, "v")
    add_lifebuoy(-1.8, -2.13, y_c0 + 1.55, "v")
    add_lifebuoy(6.2, 1.50, y_c0 + 2.10, "v")

    # Timber deck benches & storage chest on aft deck (stern area u -9.8..-8.35)
    for bench_v in (-1.15, 1.05):
        u_b0, u_b1 = -9.75, -8.75
        # seat slab
        quad_w(bp(u_b0, bench_v - 0.26, y_deck + 0.48), bp(u_b1, bench_v - 0.26, y_deck + 0.48),
               bp(u_b1, bench_v + 0.26, y_deck + 0.48), bp(u_b0, bench_v + 0.26, y_deck + 0.48),
               "BargeTimberDE")
        quad_w(bp(u_b0, bench_v - 0.26, y_deck + 0.43), bp(u_b1, bench_v - 0.26, y_deck + 0.43),
               bp(u_b1, bench_v - 0.26, y_deck + 0.48), bp(u_b0, bench_v - 0.26, y_deck + 0.48),
               "BargeTimberDE")
        # backrest facing stern
        quad_w(bp(u_b0 - 0.06, bench_v - 0.26, y_deck + 0.48), bp(u_b0 - 0.06, bench_v + 0.26, y_deck + 0.48),
               bp(u_b0 - 0.06, bench_v + 0.26, y_deck + 0.92), bp(u_b0 - 0.06, bench_v - 0.26, y_deck + 0.92),
               "BargeTimberDE")
        # dark metal frame legs
        for ul in (u_b0 + 0.12, u_b1 - 0.12):
            for vl in (bench_v - 0.22, bench_v + 0.22):
                px, _, pz = bp(ul, vl, y_deck + 0.03)
                add_world_box(sc, px - 0.035, y_deck + 0.03, pz - 0.035,
                              px + 0.035, y_deck + 0.46, pz + 0.035, "DarkMetalFrameDE")
    # Aft deck storage/engine locker box
    cabin_box(-9.85, -8.85, -0.28, 0.28, y_deck + 0.04, y_deck + 0.78, "BargeCabinWhiteDE")
    cabin_box(-9.92, -8.78, -0.34, 0.34, y_deck + 0.78, y_deck + 0.87, "DarkMetalFrameDE")

    # Cabin ventilation louvre grilles & portholes on lower band
    for side in (1.0, -1.0):
        vv = side * 2.11
        for u_g in (-7.1, -2.9, 0.6, 3.1):
            quad_w(bp(u_g - 0.42, vv, y_c0 + 0.34), bp(u_g + 0.42, vv, y_c0 + 0.34),
                   bp(u_g + 0.42, vv, y_c0 + 0.74), bp(u_g - 0.42, vv, y_c0 + 0.74),
                   "DarkMetalFrameDE")
            for sl in range(3):
                sy = y_c0 + 0.42 + sl * 0.11
                quad_w(bp(u_g - 0.38, vv + side * 0.015, sy), bp(u_g + 0.38, vv + side * 0.015, sy),
                       bp(u_g + 0.38, vv + side * 0.015, sy + 0.04), bp(u_g - 0.38, vv + side * 0.015, sy + 0.04),
                       "GalvSteelDE")

    # MVZ MS FULDA nameplates (navy signboard with crisp white lettering)
    name_key = sc.mat_bank.make_shop_sign_tex("MVZ MS FULDA", bg_rgb=(16, 42, 82), fg_rgb=(248, 248, 242))
    # Quay-facing cabin band between windows near entrance gangway (u 0.95..3.65)
    add_sign_quad_world(sc, bp(0.95, 2.14, y_c0 + 0.38), bp(3.65, 2.14, y_c0 + 0.38),
                        bp(3.65, 2.14, y_c0 + 0.88), bp(0.95, 2.14, y_c0 + 0.88), name_key)
    # Stern transom nameplate
    add_sign_quad_world(sc, bp(-10.23, -1.25, y_deck - 0.42), bp(-10.23, 1.25, y_deck - 0.42),
                        bp(-10.23, 1.25, y_deck - 0.02), bp(-10.23, -1.25, y_deck - 0.02), name_key)
    # Bridge front nameplate above windshields
    add_sign_quad_world(sc, bp(4.52, -1.08, y_w1 - 0.62), bp(4.52, 1.08, y_w1 - 0.62),
                        bp(4.52, 1.08, y_w1 - 0.22), bp(4.52, -1.08, y_w1 - 0.22), name_key)

    # Stern flag mast with small red/white pennant
    sf0 = bp(-9.95, 1.75, y_deck + 0.03)
    sf1 = bp(-9.95, 1.75, y_deck + 2.05)
    add_beam_world(sc, sf0, sf1, half_w=0.026, mat="GalvSteelDE", half_h=0.026)
    p0_f = bp(-9.95, 1.75, y_deck + 1.86)
    p1_f = bp(-8.95, 1.75, y_deck + 1.76)
    p2_f = bp(-8.95, 1.75, y_deck + 1.48)
    p3_f = bp(-9.95, 1.75, y_deck + 1.60)
    quad_w(p0_f, p1_f, p2_f, p3_f, "AwningRedDE")
    quad_w(p0_f, p1_f, p2_f, p3_f, "AwningRedDE")

    # Bow & stern mooring lines from bollards to shore quay bollards (with sag) aligned to flush chine quay
    qb_pts = [bp(8.8, B_half + 0.65, y_deck), bp(-9.0, B_half + 0.62, y_deck), bp(0.2, B_half + 0.68, y_deck)]
    for p_q in qb_pts:
        bx_q, bz_q = p_q[0], p_q[2]
        if is_clear(sc, bx_q, bz_q, pad=0.55, min_y=137.55):
            gyb = sc.ground_y(bx_q, bz_q)
            lx, ly, lz = sc.to_local(bx_q, gyb, bz_q)
            sc.mesh.add_cylinder_world(lx, ly, lz - 1.4, lz + 0.46, 0.14, "DarkMetalFrameDE", segs=6, cap_top=True)
            sc.mesh.add_cylinder_world(lx, ly, lz + 0.34, lz + 0.48, 0.22, "DarkMetalFrameDE", segs=6, cap_top=True)
    qb_bow = bp(8.8, B_half + 0.65, y_deck)
    qb_stern = bp(-9.0, B_half + 0.62, y_deck)
    qb_mid = bp(0.2, B_half + 0.68, y_deck)
    # Mooring line segments (short taut lines across 0.5m gap to flush quay bollards)
    m_pairs = [
        (bp(8.9, B_half * 0.88, y_deck + 0.44), (qb_bow[0], sc.ground_y(qb_bow[0], qb_bow[2]) + 0.42, qb_bow[2]), 0.14),
        (bp(-9.4, B_half * 0.88, y_deck + 0.44), (qb_stern[0], sc.ground_y(qb_stern[0], qb_stern[2]) + 0.42, qb_stern[2]), 0.16),
        (bp(0.0, B_half * 0.88, y_deck + 0.44), (qb_mid[0], sc.ground_y(qb_mid[0], qb_mid[2]) + 0.42, qb_mid[2]), 0.12),
    ]
    for p_a, p_b, sag in m_pairs:
        mx = 0.5 * (p_a[0] + p_b[0])
        my = min(p_a[1], p_b[1]) - sag
        mz = 0.5 * (p_a[2] + p_b[2])
        add_beam_world(sc, p_a, (mx, my, mz), half_w=0.030, mat="CatenaryWireDE", half_h=0.030)
        add_beam_world(sc, (mx, my, mz), p_b, half_w=0.030, mat="CatenaryWireDE", half_h=0.030)


def add_riverfront_cafe_terrace(sc, block_box, gt):
    """Cycle 3: Riverfront cafe terrace on the open east harbor plaza facing the
    MS Fulda barge and harbor basin (x 7792..7804.8, z -7068.5..-7076.8):
    terrain-conformed timber deck pad, low steel barrier rail along water edge,
    3 large canvas parasols, 7 bistro tables & 14 chairs, CAFE FULDA kiosk hut
    with serving hatch & awning, A-frame menu board and flanking planters.
    Strictly avoids FSB asphalt, water (<137.68) and building footprints."""
    bx0, bx1, bz0, bz1 = block_box
    bld_polys = [b["polygon_world"] for b in gt["buildings"]]

    def in_bld_pad(x, z, pad=0.6):
        for poly in bld_polys:
            xs = [p[0] for p in poly]
            zs = [p[1] for p in poly]
            if min(xs) - pad <= x <= max(xs) + pad and min(zs) - pad <= z <= max(zs) + pad:
                if pt_in_poly_xz(x, z, poly):
                    return True
        return False

    def usable(x, z, pad=0.35, min_y=137.68):
        if not (bx0 + 2.5 <= x <= bx1 - 2.5 and bz0 + 2.5 <= z <= bz1 - 2.5):
            return False
        if sc.fsb.has_asphalt(x, z) or sc.ground_y(x, z) < min_y or in_bld_pad(x, z, 0.9):
            return False
        if not is_clear(sc, x, z, pad=pad, min_y=min_y):
            return False
        for a in range(0, 360, 45):
            ax = x + pad * 0.707 * math.cos(math.radians(a))
            az = z + pad * 0.707 * math.sin(math.radians(a))
            if in_bld_pad(ax, az, 0.4):
                return False
        return True

    # 1) Low terrain-conformed timber deck pad on east harbor plaza
    deck_x0, deck_x1 = 7792.4, 7804.8
    deck_z0, deck_z1 = -7076.6, -7068.8
    nx_s, nz_s = 8, 5
    for ix in range(nx_s):
        for iz in range(nz_s):
            xa = deck_x0 + (deck_x1 - deck_x0) * ix / nx_s
            xb = deck_x0 + (deck_x1 - deck_x0) * (ix + 1) / nx_s
            za = deck_z0 + (deck_z1 - deck_z0) * iz / nz_s
            zb = deck_z0 + (deck_z1 - deck_z0) * (iz + 1) / nz_s
            qs = [(xa, za), (xb, za), (xb, zb), (xa, zb)]
            midx, midz = 0.5 * (xa + xb), 0.5 * (za + zb)
            if any(sc.fsb.has_asphalt(q[0], q[1]) or in_bld_pad(q[0], q[1], 0.3) for q in qs):
                continue
            if any(sc.ground_y(q[0], q[1]) < 137.62 for q in qs):
                continue
            ys = [sc.ground_y(q[0], q[1]) + 0.075 for q in qs]
            lpts = [sc.to_local(qs[i][0], ys[i], qs[i][1]) for i in range(4)]
            sc.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], "CafeTimberDE", uv_scale=0.8, force_up=True)
            # dark support skirt on water-facing south edge (iz==0) and side edges
            if iz == 0:
                la, lb = lpts[0], lpts[1]
                sc.mesh.add_quad_auto_uv((la[0], la[1] - 0.55, la[2]), (lb[0], lb[1] - 0.55, lb[2]),
                                         lb, la, "plinth_dark_de", uv_scale=1.0)
            if ix == 0:
                la, lb = lpts[3], lpts[0]
                sc.mesh.add_quad_auto_uv((lb[0], lb[1] - 0.45, lb[2]), (la[0], la[1] - 0.45, la[2]),
                                         la, lb, "plinth_dark_de", uv_scale=1.0)
            if ix == nx_s - 1:
                la, lb = lpts[1], lpts[2]
                sc.mesh.add_quad_auto_uv((la[0], la[1] - 0.45, la[2]), (lb[0], lb[1] - 0.45, lb[2]),
                                         lb, la, "plinth_dark_de", uv_scale=1.0)

    # 2) Low steel bistro barrier posts & double rails along water edge & plaza sides
    rail_paths = [
        [(7792.8, -7076.2), (7804.4, -7076.2)],      # water-facing south edge
        [(7792.8, -7076.2), (7792.8, -7069.0)],      # west side facing barge
        [(7804.4, -7076.2), (7804.4, -7069.2)],      # east side
    ]
    for rpath in rail_paths:
        for i in range(len(rpath) - 1):
            ax, az = rpath[i]
            bx, bz = rpath[i + 1]
            segL = math.hypot(bx - ax, bz - az)
            n_p = max(2, int(round(segL / 2.2)))
            prev_pt = None
            for k in range(n_p + 1):
                t = k / float(n_p)
                px, pz = ax + (bx - ax) * t, az + (bz - az) * t
                if not usable(px, pz, pad=0.22, min_y=137.60):
                    prev_pt = None
                    continue
                gy = sc.ground_y(px, pz)
                lx, ly, lz = sc.to_local(px, gy, pz)
                sc.mesh.add_cylinder_world(lx, ly, lz - 0.45, lz + 1.02, 0.032, "CafeBistroDarkDE", segs=5, cap_top=True)
                cur_pt = (px, gy, pz)
                if prev_pt is not None:
                    add_beam_world(sc, (prev_pt[0], prev_pt[1] + 0.96, prev_pt[2]),
                                   (cur_pt[0], cur_pt[1] + 0.96, cur_pt[2]),
                                   half_w=0.028, mat="CafeBistroDarkDE", half_h=0.028)
                    add_beam_world(sc, (prev_pt[0], prev_pt[1] + 0.48, prev_pt[2]),
                                   (cur_pt[0], cur_pt[1] + 0.48, cur_pt[2]),
                                   half_w=0.020, mat="CafeBistroDarkDE", half_h=0.020)
                prev_pt = cur_pt

    # 3) Large canvas cafe parasols / umbrellas (octagonal cones)
    parasols = [
        (7795.2, -7073.8, "CafeCanvasGreenDE", 1.52),
        (7798.6, -7073.6, "CafeCanvasCreamDE", 1.58),
        (7802.0, -7073.8, "CafeCanvasGreenDE", 1.50),
        (7795.4, -7070.8, "CafeCanvasCreamDE", 1.45),
        (7801.8, -7070.8, "CafeCanvasGreenDE", 1.45),
    ]
    for (px, pz, pmat, rad) in parasols:
        if not usable(px, pz, pad=0.95, min_y=137.68):
            continue
        gy = sc.ground_y(px, pz) + 0.08
        lx, ly, lz = sc.to_local(px, gy, pz)
        sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.10, 0.40, "concrete_conc", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(lx, ly, lz, lz + 2.62, 0.040, "CafeBistroDarkDE", segs=6, cap_top=True)
        apex_w = (px, gy + 2.90, pz)
        ring_w = []
        for k in range(8):
            aa = 2.0 * math.pi * k / 8.0
            ring_w.append((px + rad * math.cos(aa), gy + 2.30, pz + rad * math.sin(aa)))
        la = sc.to_local(*apex_w)
        lring = [sc.to_local(*p) for p in ring_w]
        for k in range(8):
            kn = (k + 1) % 8
            sc.mesh.add_tri_world(lring[k], lring[kn], la, pmat)
            sc.mesh.add_tri_world(lring[kn], lring[k], la, pmat)
        # hanging valance skirt
        for k in range(8):
            kn = (k + 1) % 8
            p0, p1 = ring_w[k], ring_w[kn]
            l0 = sc.to_local(p0[0], p0[1], p0[2])
            l1 = sc.to_local(p1[0], p1[1], p1[2])
            l2 = scene_local_y(l1, -0.19)
            l3 = scene_local_y(l0, -0.19)
            sc.mesh.add_quad_auto_uv(l0, l1, l2, l3, pmat, uv_scale=1.0)
            sc.mesh.add_quad_auto_uv(l3, l2, l1, l0, pmat, uv_scale=1.0)

    # 4) Bistro tables & cafe chairs (7 tables, 14 chairs)
    table_pts = [
        (7795.2, -7073.8), (7798.6, -7073.6), (7802.0, -7073.8),
        (7795.4, -7070.6), (7798.6, -7070.4), (7801.8, -7070.6),
        (7798.8, -7075.4),
    ]
    for ti, (tx, tz) in enumerate(table_pts):
        if not usable(tx, tz, pad=0.55, min_y=137.68):
            continue
        gy = sc.ground_y(tx, tz) + 0.08
        lx, ly, lz = sc.to_local(tx, gy, tz)
        sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.72, 0.035, "CafeBistroDarkDE", segs=6, cap_top=True)
        sc.mesh.add_cylinder_world(lx, ly, lz - 0.03, lz + 0.03, 0.23, "CafeBistroDarkDE", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(lx, ly, lz + 0.70, lz + 0.74, 0.36, "CafeTimberDE", segs=8, cap_top=True)
        ang0 = 0.55 + ti * 1.15
        for c_sgn in (-1.0, 1.0):
            aa = ang0 + (0.5 * math.pi if c_sgn > 0 else -0.5 * math.pi)
            cx_ch = tx + 0.56 * math.cos(aa)
            cz_ch = tz + 0.56 * math.sin(aa)
            if not usable(cx_ch, cz_ch, pad=0.25, min_y=137.62):
                continue
            gyc = sc.ground_y(cx_ch, cz_ch) + 0.08
            add_world_box(sc, cx_ch - 0.20, gyc + 0.42, cz_ch - 0.20, cx_ch + 0.20, gyc + 0.47, cz_ch + 0.20, "CafeTimberDE")
            bx_ch = cx_ch + 0.19 * math.cos(aa)
            bz_ch = cz_ch + 0.19 * math.sin(aa)
            add_world_box(sc, bx_ch - 0.19, gyc + 0.47, bz_ch - 0.19, bx_ch + 0.19, gyc + 0.88, bz_ch + 0.19, "CafeBistroDarkDE")
            for dx_l in (-0.16, 0.16):
                for dz_l in (-0.16, 0.16):
                    add_world_box(sc, cx_ch + dx_l - 0.02, gyc, cz_ch + dz_l - 0.02,
                                  cx_ch + dx_l + 0.02, gyc + 0.43, cz_ch + dz_l + 0.02, "CafeBistroDarkDE")

    # 5) Compact CAFE FULDA espresso kiosk hut on east side of terrace
    kx0, kx1 = 7802.6, 7804.6
    kz0, kz1 = -7070.6, -7069.2
    if all(usable(px, pz, pad=0.30, min_y=137.66) for px in (kx0, kx1) for pz in (kz0, kz1)):
        gy_k = sc.ground_y(0.5 * (kx0 + kx1), 0.5 * (kz0 + kz1))
        add_world_box(sc, kx0, gy_k - 0.5, kz0, kx1, gy_k + 0.22, kz1, "concrete_conc")
        add_world_box(sc, kx0 + 0.06, gy_k + 0.22, kz0 + 0.06, kx1 - 0.06, gy_k + 2.48, kz1 - 0.06, "CafeBistroDarkDE")
        add_world_box(sc, kx0 - 0.10, gy_k + 2.48, kz0 - 0.10, kx1 + 0.10, gy_k + 2.66, kz1 + 0.10, "CafeCanvasCreamDE")
        # timber bar counter along west face (facing harbor/barge)
        add_world_box(sc, kx0 - 0.26, gy_k + 1.02, kz0 + 0.12, kx0 + 0.05, gy_k + 1.09, kz1 - 0.12, "CafeTimberDE")
        # THA7 serving hatch window on west face
        la = sc.to_local(kx0 + 0.04, gy_k + 1.18, kz0 + 0.20)
        lb = sc.to_local(kx0 + 0.04, gy_k + 2.18, kz1 - 0.20)
        sc.mesh.add_quad_auto_uv(la, lb, (lb[0] + 0.02, lb[1] + 0.05, lb[2]), (la[0] + 0.02, la[1] + 0.05, la[2]),
                                 "THA7WindowAtlasDE", uv_scale=1.0)
        sc.mesh.add_quad_auto_uv((la[0] + 0.02, la[1] + 0.05, la[2]), (lb[0] + 0.02, lb[1] + 0.05, lb[2]), lb, la,
                                 "THA7WindowAtlasDE", uv_scale=1.0)
        # projecting green canvas awning over hatch
        add_world_box(sc, kx0 - 0.72, gy_k + 2.24, kz0 + 0.12, kx0 + 0.06, gy_k + 2.32, kz1 - 0.12, "CafeCanvasGreenDE")
        # kiosk rooftop sign "CAFE FULDA" facing west toward barge (exact 0..1 UVs, double-sided)
        k_sign = sc.mat_bank.make_shop_sign_tex("CAFE FULDA", bg_rgb=(22, 62, 38), fg_rgb=(248, 244, 230))
        add_sign_quad_world(
            sc,
            (kx0 - 0.06, gy_k + 2.66, kz1 + 0.04),
            (kx0 - 0.06, gy_k + 2.66, kz0 - 0.04),
            (kx0 - 0.06, gy_k + 3.04, kz0 - 0.04),
            (kx0 - 0.06, gy_k + 3.04, kz1 + 0.04),
            k_sign,
        )
        add_world_box(sc, kx0 - 0.04, gy_k + 2.66, kz0 - 0.02, kx0, gy_k + 3.04, kz1 + 0.02, "CafeCanvasGreenDE")

    # A-frame menu board near deck entrance
    m_x, m_z = 7792.0, -7070.0
    if usable(m_x, m_z, pad=0.35, min_y=137.66):
        gym = sc.ground_y(m_x, m_z) + 0.08
        add_world_box(sc, m_x - 0.26, gym, m_z - 0.06, m_x + 0.26, gym + 0.96, m_z + 0.06, "CafeTimberDE")
        add_world_box(sc, m_x - 0.20, gym + 0.20, m_z - 0.07, m_x + 0.20, gym + 0.84, m_z + 0.07, "CafeBistroDarkDE")


def scene_local_y(lpt, dy):
    return (lpt[0], lpt[1] + dy, lpt[2])


def add_parked_car(sc, cx, cz, yaw_deg=0.0, paint_mat="CarPaintSilverDE",
                   kind="sedan", s=1.0, base_y=None):
    """Cycle 5 flush-seated 3D parked car with terrain slope pitch/roll, clean dark reflective
    automotive glass (CarGlassDarkDE) framed by body pillars, curved wheel-arch fender trim,
    10-sided tires with dark inner dish + 5-spoke CarAlloyRimDE rims, windshield wipers,
    side mirror pods, bumpers, grille, lights, EU plates & roof antenna. Zero levitation/float."""
    gy_c = sc.ground_y(cx, cz)
    gy = gy_c if base_y is None else float(base_y)
    r_y = math.radians(yaw_deg)
    cs, sn = math.cos(r_y), math.sin(r_y)

    if base_y is not None:
        slope_u, slope_v = 0.0, 0.0
    else:
        du_s = 1.9 * s
        dv_s = 0.82 * s
        gy_f = sc.ground_y(cx + du_s * cs, cz + du_s * sn)
        gy_r = sc.ground_y(cx - du_s * cs, cz - du_s * sn)
        gy_l = sc.ground_y(cx + dv_s * sn, cz - dv_s * cs)
        gy_rt = sc.ground_y(cx - dv_s * sn, cz + dv_s * cs)
        slope_u = max(-0.14, min(0.14, (gy_f - gy_r) / (2.0 * du_s)))
        slope_v = max(-0.10, min(0.10, (gy_l - gy_rt) / (2.0 * dv_s)))
        gy = gy_c + 0.055 * s

    def lp(u, v, y_off):
        wx = cx + (u * cs - v * sn) * s
        wz = cz + (u * sn + v * cs) * s
        wy = gy + y_off * s + (u * slope_u + v * slope_v) * s
        return sc.to_local(wx, wy, wz)

    def emit_box_uv(u0, u1, v0, v1, y0, y1, mat, single_sided=True):
        p000 = lp(u0, v0, y0); p100 = lp(u1, v0, y0); p110 = lp(u1, v1, y0); p010 = lp(u0, v1, y0)
        p001 = lp(u0, v0, y1); p101 = lp(u1, v0, y1); p111 = lp(u1, v1, y1); p011 = lp(u0, v1, y1)
        for quad in (
            (p001, p101, p111, p011),  # top
            (p000, p100, p101, p001),  # -v
            (p110, p010, p011, p111),  # +v
            (p010, p000, p001, p011),  # -u
            (p100, p110, p111, p101),  # +u
        ):
            sc.mesh.add_quad_auto_uv(quad[0], quad[1], quad[2], quad[3], mat, uv_scale=1.0)
            if not single_sided:
                sc.mesh.add_quad_auto_uv(quad[3], quad[2], quad[1], quad[0], mat, uv_scale=1.0)

    def emit_car_quad(w_a, w_b, w_c, w_d, mat, double=True):
        la, lb, lc, ld = lp(*w_a), lp(*w_b), lp(*w_c), lp(*w_d)
        if mat in ("THA7WindowAtlasDE", "CarGlassDarkDE") and not double:
            idxs = [sc.mesh.add_vert(*p) for p in (la, lb, lc, ld)]
            sc.mesh.add_face(idxs, mat, uvs=[(0.06, 0.05), (0.44, 0.05), (0.44, 0.95), (0.06, 0.95)], smooth=False)
        else:
            sc.mesh.add_quad_auto_uv(la, lb, lc, ld, mat, uv_scale=1.0)
            if double:
                sc.mesh.add_quad_auto_uv(ld, lc, lb, la, mat, uv_scale=1.0)

    L = 4.35 if kind != "hatch" else 4.05
    W = 1.80 if kind != "suv" else 1.88
    hb = 0.78 if kind != "suv" else 0.94
    hl = L * 0.5
    hw = W * 0.5
    w_r = 0.31 if kind != "suv" else 0.35
    # Lower chassis / body shell
    emit_box_uv(-hl, hl, -hw * 0.94, hw * 0.94, 0.23, 0.33, "TireRubberDE")
    emit_box_uv(-hl * 0.98, hl * 0.98, -hw, hw, 0.30, hb, paint_mat)
    # Wheel-arch dark recesses + sculpted arch fender flares & side rocker trim strip
    for wu in (-hl * 0.60, hl * 0.58):
        for wv in (-hw, hw):
            sgn = 1.0 if wv > 0 else -1.0
            # Dark inner wheel-well liner
            emit_car_quad(
                (wu - 0.43, wv + sgn * 0.012, 0.29),
                (wu + 0.43, wv + sgn * 0.012, 0.29),
                (wu + 0.43, wv + sgn * 0.012, 0.67),
                (wu - 0.43, wv + sgn * 0.012, 0.67),
                "TireRubberDE",
            )
            # Painted 3D wheel-arch lip trim framing top/sides of wheel well
            lip_d = 0.032
            emit_car_quad((wu - 0.46, wv + sgn * lip_d, 0.67), (wu + 0.46, wv + sgn * lip_d, 0.67),
                          (wu + 0.42, wv + sgn * lip_d, 0.72), (wu - 0.42, wv + sgn * lip_d, 0.72), "TireRubberDE")
            for u_sg in (-0.45, 0.45):
                emit_car_quad((wu + u_sg - 0.04, wv + sgn * lip_d, 0.48), (wu + u_sg + 0.04, wv + sgn * lip_d, 0.48),
                              (wu + u_sg + 0.04, wv + sgn * lip_d, 0.70), (wu + u_sg - 0.04, wv + sgn * lip_d, 0.70), "TireRubberDE")
    # Side rocker skirt molding between front and rear wheels
    for wv in (-hw, hw):
        sgn = 1.0 if wv > 0 else -1.0
        emit_car_quad((-hl * 0.34, wv + sgn * 0.022, 0.25), (hl * 0.32, wv + sgn * 0.022, 0.25),
                      (hl * 0.32, wv + sgn * 0.022, 0.37), (-hl * 0.34, wv + sgn * 0.022, 0.37), "DarkMetalFrameDE")
    # 4 wheels: 10-sided tire cylinder + dark rim dish + 5-spoke alloy rim star
    for wu in (-hl * 0.60, hl * 0.58):
        for wv in (-(hw - 0.085), (hw - 0.085)):
            wcx, wcz = cx + (wu * cs - wv * sn) * s, cz + (wu * sn + wv * cs) * s
            w_gy = sc.ground_y(wcx, wcz) if base_y is None else float(base_y)
            y_w_bot = w_gy - 0.025
            y_w_top = w_gy + w_r * 1.96
            lw = sc.to_local(wcx, y_w_bot, wcz)
            sc.mesh.add_cylinder_world(lw[0], lw[1], lw[2], sc.to_local(wcx, y_w_top, wcz)[2],
                                       w_r * s * 0.94, "TireRubberDE", segs=10, cap_top=True, cap_bottom=True)
            # Outer sidewall face alloy rim
            out_v = wv + (0.088 if wv > 0 else -0.088)
            r_rim = w_r * 0.62
            # Dark recessed dish
            emit_car_quad((wu - r_rim, out_v, 0.335 - r_rim),
                          (wu + r_rim, out_v, 0.335 - r_rim),
                          (wu + r_rim, out_v, 0.335 + r_rim),
                          (wu - r_rim, out_v, 0.335 + r_rim), "DarkMetalFrameDE")
            # Alloy rim outer ring (4 bars forming square/octagonal rim frame) + center hub cap
            emit_car_quad((wu - r_rim * 0.74, out_v + (0.006 if wv > 0 else -0.006), 0.335 - r_rim * 0.74),
                          (wu + r_rim * 0.74, out_v + (0.006 if wv > 0 else -0.006), 0.335 - r_rim * 0.74),
                          (wu + r_rim * 0.74, out_v + (0.006 if wv > 0 else -0.006), 0.335 + r_rim * 0.74),
                          (wu - r_rim * 0.74, out_v + (0.006 if wv > 0 else -0.006), 0.335 + r_rim * 0.74), "CarAlloyRimDE")
            emit_car_quad((wu - r_rim * 0.50, out_v + (0.012 if wv > 0 else -0.012), 0.335 - r_rim * 0.50),
                          (wu + r_rim * 0.50, out_v + (0.012 if wv > 0 else -0.012), 0.335 - r_rim * 0.50),
                          (wu + r_rim * 0.50, out_v + (0.012 if wv > 0 else -0.012), 0.335 + r_rim * 0.50),
                          (wu - r_rim * 0.50, out_v + (0.012 if wv > 0 else -0.012), 0.335 + r_rim * 0.50), "DarkMetalFrameDE")
            emit_car_quad((wu - 0.07, out_v + (0.018 if wv > 0 else -0.018), 0.335 - 0.07),
                          (wu + 0.07, out_v + (0.018 if wv > 0 else -0.018), 0.335 - 0.07),
                          (wu + 0.07, out_v + (0.018 if wv > 0 else -0.018), 0.335 + 0.07),
                          (wu - 0.07, out_v + (0.018 if wv > 0 else -0.018), 0.335 + 0.07), "CarAlloyRimDE")

    # Upper greenhouse cabin (tapered roof + clean dark reflective glass + body pillars)
    if kind == "sedan":
        u_r0, u_r1 = -hl * 0.34, hl * 0.14
        u_c0, u_c1 = -hl * 0.48, hl * 0.34
    elif kind == "hatch":
        u_r0, u_r1 = -hl * 0.46, hl * 0.12
        u_c0, u_c1 = -hl * 0.60, hl * 0.32
    else:
        u_r0, u_r1 = -hl * 0.54, hl * 0.18
        u_c0, u_c1 = -hl * 0.68, hl * 0.36
    y_belt = hb
    y_roof = hb + (0.52 if kind != "suv" else 0.61)
    hw_r = hw * 0.78
    # Roof panel + sharkfin/rod antenna
    emit_car_quad((u_r0, -hw_r, y_roof), (u_r1, -hw_r, y_roof), (u_r1, hw_r, y_roof), (u_r0, hw_r, y_roof), paint_mat)
    sc.mesh.add_cylinder_world(*lp(u_r0 + 0.22, 0.0, y_roof)[:2],
                               lp(u_r0 + 0.22, 0.0, y_roof)[2],
                               lp(u_r0 + 0.30, 0.0, y_roof + 0.44)[2], 0.014, "DarkMetalFrameDE", segs=4, cap_top=True)
    # Clean dark reflective windshields (front & rear) with perimeter A/C pillars
    emit_car_quad((u_c1, -hw * 0.88, y_belt + 0.025), (u_c1, hw * 0.88, y_belt + 0.025),
                  (u_r1, hw_r * 0.94, y_roof - 0.035), (u_r1, -hw_r * 0.94, y_roof - 0.035), "CarGlassDarkDE")
    emit_car_quad((u_c0, -hw * 0.88, y_belt + 0.025), (u_c0, hw * 0.88, y_belt + 0.025),
                  (u_r0, hw_r * 0.94, y_roof - 0.035), (u_r0, -hw_r * 0.94, y_roof - 0.035), "CarGlassDarkDE")
    # Front & rear windshield A-pillar body strips + base trim
    for v_p in (-1.0, 1.0):
        emit_car_quad((u_c1, v_p * hw * 0.88, y_belt + 0.02), (u_c1, v_p * (hw * 0.88 + 0.09), y_belt + 0.02),
                      (u_r1, v_p * (hw_r * 0.94 + 0.08), y_roof - 0.02), (u_r1, v_p * hw_r * 0.94, y_roof - 0.02), paint_mat)
        emit_car_quad((u_c0, v_p * hw * 0.88, y_belt + 0.02), (u_c0, v_p * (hw * 0.88 + 0.09), y_belt + 0.02),
                      (u_r0, v_p * (hw_r * 0.94 + 0.08), y_roof - 0.02), (u_r0, v_p * hw_r * 0.94, y_roof - 0.02), paint_mat)
    # Side glass (2-pane per side with solid B-pillar) using CarGlassDarkDE
    u_mid = 0.5 * (u_c0 + u_c1)
    for v_side in (-1.0, 1.0):
        emit_car_quad((u_c0 + 0.06, v_side * hw * 0.93, y_belt + 0.025), (u_c1 - 0.06, v_side * hw * 0.93, y_belt + 0.025),
                      (u_r1, v_side * hw_r * 0.92, y_roof - 0.035), (u_r0, v_side * hw_r * 0.92, y_roof - 0.035), "CarGlassDarkDE")
        # A, B, C pillars framing side glass
        for pu0, pu1 in ((u_c0, u_c0 + 0.11), (u_mid - 0.055, u_mid + 0.055), (u_c1 - 0.10, u_c1)):
            emit_car_quad((pu0, v_side * (hw * 0.95 + 0.018), y_belt + 0.01),
                          (pu1, v_side * (hw * 0.95 + 0.018), y_belt + 0.01),
                          (pu1, v_side * (hw_r * 0.95 + 0.018), y_roof - 0.01),
                          (pu0, v_side * (hw_r * 0.95 + 0.018), y_roof - 0.01), paint_mat)
        # Side mirror pods
        emit_box_uv(u_c1 - 0.28, u_c1 - 0.09, v_side * (hw + 0.01), v_side * (hw + 0.15), y_belt + 0.03, y_belt + 0.16, "DarkMetalFrameDE")
    # Windshield wiper pair at lower edge of front windshield
    for vw_ in (-0.34, 0.28):
        emit_car_quad((u_c1 - 0.07, vw_ - 0.26, y_belt + 0.045), (u_c1 - 0.07, vw_ + 0.22, y_belt + 0.07),
                      (u_c1 - 0.05, vw_ + 0.22, y_belt + 0.11), (u_c1 - 0.05, vw_ - 0.26, y_belt + 0.085), "DarkMetalFrameDE")
    # Front & rear bumpers, grille, fog lights, headlights, taillights, EU plates
    emit_box_uv(hl - 0.04, hl + 0.08, -hw * 0.92, hw * 0.92, 0.25, 0.47, "DarkMetalFrameDE")
    emit_box_uv(-hl - 0.08, -hl + 0.04, -hw * 0.92, hw * 0.92, 0.25, 0.47, "DarkMetalFrameDE")
    # Front radiator grille + chrome surround strip
    emit_car_quad((hl + 0.008, -0.37, 0.50), (hl + 0.008, 0.37, 0.50),
                  (hl + 0.008, 0.35, hb - 0.08), (hl + 0.008, -0.35, hb - 0.08), "DarkMetalFrameDE")
    emit_car_quad((hl + 0.012, -0.34, 0.515), (hl + 0.012, 0.34, 0.515),
                  (hl + 0.012, 0.34, 0.535), (hl + 0.012, -0.34, 0.535), "CarAlloyRimDE")
    for v_h in (-1.0, 1.0):
        emit_car_quad((hl + 0.008, v_h * 0.54, 0.52), (hl + 0.008, v_h * 0.85, 0.52),
                      (hl + 0.008, v_h * 0.85, hb - 0.07), (hl + 0.008, v_h * 0.54, hb - 0.07), "WhiteFrameDE")
        emit_car_quad((hl + 0.085, v_h * 0.58, 0.30), (hl + 0.085, v_h * 0.84, 0.30),
                      (hl + 0.085, v_h * 0.84, 0.38), (hl + 0.085, v_h * 0.58, 0.38), "DarkMetalFrameDE")
        emit_car_quad((-hl - 0.008, v_h * 0.54, 0.54), (-hl - 0.008, v_h * 0.85, 0.54),
                      (-hl - 0.008, v_h * 0.85, hb - 0.07), (-hl - 0.008, v_h * 0.54, hb - 0.07), "AwningRedDE")
    # Front & rear EU license plates
    emit_car_quad((hl + 0.085, -0.26, 0.31), (hl + 0.085, 0.26, 0.31),
                  (hl + 0.085, 0.26, 0.43), (hl + 0.085, -0.26, 0.43), "WhiteFrameDE")
    emit_car_quad((-hl - 0.085, -0.26, 0.31), (-hl - 0.085, 0.26, 0.31),
                  (-hl - 0.085, 0.26, 0.43), (-hl - 0.085, -0.26, 0.43), "WhiteFrameDE")


def add_wheel_stop(sc, cx, cz, along_x=True, length=1.55, base_y=None):
    """Precast concrete parking wheel stop block with chamfered top & yellow reflector strip."""
    hx = length * 0.5 if along_x else 0.13
    hz = 0.13 if along_x else length * 0.5
    if base_y is None:
        gys = [sc.ground_y(cx + sx * hx, cz + sz * hz) for sx in (-1, 0, 1) for sz in (-1, 0, 1)]
        gy = sc.ground_y(cx, cz)
        y_bot = min(gys) - 0.10
    else:
        gy = float(base_y)
        y_bot = gy - 0.10
    add_world_box(sc, cx - hx, y_bot, cz - hz, cx + hx, gy + 0.11, cz + hz, "concrete_conc")
    # beveled top cap
    if along_x:
        add_world_box(sc, cx - hx * 0.90, gy + 0.11, cz - hz * 0.72, cx + hx * 0.90, gy + 0.145, cz + hz * 0.72, "granite_de")
        add_world_box(sc, cx - 0.28, gy + 0.115, cz - hz * 0.78, cx + 0.28, gy + 0.15, cz + hz * 0.78, "ParkLineYellowDE")
    else:
        add_world_box(sc, cx - hx * 0.72, gy + 0.11, cz - hz * 0.90, cx + hx * 0.72, gy + 0.145, cz + hz * 0.90, "granite_de")
        add_world_box(sc, cx - hx * 0.78, gy + 0.115, cz - 0.28, cx + hx * 0.78, gy + 0.15, cz + 0.28, "ParkLineYellowDE")


def add_parking_stall_markings(sc, x0, z0, x1, z1, bay_w=2.70, lines_along_z=True,
                               mat="ParkLineWhiteDE", base_y_fn=None, line_w=0.11):
    """Terrain-conformed painted parking stall separator lines + perimeter T-bars.
    Emits flush strips at +0.052m above local ground (strictly off GM_ASPHALT)."""
    def emit_paint_quad(pa, pb, pc, pd):
        qs = [pa, pb, pc, pd]
        if any(sc.fsb.has_asphalt(q[0], q[1]) for q in qs):
            return
        ys = [sc.ground_y(q[0], q[1]) + 0.052 for q in qs]
        if base_y_fn is not None:
            ys = [max(base_y_fn(q[0], q[1]) + 0.014, y) for q, y in zip(qs, ys)]
        lpts = [sc.to_local(q[0], ys[i], q[1]) for i, q in enumerate(qs)]
        sc.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], mat, uv_scale=0.6, force_up=True)

    if lines_along_z:
        span = abs(x1 - x0)
        n_bays = max(1, int(round(span / bay_w)))
        xs = min(x0, x1)
        dx = span / n_bays
        for k in range(n_bays + 1):
            lx = xs + k * dx
            if lx < min(x0, x1) + 0.15:
                lx = min(x0, x1) + line_w * 0.5 + 0.05
            elif lx > max(x0, x1) - 0.15:
                lx = max(x0, x1) - line_w * 0.5 - 0.05
            # subdivide along z every 1.2m for terrain conformity
            za, zb = min(z0, z1), max(z0, z1)
            n_sub = max(2, int(math.ceil((zb - za) / 1.2)))
            for s_i in range(n_sub):
                s0 = za + (zb - za) * s_i / n_sub
                s1 = za + (zb - za) * (s_i + 1) / n_sub
                emit_paint_quad((lx - line_w * 0.5, s0), (lx + line_w * 0.5, s0),
                                (lx + line_w * 0.5, s1), (lx - line_w * 0.5, s1))
        # closing front/rear T-bar strip
        for tz in (min(z0, z1), max(z0, z1)):
            emit_paint_quad((min(x0, x1), tz - line_w * 0.45), (max(x0, x1), tz - line_w * 0.45),
                            (max(x0, x1), tz + line_w * 0.45), (min(x0, x1), tz + line_w * 0.45))
    else:
        span = abs(z1 - z0)
        n_bays = max(1, int(round(span / bay_w)))
        zs = min(z0, z1)
        dz = span / n_bays
        for k in range(n_bays + 1):
            lz = zs + k * dz
            if lz < min(z0, z1) + 0.15:
                lz = min(z0, z1) + line_w * 0.5 + 0.05
            elif lz > max(z0, z1) - 0.15:
                lz = max(z0, z1) - line_w * 0.5 - 0.05
            xa, xb = min(x0, x1), max(x0, x1)
            n_sub = max(2, int(math.ceil((xb - xa) / 1.2)))
            for s_i in range(n_sub):
                s0 = xa + (xb - xa) * s_i / n_sub
                s1 = xa + (xb - xa) * (s_i + 1) / n_sub
                emit_paint_quad((s0, lz - line_w * 0.5), (s1, lz - line_w * 0.5),
                                (s1, lz + line_w * 0.5), (s0, lz + line_w * 0.5))
        for tx in (min(x0, x1), max(x0, x1)):
            emit_paint_quad((tx - line_w * 0.45, min(z0, z1)), (tx - line_w * 0.45, max(z0, z1)),
                            (tx + line_w * 0.45, max(z0, z1)), (tx + line_w * 0.45, min(z0, z1)))


def add_loading_zone_markings(sc, x0, z0, x1, z1, mat="ParkLineYellowDE"):
    """Painted yellow loading-zone / no-stopping outline + diagonal hatching."""
    def emit_paint(pa, pb, pc, pd):
        qs = [pa, pb, pc, pd]
        if any(sc.fsb.has_asphalt(q[0], q[1]) for q in qs):
            return
        ys = [sc.ground_y(q[0], q[1]) + 0.054 for q in qs]
        lpts = [sc.to_local(q[0], ys[i], q[1]) for i, q in enumerate(qs)]
        sc.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], mat, uv_scale=0.6, force_up=True)

    lw = 0.12
    xa, xb = min(x0, x1), max(x0, x1)
    za, zb = min(z0, z1), max(z0, z1)
    # 4 perimeter lines
    emit_paint((xa, za), (xb, za), (xb, za + lw), (xa, za + lw))
    emit_paint((xa, zb - lw), (xb, zb - lw), (xb, zb), (xa, zb))
    emit_paint((xa, za), (xa + lw, za), (xa + lw, zb), (xa, zb))
    emit_paint((xb - lw, za), (xb, za), (xb, zb), (xb - lw, zb))
    # 4 diagonal hatch stripes
    W_ = xb - xa
    H_ = zb - za
    for frac in (0.20, 0.42, 0.64, 0.84):
        ax_ = xa + W_ * frac
        bx_ = ax_ - H_ * 0.85
        ax_ = max(xa + lw, min(xb - lw, ax_))
        bx_ = max(xa + lw, min(xb - lw, bx_))
        if abs(ax_ - bx_) < 0.35:
            continue
        hw_ = 0.055
        emit_paint((ax_ - hw_, za + 0.12), (ax_ + hw_, za + 0.12),
                   (bx_ + hw_, zb - 0.12), (bx_ - hw_, zb - 0.12))


def add_quay_ladder(sc, wx, wz, water_dx, water_dz, top_y=None, bottom_y=137.18):
    """Galvanized steel quay ladder mounted on quay face: 2 rails, 6 rungs, twin grab hoops."""
    wl = math.hypot(water_dx, water_dz) or 1.0
    wdx, wdz = water_dx / wl, water_dz / wl
    # tangent along quay wall
    tdx, tdz = -wdz, wdx
    if top_y is None:
        top_y = sc.ground_y(wx, wz) + 0.78
    # Ladder stands 0.11m outside the quay wall face (into water side)
    lx0, lz0 = wx + wdx * 0.11, wz + wdz * 0.11
    hw_t = 0.24
    # 2 vertical side rails (3-segment vertical beam)
    for sgn in (-1.0, 1.0):
        rx = lx0 + tdx * (sgn * hw_t)
        rz = lz0 + tdz * (sgn * hw_t)
        add_beam_world(sc, (rx, bottom_y, rz), (rx, top_y + 0.92, rz),
                       half_w=0.026, mat="GalvSteelDE", half_h=0.026)
        # curved-looking top grab hook returning over quay cap
        add_beam_world(sc, (rx, top_y + 0.92, rz),
                       (rx - wdx * 0.42, top_y + 0.98, rz - wdz * 0.42),
                       half_w=0.025, mat="GalvSteelDE", half_h=0.025)
        add_beam_world(sc, (rx - wdx * 0.42, top_y + 0.98, rz - wdz * 0.42),
                       (rx - wdx * 0.46, top_y + 0.72, rz - wdz * 0.46),
                       half_w=0.025, mat="GalvSteelDE", half_h=0.025)
    # 6 horizontal rungs between rails
    n_rungs = 6
    for k in range(n_rungs):
        ry = bottom_y + 0.22 + k * (top_y - bottom_y - 0.28) / (n_rungs - 1)
        pa = (lx0 - tdx * hw_t, ry, lz0 - tdz * hw_t)
        pb = (lx0 + tdx * hw_t, ry, lz0 + tdz * hw_t)
        add_beam_world(sc, pa, pb, half_w=0.020, mat="GalvSteelDE", half_h=0.020)
    # 2 stand-off wall brackets bolting ladder to quay wall
    for by in (top_y - 0.18, bottom_y + 0.45):
        pa = (lx0, by, lz0)
        pb = (wx - wdx * 0.15, by, wz - wdz * 0.15)
        add_beam_world(sc, pa, pb, half_w=0.024, mat="DarkMetalFrameDE", half_h=0.024)


def add_dolphin_pile(sc, cx, cz, top_y=139.05, seed=0, with_beacon=False):
    """Weathered timber navigational dolphin: cluster of 3-4 raked dark timber piles
    lashed with steel bands, wet waterline sleeve and optional red channel beacon cap.
    Zero opaque water quads - sits directly in the live Sierra Water basin."""
    rng = random.Random(seed * 97 + 13)
    gy = sc.ground_y(cx, cz)
    y_bot = min(gy - 2.6, 135.0)
    # 3 core piles at slight inward rake + 1 outrigger brace pile
    pile_offs = [(0.0, 0.0), (0.32, 0.16), (-0.28, 0.22), (0.05, -0.34)]
    tops = []
    for pi, (ox, oz) in enumerate(pile_offs):
        rake = 0.10 if pi > 0 else 0.0
        ux = ox + (0.14 * (1 if ox >= 0 else -1) if pi > 0 else (rng.uniform(-0.05, 0.05)))
        uz = oz + (0.10 * (1 if oz >= 0 else -1) if pi > 0 else (rng.uniform(-0.05, 0.05)))
        ux *= (1.0 + rake * 2.2)
        uz *= (1.0 + rake * 2.2)
        h_i = top_y + (0.0 if pi == 0 else rng.uniform(-0.35, 0.28))
        p0 = (cx + ox, y_bot, cz + oz)
        p1 = (cx + ux, h_i, cz + uz)
        add_beam_world(sc, p0, p1, half_w=0.145, mat="DolphinTimberDE", half_h=0.145)
        # wet dark waterline sleeve
        t_wet0 = max(0.0, (137.08 - y_bot) / max(0.5, h_i - y_bot))
        t_wet1 = max(0.02, (137.62 - y_bot) / max(0.5, h_i - y_bot))
        w0 = tuple(p0[k] + (p1[k] - p0[k]) * t_wet0 for k in range(3))
        w1 = tuple(p0[k] + (p1[k] - p0[k]) * t_wet1 for k in range(3))
        add_beam_world(sc, w0, w1, half_w=0.168, mat="DolphinTimberWetDE", half_h=0.168)
        # conical/top cut cap slightly inset
        add_beam_world(sc, (p1[0], h_i - 0.06, p1[2]), (p1[0], h_i + 0.02, p1[2]),
                       half_w=0.13, mat="DolphinTimberWetDE", half_h=0.016)
        tops.append((p1, h_i))
    # Cross waler beams + steel lashing bands at two heights
    mid_y = 0.5 * (gy + 137.75) + 0.30
    for by in (137.78, top_y - 0.36):
        # horizontal collar band around cluster (4 beams forming square collar)
        r_c = 0.42
        c00 = (cx - r_c, by, cz - r_c); c10 = (cx + r_c, by, cz - r_c)
        c11 = (cx + r_c, by, cz + r_c); c01 = (cx - r_c, by, cz + r_c)
        for pa, pb in ((c00, c10), (c10, c11), (c11, c01), (c01, c00)):
            add_beam_world(sc, pa, pb, half_w=0.055, mat="DolphinBandDE", half_h=0.065)
    # Diagonal cross brace between outer piles
    add_beam_world(sc, (cx + 0.26, 137.90, cz + 0.14), (cx - 0.24, top_y - 0.52, cz + 0.20),
                   half_w=0.09, mat="DolphinTimberDE", half_h=0.09)
    add_beam_world(sc, (cx - 0.24, 137.90, cz + 0.20), (cx + 0.26, top_y - 0.52, cz + 0.14),
                   half_w=0.09, mat="DolphinTimberDE", half_h=0.09)
    if with_beacon:
        # Small red navigational beacon lantern / daymark on highest pile
        hp = max(tops, key=lambda t: t[1])[0]
        sc.mesh.add_cylinder_world(*sc.to_local(hp[0], hp[1] + 0.02, hp[2])[:2],
                                   sc.to_local(hp[0], hp[1] + 0.02, hp[2])[2],
                                   sc.to_local(hp[0], hp[1] + 0.34, hp[2])[2],
                                   0.17, "AwningRedDE", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(*sc.to_local(hp[0], hp[1] + 0.34, hp[2])[:2],
                                   sc.to_local(hp[0], hp[1] + 0.34, hp[2])[2],
                                   sc.to_local(hp[0], hp[1] + 0.52, hp[2])[2],
                                   0.11, "WhiteFrameDE", segs=6, cap_top=True)


def add_dressed_plazas(sc, key, block_box):
    """Cycle 3: Dress the forecourts / bare aprons around clipped large blocks
    (Lidl forecourt, Audi Zentrum display forecourt, Finanzamt inner courtyard)
    with paved pads, flagpoles, EV pylons, bicycle racks, planters, hedges & trees."""
    bx0, bx1, bz0, bz1 = block_box

    def add_bike_rack(sc_, rx, rz, yaw_deg=0.0, n_hoops=4):
        if not is_clear(sc_, rx, rz, pad=1.3, min_y=137.65, avoid_bld=True):
            return
        gy = sc_.ground_y(rx, rz)
        r_y = math.radians(yaw_deg)
        ux, uz = math.cos(r_y), math.sin(r_y)
        for k in range(n_hoops):
            ox = (k - (n_hoops - 1) * 0.5) * 0.62
            px, pz = rx + ux * ox, rz + uz * ox
            lx0, ly0, lz0 = sc_.to_local(px, gy - 0.25, pz)
            sc_.mesh.add_cylinder_world(lx0, ly0, lz0, lz0 + 0.92, 0.028, "GalvSteelDE", segs=5, cap_top=True)
            # top bar
            px2, pz2 = px - uz * 0.42, pz + ux * 0.42
            add_beam_world(sc_, (px, gy + 0.62, pz), (px2, gy + 0.62, pz2), half_w=0.022, mat="GalvSteelDE", half_h=0.022)

    def add_flagpole(sc_, fx, fz, height=7.6, flag_mat="AwningRedDE"):
        if not is_clear(sc_, fx, fz, pad=0.55, min_y=137.65, avoid_bld=True):
            return
        gy = sc_.ground_y(fx, fz)
        lx, ly, lz = sc_.to_local(fx, gy, fz)
        sc_.mesh.add_cylinder_world(lx, ly, lz - 0.4, lz + 0.36, 0.16, "concrete_conc", segs=6, cap_top=True)
        sc_.mesh.add_cylinder_world(lx, ly, lz + 0.30, lz + height, 0.045, "GalvSteelDE", segs=6, cap_top=True)
        # hanging vertical banner flag along +x
        p0 = (fx + 0.06, gy + height - 0.18, fz)
        p1 = (fx + 0.06, gy + height - 2.35, fz)
        p2 = (fx + 0.96, gy + height - 2.45, fz + 0.08)
        p3 = (fx + 0.96, gy + height - 0.32, fz + 0.08)
        lpts = [sc_.to_local(*p) for p in (p0, p1, p2, p3)]
        sc_.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], flag_mat, uv_scale=1.0)
        sc_.mesh.add_quad_auto_uv(lpts[3], lpts[2], lpts[1], lpts[0], flag_mat, uv_scale=1.0)
        # white accent stripe panel on banner
        q0 = (fx + 0.42, gy + height - 0.60, fz + 0.045)
        q1 = (fx + 0.42, gy + height - 1.05, fz + 0.045)
        q2 = (fx + 0.86, gy + height - 1.09, fz + 0.06)
        q3 = (fx + 0.86, gy + height - 0.64, fz + 0.06)
        lp2 = [sc_.to_local(*p) for p in (q0, q1, q2, q3)]
        sc_.mesh.add_quad_auto_uv(lp2[0], lp2[1], lp2[2], lp2[3], "WhiteFrameDE", uv_scale=1.0)
        sc_.mesh.add_quad_auto_uv(lp2[3], lp2[2], lp2[1], lp2[0], "WhiteFrameDE", uv_scale=1.0)

    def add_ev_pylon(sc_, px, pz, label="AUDI"):
        if not is_clear(sc_, px, pz, pad=0.75, min_y=137.65, avoid_bld=True):
            return
        gy = sc_.ground_y(px, pz)
        # totem sign pylon
        add_world_box(sc_, px - 0.95, gy - 0.3, pz - 0.34, px + 0.95, gy + 0.28, pz + 0.34, "concrete_conc")
        add_world_box(sc_, px - 0.85, gy + 0.28, pz - 0.24, px + 0.85, gy + 3.15, pz + 0.24, "DarkMetalFrameDE")
        add_world_box(sc_, px - 0.72, gy + 0.50, pz - 0.26, px + 0.72, gy + 2.85, pz + 0.26, "WhiteFrameDE")
        s_key = sc_.mat_bank.make_shop_sign_tex(label, bg_rgb=(18, 22, 28), fg_rgb=(248, 248, 248))
        # double-sided totem faces with exact 0..1 UVs (frame box + sign panel)
        add_sign_quad_world(
            sc_,
            (px - 0.66, gy + 0.72, pz - 0.285),
            (px + 0.66, gy + 0.72, pz - 0.285),
            (px + 0.66, gy + 2.60, pz - 0.285),
            (px - 0.66, gy + 2.60, pz - 0.285),
            s_key,
        )
        add_sign_quad_world(
            sc_,
            (px + 0.66, gy + 0.72, pz + 0.285),
            (px - 0.66, gy + 0.72, pz + 0.285),
            (px - 0.66, gy + 2.60, pz + 0.285),
            (px + 0.66, gy + 2.60, pz + 0.285),
            s_key,
        )
        # twin EV charge posts beside pylon
        for dx_c in (-1.55, 1.55):
            cx_c = px + dx_c
            if is_clear(sc_, cx_c, pz + 0.6, pad=0.45, min_y=137.65):
                gyc = sc_.ground_y(cx_c, pz + 0.6)
                add_world_box(sc_, cx_c - 0.24, gyc - 0.25, pz + 0.6 - 0.24, cx_c + 0.24, gyc + 0.22, pz + 0.6 + 0.24, "concrete_conc")
                add_world_box(sc_, cx_c - 0.17, gyc + 0.22, pz + 0.6 - 0.16, cx_c + 0.17, gyc + 1.56, pz + 0.6 + 0.16, "GalvSteelDE")
                add_world_box(sc_, cx_c - 0.13, gyc + 1.15, pz + 0.6 - 0.18, cx_c + 0.13, gyc + 1.44, pz + 0.6 + 0.18, "DarkMetalFrameDE")

    def add_curb_strip_pad(sc_, x0, z0, x1, z1, mat="granite_de"):
        """Terrain-conformed thin paved pad with buried dark skirt on 4 sides."""
        if not all(is_clear(sc_, px, pz, pad=0.25, min_y=137.55, avoid_bld=True) for px in (x0, x1) for pz in (z0, z1)):
            return
        step = 2.5
        nx_ = max(1, int(math.ceil(abs(x1 - x0) / step)))
        nz_ = max(1, int(math.ceil(abs(z1 - z0) / step)))
        for ix in range(nx_):
            for iz in range(nz_):
                xa = min(x0, x1) + abs(x1 - x0) * ix / nx_
                xb = min(x0, x1) + abs(x1 - x0) * (ix + 1) / nx_
                za = min(z0, z1) + abs(z1 - z0) * iz / nz_
                zb = min(z0, z1) + abs(z1 - z0) * (iz + 1) / nz_
                qs = [(xa, za), (xb, za), (xb, zb), (xa, zb)]
                if any(sc_.fsb.has_asphalt(q[0], q[1]) or pt_in_built_fp(q[0], q[1], 0.20) for q in qs):
                    continue
                ys = [sc_.ground_y(q[0], q[1]) + 0.035 for q in qs]
                lpts = [sc_.to_local(qs[i][0], ys[i], qs[i][1]) for i in range(4)]
                sc_.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], mat, uv_scale=0.7, force_up=True)
                # skirt along outer edges
                if iz == 0:
                    la, lb = lpts[0], lpts[1]
                    sc_.mesh.add_quad_auto_uv((la[0], la[1] - 0.35, la[2]), (lb[0], lb[1] - 0.35, lb[2]),
                                              lb, la, "plinth_dark_de", uv_scale=1.0)
                if iz == nz_ - 1:
                    la, lb = lpts[2], lpts[3]
                    sc_.mesh.add_quad_auto_uv((lb[0], lb[1] - 0.35, lb[2]), (la[0], la[1] - 0.35, la[2]),
                                              la, lb, "plinth_dark_de", uv_scale=1.0)
                if ix == 0:
                    la, lb = lpts[3], lpts[0]
                    sc_.mesh.add_quad_auto_uv((lb[0], lb[1] - 0.35, lb[2]), (la[0], la[1] - 0.35, la[2]),
                                              la, lb, "plinth_dark_de", uv_scale=1.0)
                if ix == nx_ - 1:
                    la, lb = lpts[1], lpts[2]
                    sc_.mesh.add_quad_auto_uv((la[0], la[1] - 0.35, la[2]), (lb[0], lb[1] - 0.35, lb[2]),
                                              lb, la, "plinth_dark_de", uv_scale=1.0)

    def add_loading_sign(sc_, sx, sz, yaw_deg=0.0):
        """StVO Z286 restricted no-parking sign with white 'LADEZONE' sub-plate."""
        if not is_clear(sc_, sx, sz, pad=0.55, min_y=137.65, avoid_bld=True):
            return
        try:
            sc_.add_stvo_sign((sx, sz), yaw=yaw_deg, code="Z286", height=2.25)
        except Exception:
            return
        gy = sc_.ground_y(sx, sz)
        # Sub-plate 'LADEZONE' suspended beneath the Z286 disc, facing yaw_deg
        rad = math.radians(yaw_deg)
        fx, fz = math.cos(rad), -math.sin(rad)
        rx, rz = math.sin(rad), math.cos(rad)
        sub_key = sc_.mat_bank.make_shop_sign_tex("LADEZONE", bg_rgb=(246, 246, 242), fg_rgb=(18, 18, 22))
        cy = gy + 1.32
        hw, hh, off = 0.31, 0.12, 0.032
        pa = (sx + fx * off - rx * hw, cy - hh, sz + fz * off - rz * hw)
        pb = (sx + fx * off + rx * hw, cy - hh, sz + fz * off + rz * hw)
        pc = (sx + fx * off + rx * hw, cy + hh, sz + fz * off + rz * hw)
        pd = (sx + fx * off - rx * hw, cy + hh, sz + fz * off - rz * hw)
        add_sign_quad_world(sc_, pa, pb, pc, pd, sub_key)

    if key == "unterneustadt_kirche":
        # Cycle 4: Lidl forecourt plaza (true clear apron x 7530.5..7545.5, z -6972.5..-6958.5)
        add_curb_strip_pad(sc, 7530.5, -6972.5, 7545.5, -6958.5, mat="block_warm_de")
        # Painted parking stalls along north row + single west bay strip
        add_parking_stall_markings(sc, 7530.8, -6971.2, 7542.2, -6966.2, bay_w=2.85, lines_along_z=True)
        add_parking_stall_markings(sc, 7530.8, -6965.6, 7535.2, -6960.2, bay_w=5.4, lines_along_z=False)
        # Concrete wheel stops on north row + west bay
        for ws_x in (7532.55, 7535.25, 7537.95, 7540.65):
            add_wheel_stop(sc, ws_x, -6970.85, along_x=True)
        add_wheel_stop(sc, 7535.22, -6963.2, along_x=False)
        # Flush-seated parked cars in 3 north stalls (facing N/S, long axis along Z) + 1 west stall (E/W)
        add_parked_car(sc, 7532.55, -6968.3, yaw_deg=90.0, paint_mat="CarPaintSilverDE", kind="hatch")
        add_parked_car(sc, 7537.95, -6968.3, yaw_deg=90.0, paint_mat="CarPaintRedDE", kind="sedan")
        add_parked_car(sc, 7540.65, -6968.3, yaw_deg=90.0, paint_mat="CarPaintWhiteDE", kind="suv")
        add_parked_car(sc, 7533.0, -6963.2, yaw_deg=0.0, paint_mat="CarPaintNavyDE", kind="hatch")
        # LIDL totem sign pylon + twin EV charge posts on eastern apron edge
        add_ev_pylon(sc, 7543.0, -6962.5, label="LIDL")
        # Galvanized bicycle racks near south walkway
        add_bike_rack(sc, 7535.5, -6961.2, yaw_deg=0.0, n_hoops=4)
        add_bike_rack(sc, 7535.5, -6959.6, yaw_deg=0.0, n_hoops=4)
        # Cart corral rail & shopping trolley shelter frame
        if is_clear(sc, 7540.5, -6959.8, pad=0.9, min_y=137.65, avoid_bld=True):
            gy = sc.ground_y(7540.5, -6959.8)
            add_world_box(sc, 7539.5, gy - 0.2, -6960.4, 7544.5, gy + 0.06, -6959.4, "concrete_conc")
            for px_c in (7539.7, 7544.3):
                add_world_box(sc, px_c - 0.05, gy + 0.06, -6960.4, px_c + 0.05, gy + 1.15, -6960.3, "GalvSteelDE")
        # StVO loading-zone sign (Z286 + LADEZONE subplate) + no-stopping sign
        add_loading_sign(sc, 7545.0, -6968.9, yaw_deg=180.0)
        add_loading_sign(sc, 7530.8, -6965.8, yaw_deg=0.0)

    elif key == "schillstrasse_north":
        # Cycle 4: Audi Zentrum forecourt (true clear west apron x 7804.5..7820.0, z -6822.2..-6809.2)
        add_curb_strip_pad(sc, 7804.5, -6822.2, 7820.0, -6809.2, mat="granite_de")
        # Painted parking stalls (5 west-row bays + 2 east-side display stalls)
        add_parking_stall_markings(sc, 7805.15, -6821.5, 7819.25, -6816.0, bay_w=2.82, lines_along_z=True)
        add_parking_stall_markings(sc, 7828.0, -6801.0, 7834.8, -6795.4, bay_w=2.8, lines_along_z=True)
        # Concrete wheel stops west-row bays + east stall
        for ws_x in (7806.56, 7809.38, 7812.20, 7815.02, 7817.84):
            add_wheel_stop(sc, ws_x, -6820.85, along_x=True)
        add_wheel_stop(sc, 7829.9, -6800.35, along_x=True)
        add_wheel_stop(sc, 7833.2, -6800.35, along_x=True)
        # Flush-seated Audi showroom / customer parked cars (3 west row + 1 display podium + 2 east stall)
        add_parked_car(sc, 7806.56, -6818.2, yaw_deg=90.0, paint_mat="CarPaintSilverDE", kind="sedan")
        add_parked_car(sc, 7812.20, -6818.2, yaw_deg=90.0, paint_mat="CarPaintDarkDE", kind="suv")
        add_parked_car(sc, 7817.84, -6818.2, yaw_deg=90.0, paint_mat="CarPaintWhiteDE", kind="sedan")
        add_parked_car(sc, 7829.9, -6798.0, yaw_deg=90.0, paint_mat="CarPaintNavyDE", kind="sedan")
        add_parked_car(sc, 7833.2, -6798.0, yaw_deg=90.0, paint_mat="CarPaintSilverDE", kind="suv")
        # Twin AUDI totem pylons + flanking EV charging posts
        add_ev_pylon(sc, 7805.6, -6812.8, label="AUDI")
        add_ev_pylon(sc, 7825.5, -6808.2, label="AUDI")
        # Raised concrete display plinth + hero display car (E/W on 6m x 4m plinth)
        if is_clear(sc, 7811.8, -6813.6, pad=1.3, min_y=137.65, avoid_bld=True):
            gyp = sc.ground_y(7811.8, -6813.6)
            add_world_box(sc, 7808.8, gyp - 0.2, -6815.6, 7814.8, gyp + 0.12, -6811.6, "concrete_conc")
            add_parked_car(sc, 7811.8, -6813.6, yaw_deg=0.0, paint_mat="CarPaintRedDE",
                           kind="sedan", base_y=gyp + 0.12)
        # 4 tall Audi brand flagpoles along southern forecourt curb
        for fi, fx in enumerate((7807.5, 7810.3, 7813.1, 7815.9)):
            add_flagpole(sc, fx, -6810.2, height=7.4 + (fi % 2) * 0.5,
                         flag_mat="AwningRedDE" if fi % 2 == 0 else "DarkMetalFrameDE")
        # StVO loading-zone sign (Z286 + LADEZONE subplate) & restricted zone at display forecourt
        add_loading_sign(sc, 7819.4, -6810.1, yaw_deg=145.0)
        add_loading_sign(sc, 7826.2, -6805.8, yaw_deg=200.0)
        # Low clipped display hedges framing forecourt
        add_hedge_safe(sc, [(7805.5, -6822.8), (7816.0, -6822.8)], height=0.95, width=0.70, seed=531, block_box=block_box)
        add_hedge_safe(sc, [(7824.5, -6804.5), (7835.5, -6800.5)], height=0.90, width=0.66, seed=532, block_box=block_box)

    elif key == "riverfront_quay_west":
        # Finanzamt Kassel I inner courtyard / perimeter dressing
        add_bike_rack(sc, 7346.0, -7046.0, yaw_deg=25.0, n_hoops=6)
        add_bike_rack(sc, 7356.0, -7054.0, yaw_deg=25.0, n_hoops=6)
        # Official entrance portal canopy & totem sign on street side
        if is_clear(sc, 7350.0, -7038.0, pad=1.3, min_y=137.6):
            gy = sc.ground_y(7350.0, -7038.0)
            add_world_box(sc, 7348.6, gy - 0.2, -7038.5, 7351.4, gy + 0.10, -7037.3, "granite_de")


def add_sign_quad_world(sc, p0, p1, p2, p3, mat):
    """Emit a double-sided shop-sign quad at world points p0..p3 with exact 0..1 UVs."""
    la, lb, lc, ld = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
    idxs = [sc.mesh.add_vert(*p) for p in (la, lb, lc, ld)]
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    idxs2 = [sc.mesh.add_vert(*p) for p in (ld, lc, lb, la)]
    sc.mesh.add_face(idxs2, mat, uvs=[(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)], smooth=False)


def add_stone_planter_bed(sc, cx, cz, length=3.4, width=1.25, along_x=True, shrub_h=0.85, block_box=None,
                          bed_mat="granite_de", shrub_style="privet_trimmed", double_shrub=False):
    """Low raised granite/sandstone planter bed with sedum/boxwood clump (alphaMode=MASK leaves)
    for riverfront promenades and dry-bank tree beds. Strictly clear of asphalt, water & buildings."""
    if block_box is not None:
        if not (block_box[0] + 1.8 <= cx <= block_box[1] - 1.8 and block_box[2] + 1.8 <= cz <= block_box[3] - 1.8):
            return False
    if not is_clear(sc, cx, cz, pad=max(length, width) * 0.55 + 0.45, min_y=137.55, avoid_bld=True):
        return False
    gy = sc.ground_y(cx, cz)
    ax_l = float(length) if along_x else float(width)
    ax_w = float(width) if along_x else float(length)
    hx, hz = ax_l * 0.5, ax_w * 0.5
    corners = [(cx - hx, cz - hz), (cx + hx, cz - hz), (cx + hx, cz + hz), (cx - hx, cz + hz)]
    if any(sc.fsb.has_asphalt(q[0], q[1]) or sc.ground_y(q[0], q[1]) < 137.50 or pt_in_built_fp(q[0], q[1], 0.35)
           for q in corners):
        return False
    kerb_h = 0.42
    kerb_t = 0.17
    # 4 stone kerb walls (axis-aligned, buried skirt -0.9m)
    add_world_box(sc, cx - hx, gy - 0.9, cz - hz, cx + hx, gy + kerb_h, cz - hz + kerb_t, bed_mat)
    add_world_box(sc, cx - hx, gy - 0.9, cz + hz - kerb_t, cx + hx, gy + kerb_h, cz + hz, bed_mat)
    add_world_box(sc, cx - hx, gy - 0.9, cz - hz + kerb_t, cx - hx + kerb_t, gy + kerb_h, cz + hz - kerb_t, bed_mat)
    add_world_box(sc, cx + hx - kerb_t, gy - 0.9, cz - hz + kerb_t, cx + hx, gy + kerb_h, cz + hz - kerb_t, bed_mat)
    # Soil/sedum cap inside + dark top rim
    add_world_box(sc, cx - hx + kerb_t, gy + kerb_h - 0.04, cz - hz + kerb_t,
                  cx + hx - kerb_t, gy + kerb_h + 0.06, cz + hz - kerb_t, "roof_sedum_de")
    # Organic boxwood/lavender shrub clump (alphaMode=MASK leaves) on top
    try:
        if along_x:
            seg = [(cx - hx + 0.35, cz), (cx + hx - 0.35, cz)]
            sh_w = min(0.86, ax_w - 0.34)
        else:
            seg = [(cx, cz - hz + 0.35), (cx, cz + hz - 0.35)]
            sh_w = min(0.86, ax_w - 0.34)
        sc.add_hedge(seg, height=shrub_h, width=sh_w, style=shrub_style, seed=int(abs(cx * 3 + cz * 7)) & 0xFFFF)
        if double_shrub:
            # lush double-tier foliage clump for dry-bank tree beds
            sc.add_hedge(seg, height=shrub_h * 1.32, width=sh_w * 0.78, style="privet_trimmed",
                         seed=int(abs(cx * 5 + cz * 11)) & 0xFFFF)
    except Exception:
        pass
    return True


def scatter_trees(sc, block_box, all_bld_aabbs, target_count, seed):
    """Deterministic native tree scatter inside block (>=7.8m spacing globally,
    clear of FSB asphalt, water, building footprints and promenade/quay lines)."""
    bx0, bx1, bz0, bz1 = block_box
    rng = random.Random(seed)
    placed_now = 0
    avoid_lines = [
        [(7317.44,-6960.0),(7324.5,-6939.0),(7315.0,-6930.0),(7303.9,-6915.0)],
        [(7452.0,-7098.91),(7524.0,-7139.05),(7614.0,-7147.16)],
        [(7712.0,-7083.74),(7760.0,-7072.05),(7840.0,-7093.48)],
        [(7712.0,-7081.09),(7760.0,-7069.4),(7840.0,-7090.83)],
    ]
    cands = []
    # grid scan 5.5m with random phase & jitter
    gx = bx0 + 3.5 + rng.uniform(0.0, 2.5)
    while gx < bx1 - 3.5:
        gz = bz0 + 3.5 + rng.uniform(0.0, 2.5)
        while gz < bz1 - 3.5:
            for _ in range(2):
                x = gx + rng.uniform(-2.2, 2.2)
                z = gz + rng.uniform(-2.2, 2.2)
                if not (bx0 + 3.0 <= x <= bx1 - 3.0 and bz0 + 3.0 <= z <= bz1 - 3.0):
                    continue
                if sc.fsb.has_asphalt(x, z) or sc.ground_y(x, z) < 137.92:
                    continue
                ok = True
                for k in range(8):
                    aa = 2.0 * math.pi * k / 8.0 + 0.39
                    tx, tz = x + 2.15 * math.cos(aa), z + 2.15 * math.sin(aa)
                    if sc.fsb.has_asphalt(tx, tz) or sc.ground_y(tx, tz) < 137.80:
                        ok = False; break
                if not ok:
                    continue
                for (x0, x1, z0, z1) in all_bld_aabbs:
                    if x0 - 2.2 <= x <= x1 + 2.2 and z0 - 2.2 <= z <= z1 + 2.2:
                        ok = False; break
                if not ok:
                    continue
                for line in avoid_lines:
                    for i in range(len(line) - 1):
                        ax, az = line[i]; bx, bz = line[i + 1]
                        dx, dz = bx - ax, bz - az
                        ll = dx * dx + dz * dz or 1.0
                        tt = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / ll))
                        if math.hypot(x - (ax + dx * tt), z - (az + dz * tt)) < 2.8:
                            ok = False; break
                    if not ok:
                        break
                if not ok:
                    continue
                if any(math.hypot(x - ox, z - oz) < 7.9 for ox, oz in TREE_POSITIONS):
                    continue
                cands.append((x, z))
            gz += 5.5
        gx += 5.5
    rng.shuffle(cands)
    for (x, z) in cands:
        if placed_now >= target_count:
            break
        if any(math.hypot(x - ox, z - oz) < 7.9 for ox, oz in TREE_POSITIONS):
            continue
        sp_roll = rng.random()
        sp = "linden" if sp_roll < 0.52 else ("oak" if sp_roll < 0.72 else ("birch" if sp_roll < 0.90 else "conifer"))
        sc_scale = round(rng.uniform(0.82, 1.04), 2)
        yaw = round(rng.uniform(0.0, 360.0), 1)
        try:
            sc.add_tree((x, z), species=sp, scale=sc_scale, yaw_deg=yaw)
            TREE_POSITIONS.append((x, z))
            placed_now += 1
        except Exception:
            pass
    return placed_now


def add_extra_lamps_benches(sc, lamps, benches, bbox_box):
    for (x, z, h) in lamps:
        add_lamp_safe(sc, x, z, height=h, block_box=bbox_box)
    for (x, z, yaw) in benches:
        add_bench_safe(sc, x, z, yaw=yaw, block_box=bbox_box)


# ==============================================================================
# Block configurations
# ==============================================================================

BLOCK_SPECS = [
    {
        "key": "riverfront_quay_west",
        "id": "ks011_riverfront_quay_west",
        "name": "KS-011 Fulda Riverfront West, Finanzamt & Fuldabruecke",
        "anchor": (7395.0, -7027.5),
        "box": (7300.0, 7490.0, -7150.0, -6905.0),
        "radius": 220.0,
        "vert_budget": 52000,
        "deep_names": ("Finanzamt Kassel I", "Haus der Jugend"),
        "tree_target": 26,
    },
    {
        "key": "kirchplatz_nw",
        "id": "ks011_kirchplatz_nw",
        "name": "KS-011 Unterneustaedter Kirchplatz NW, QVC & Seniorenzentrum",
        "anchor": (7395.0, -6802.5),
        "box": (7300.0, 7490.0, -6905.0, -6700.0),
        "radius": 220.0,
        "vert_budget": 52000,
        "deep_names": ("QVC", "Seniorenzentrum Unterneustadt"),
        "tree_target": 28,
    },
    {
        "key": "unterneustadt_kirche",
        "id": "ks011_unterneustadt_kirche",
        "name": "KS-011 Unterneustaedter Kirche, Schule & Leipziger Strasse",
        "anchor": (7587.5, -6837.5),
        "box": (7490.0, 7685.0, -6975.0, -6700.0),
        "radius": 220.0,
        "vert_budget": 56000,
        "deep_names": ("Lidl", "Steinmetz Maschke"),
        "tree_target": 34,
    },
    {
        "key": "hafen_sued_ufer",
        "id": "ks011_hafen_sued_ufer",
        "name": "KS-011 Hafen Suedufer Promenade & Riverside Apartments",
        "anchor": (7587.5, -7062.5),
        "box": (7490.0, 7685.0, -7150.0, -6975.0),
        "radius": 220.0,
        "vert_budget": 50000,
        "deep_names": ("Tanzschule Seyler",),
        "tree_target": 24,
    },
    {
        "key": "schillstrasse_north",
        "id": "ks011_schillstrasse_north",
        "name": "KS-011 Schillstrasse North, Audi Zentrum & Getraenke Koehler",
        "anchor": (7767.5, -6825.0),
        "box": (7685.0, 7850.0, -6950.0, -6700.0),
        "radius": 220.0,
        "vert_budget": 46000,
        "deep_names": ("Audi Zentrum Kassel", "Getraenke Koehler", "Angelcenter Kassel",
                       "Jimenez & Batke", "Bapari's Mini Shop", "Casa Bambini"),
        "tree_target": 22,
    },
    {
        "key": "schillstrasse_south",
        "id": "ks011_schillstrasse_south",
        "name": "KS-011 Schillstrasse South, Hafen Basin Promenade & MS Fulda Barge",
        "anchor": (7767.5, -7050.0),
        "box": (7685.0, 7850.0, -7150.0, -6950.0),
        "radius": 220.0,
        "vert_budget": 46000,
        "deep_names": ("Casa Bambini", "Bapari's Mini Shop"),
        "tree_target": 20,
    },
]

MAST_PTS = [
    (7564.1, -6701.0, 1.0), (7531.95, -6752.51, 1.0), (7497.93, -6808.05, 1.0),
    (7469.79, -6852.21, 1.0), (7431.04, -6899.5, 1.0), (7410.88, -6917.86, 1.0),
    (7386.94, -6938.09, 1.0),
]

QUAY_WQ = [(7317.44,-6960.0),(7317.59,-6957.0),(7318.11,-6954.0),(7319.63,-6951.0),(7321.27,-6948.0),
           (7322.91,-6945.0),(7323.59,-6942.0),(7324.5,-6939.0),(7322.85,-6936.0),(7319.72,-6933.0),
           (7315.0,-6930.0),(7310.9,-6927.0),(7308.25,-6924.0),(7306.62,-6921.0),(7305.24,-6918.0),(7303.9,-6915.0)]
QUAY_WP = [(round(x + 2.75, 2), z) for x, z in QUAY_WQ]

QUAY_SQ = [(7452.0,-7098.91),(7458.0,-7104.51),(7464.0,-7106.37),(7470.0,-7107.26),(7476.0,-7109.25),
           (7482.0,-7113.31),(7488.0,-7117.15),(7494.0,-7122.01),(7500.0,-7127.05),(7506.0,-7130.2),
           (7512.0,-7134.04),(7518.0,-7137.42),(7524.0,-7139.05),(7530.0,-7140.64),(7536.0,-7141.19),
           (7542.0,-7141.94),(7548.0,-7142.55),(7554.0,-7142.93),(7560.0,-7143.12),(7566.0,-7143.1),
           (7572.0,-7143.2),(7578.0,-7143.72),(7584.0,-7145.07),(7590.0,-7146.22),(7596.0,-7146.74),
           (7602.0,-7146.71),(7608.0,-7146.94),(7614.0,-7147.16)]
QUAY_SP = [(x, round(z + 2.75, 2)) for x, z in QUAY_SQ]

QUAY_BQ = [(7712.0,-7083.74),(7716.0,-7083.86),(7720.0,-7084.45),(7724.0,-7085.51),(7728.0,-7086.32),
           (7732.0,-7086.58),(7736.0,-7087.17),(7740.0,-7086.76),(7744.0,-7086.52),(7748.0,-7083.25),
           (7752.0,-7074.85),(7756.0,-7072.1),(7760.0,-7072.05),(7764.0,-7073.59),(7768.0,-7074.36),
           (7772.0,-7075.08),(7776.0,-7076.14),(7780.0,-7077.05),(7784.0,-7080.05),(7788.0,-7082.24),
           (7792.0,-7086.45),(7796.0,-7090.6),(7800.0,-7088.59),(7804.0,-7087.87),(7808.0,-7088.64),
           (7812.0,-7089.93),(7816.0,-7091.34),(7820.0,-7092.05),(7824.0,-7092.8),(7828.0,-7093.02),
           (7832.0,-7093.17),(7836.0,-7093.76),(7840.0,-7093.48)]
QUAY_BP = [(x, round(z + 5.35, 2)) for x, z in QUAY_BQ]


def block_of_building(bx, bz):
    for sp in BLOCK_SPECS:
        x0, x1, z0, z1 = sp["box"]
        if x0 <= bx < x1 and z0 <= bz < z1:
            return sp["key"]
    return "schillstrasse_south"


def seed_existing_trees():
    """Record existing OTHER-SECTOR neighbor native trees near KS-011 so new trees
    keep >= 6m spacing. Exclude our own KS-011 entries so re-runs stay idempotent."""
    try:
        import json
        data = json.load(open(LIGHTMASK_PATH, "r", encoding="utf-8"))
        for b in data.get("buildings", []):
            if str(b.get("sectorId", "")).upper() == SECTOR_ID:
                continue
            bid = str(b.get("id", ""))
            glb = str(b.get("glb", "")).lower()
            if bid.lower().startswith("ks011_"):
                continue
            if "_tree_" in bid.lower() or "tree_" in os.path.basename(glb):
                x = float(b.get("x", 0.0) or 0.0)
                z = float(b.get("z", 0.0) or 0.0)
                if 7250.0 <= x <= 7920.0 and -7220.0 <= z <= -6630.0:
                    TREE_POSITIONS.append((x, z))
    except Exception as exc:
        print(f"  [warn] could not read existing tree list: {exc}")


# ==============================================================================
# Build each sub-block
# ==============================================================================

def build_block(gt, sp, all_blds, all_bld_aabbs):
    key = sp["key"]
    bx0, bx1, bz0, bz1 = sp["box"]
    anc_x, anc_z = sp["anchor"]
    radius = sp["radius"]
    print(f"\n=== Building {sp['id']} (anchor={sp['anchor']}, budget={sp['vert_budget']}) ===", flush=True)
    sc = MapScene(name=sp["id"], tiles=TILES, anchor_xz=(anc_x, anc_z), radius=radius)
    setup_materials(sc)

    deep_names = sp.get("deep_names", ())
    sub = list(all_blds)
    sub.sort(key=lambda b: (
        0 if (b.get("name") in deep_names) else (1 if (b.get("name") or b.get("shop_name")) else 2),
        -(float(b.get("area_m2") or 0.0) * max(1.0, float(b.get("height_m") or 5.0))),
    ))

    added = 0
    skipped_budget = 0
    for idx, bld in enumerate(sub):
        name = bld.get("name") or ""
        is_deep = name in deep_names
        is_bespoke = bld.get("id") in ("way/197664532", "Building_DEHE06180000xfCM")
        if len(sc.mesh.verts) >= sp["vert_budget"] and (not is_deep) and (not bld.get("shop_name")) and (not is_bespoke):
            skipped_budget += 1
            continue
        if bld.get("id") == "way/197664532":
            bh = add_unterneustadt_kirche(sc, bld)
            if bh is not None:
                added += 1
                continue
        if bld.get("id") == "Building_DEHE06180000xfCM":
            bh = add_unterneustaedter_schule(sc, bld)
            if bh is not None:
                added += 1
                continue
        bh = build_building(sc, bld, gt["bbox"], idx, sp["id"], deep_hero=is_deep)
        if bh is not None:
            added += 1

    sanitize_collision_boxes(sc)
    print(f"  [blds] added={added}/{len(sub)} budget_skipped={skipped_budget} verts={len(sc.mesh.verts)} tris={sc.mesh.triangle_count()}", flush=True)

    bbox_box = (bx0 + 2.0, bx1 - 2.0, bz0 + 2.0, bz1 - 2.0)

    # --------------------------------------------------------------
    # Block-specific streetscape / riverfront promenade / props
    # --------------------------------------------------------------
    explicit_trees = []

    if key == "riverfront_quay_west":
        # West bank Elisabeth-Selbert-Promenade & continuous quay wall + railing
        add_promenade_strip(sc, QUAY_WP, width=3.0, paver=PROM_MAT)
        add_quay_wall(sc, QUAY_WQ, wall_h=0.80, thick=0.72)
        add_quay_railing(sc, QUAY_WQ, height=0.96, post_spacing=3.0)
        # South peninsula west tip promenade + quay wall + railing (x<=7489)
        sq_b1 = [p for p in QUAY_SQ if p[0] <= 7489.0]
        sp_b1 = [p for p in QUAY_SP if p[0] <= 7489.0]
        add_promenade_strip(sc, sp_b1, width=3.2, paver=PROM_MAT_B)
        add_quay_wall(sc, sq_b1, wall_h=0.82, thick=0.72)
        add_quay_railing(sc, sq_b1, height=0.96, post_spacing=3.0)
        # Continuous Fuldabruecke parapet walls
        add_fueldabruecke_parapets(sc)
        # Cycle 3: Finanzamt courtyard bike racks / entrance dressing
        add_dressed_plazas(sc, key, bbox_box)
        # Cycle 3/4: Raised granite planter beds with boxwood + tighter railing-side linden rows
        for (bx_p, bz_p, al_x) in ((7319.6, -6946.0, False), (7319.2, -6932.5, False),
                                   (7460.0, -7096.0, True), (7474.0, -7104.0, True),
                                   (7322.0, -6918.0, True), (7486.0, -7098.0, True), (7468.0, -7082.0, True)):
            add_stone_planter_bed(sc, bx_p, bz_p, length=3.2, width=1.15, along_x=al_x,
                                  shrub_h=0.86, block_box=bbox_box, double_shrub=True)
        # Cycle 4: Galvanized quay ladders on west-bank stone quay face (water side = West)
        for (lx_q, lz_q) in ((7321.27, -6948.0), (7323.59, -6942.0), (7308.25, -6924.0)):
            add_quay_ladder(sc, lx_q, lz_q, -1.0, 0.0, bottom_y=136.98)
        # Benches, lamps, hedges, bollards, StVO
        add_extra_lamps_benches(
            sc,
            lamps=[(7322.0, -6918.0, 7.8), (7326.0, -6942.0, 7.8), (7321.0, -6956.0, 7.8),
                   (7456.0, -7098.0, 7.8), (7400.0, -7012.0, 7.8)],
            benches=[(7321.0, -6928.0, 165.0), (7324.5, -6948.0, 150.0), (7462.0, -7100.0, 130.0),
                     (7330.0, -6960.0, 140.0)],
            bbox_box=bbox_box,
        )
        explicit_trees = [
            (7326.0, -6913.0, "linden", 0.95, 30.0), (7327.0, -6938.0, "linden", 0.88, 120.0),
            (7321.0, -6959.0, "birch", 0.85, 190.0),
            (7318.5, -6921.0, "linden", 0.86, 60.0), (7318.5, -6927.5, "linden", 0.84, 210.0),
            (7452.0, -7082.0, "oak", 0.92, 75.0), (7466.0, -7090.0, "linden", 0.86, 210.0),
            (7482.0, -7108.0, "linden", 0.82, 300.0), (7469.0, -7100.5, "linden", 0.84, 135.0),
            (7396.0, -7008.0, "birch", 0.85, 55.0),
        ]
        add_hedge_safe(sc, [(7328.0, -6922.0), (7330.0, -6934.0)], height=1.05, width=0.75, seed=111, block_box=bbox_box)
        add_hedge_safe(sc, [(7342.0, -6958.0), (7348.0, -6970.0)], height=1.00, width=0.72, seed=112, block_box=bbox_box)
        add_bollard_safe(sc, 7332.0, -6950.0, block_box=bbox_box)
        add_bollard_safe(sc, 7336.0, -6954.0, block_box=bbox_box)
        add_bollard_safe(sc, 7458.0, -7102.0, block_box=bbox_box)
        add_stvo_safe(sc, 7442.0, -6908.0, yaw=200.0, code="Z274-30", block_box=bbox_box)
        add_crosswalk_safe(sc, (7318.0, -6979.2), (7330.7, -6994.7), width=3.2, style="zebra")
        add_crosswalk_safe(sc, (7344.0, -6979.0), (7332.0, -6964.3), width=3.2, style="cycle_red_bike")
        add_curb_safe(sc, [(7439.9, -6865.9), (7437.2, -6869.0), (7434.6, -6872.0), (7432.0, -6875.0),
                           (7429.3, -6878.0), (7428.0, -6879.5), (7426.7, -6881.0), (7425.4, -6882.5),
                           (7424.1, -6884.0), (7422.7, -6885.5)])
        add_curb_safe(sc, [(7438.1, -6954.8), (7437.4, -6952.9), (7436.7, -6951.1), (7435.9, -6949.2),
                           (7435.2, -6947.3), (7434.4, -6945.5), (7433.7, -6943.6), (7433.0, -6941.8),
                           (7432.2, -6939.9), (7431.5, -6938.0)])
        add_curb_safe(sc, [(7444.3, -6974.5), (7443.1, -6972.9), (7442.0, -6971.3), (7440.8, -6969.7),
                           (7439.6, -6968.0), (7438.5, -6966.4), (7437.3, -6964.8), (7436.1, -6963.2)])

    elif key == "kirchplatz_nw":
        add_extra_lamps_benches(
            sc,
            lamps=[(7476.0, -6810.0, 8.0), (7448.0, -6764.0, 8.0), (7356.0, -6822.0, 8.0),
                   (7382.0, -6872.0, 8.0), (7412.0, -6924.0, 8.0), (7454.0, -6872.0, 8.0)],
            benches=[(7478.0, -6802.0, 180.0), (7444.0, -6770.0, 90.0), (7370.0, -6854.0, 120.0),
                     (7426.0, -6906.0, 200.0)],
            bbox_box=bbox_box,
        )
        explicit_trees = [
            (7472.0, -6806.0, "linden", 1.0, 40.0), (7442.0, -6774.0, "linden", 0.92, 145.0),
            (7352.0, -6826.0, "linden", 0.90, 220.0), (7376.0, -6868.0, "birch", 0.86, 85.0),
            (7458.0, -6876.0, "linden", 0.88, 300.0), (7420.0, -6912.0, "oak", 0.90, 55.0),
        ]
        add_hedge_safe(sc, [(7462.0, -6792.0), (7468.0, -6780.0)], height=1.05, width=0.75, seed=211, block_box=bbox_box)
        add_hedge_safe(sc, [(7448.0, -6886.0), (7460.0, -6892.0)], height=1.10, width=0.78, seed=212, block_box=bbox_box)
        add_planter_safe(sc, 7466.0, -6816.0, yaw=20.0, seed=21, block_box=bbox_box)
        add_planter_safe(sc, 7452.0, -6862.0, yaw=35.0, seed=22, block_box=bbox_box)
        add_bollard_safe(sc, 7460.0, -6820.0, block_box=bbox_box)
        add_bollard_safe(sc, 7464.0, -6824.0, block_box=bbox_box)
        add_stvo_safe(sc, 7452.0, -6788.0, yaw=15.0, code="Z205", block_box=bbox_box)
        add_crosswalk_safe(sc, (7439.1, -6797.0), (7444.4, -6794.2), width=3.0, style="zebra")
        add_crosswalk_safe(sc, (7455.7, -6819.3), (7460.1, -6815.2), width=3.0, style="zebra")
        add_crosswalk_safe(sc, (7345.5, -6881.7), (7349.0, -6878.1), width=2.8, style="cycle_red_bike")
        add_curb_safe(sc, [(7443.6, -6740.9), (7442.0, -6744.8), (7441.0, -6748.7), (7401.0, -6750.6),
                           (7399.9, -6754.5), (7399.4, -6756.4), (7398.9, -6758.3)])
        add_curb_safe(sc, [(7394.5, -6781.0), (7394.9, -6777.1), (7395.4, -6773.1), (7395.9, -6769.1),
                           (7396.4, -6765.2), (7396.9, -6761.2)])
        add_curb_safe(sc, [(7397.4, -6842.6), (7398.8, -6844.1), (7400.1, -6845.5), (7401.5, -6847.0),
                           (7402.8, -6848.5), (7404.2, -6850.0), (7405.5, -6851.4), (7406.9, -6852.9)])
        add_curb_safe(sc, [(7488.0, -6886.3), (7489.0, -6884.6), (7490.1, -6882.9),
                           (7491.2, -6881.2), (7492.3, -6879.6), (7493.4, -6877.9), (7494.4, -6876.2),
                           (7495.5, -6874.5), (7496.6, -6872.8)])

    elif key == "unterneustadt_kirche":
        # Cycle 3: Lidl forecourt plaza dressing (paved apron, totem, bike racks, cart shelter)
        add_dressed_plazas(sc, key, bbox_box)
        add_pylon_safe(sc, 7512.0, -6783.0, yaw=25.0, block_box=bbox_box)
        add_pylon_safe(sc, 7518.0, -6776.0, yaw=205.0, block_box=bbox_box)
        add_shelter_safe(sc, 7511.0, -6786.0, yaw=25.0, block_box=bbox_box)
        add_extra_lamps_benches(
            sc,
            lamps=[(7516.0, -6790.0, 8.2), (7550.0, -6828.0, 8.0), (7578.0, -6902.0, 8.0),
                   (7628.0, -6892.0, 8.0), (7650.0, -6850.0, 8.0), (7560.0, -6752.0, 8.0),
                   (7545.0, -6935.0, 8.0)],
            benches=[(7516.0, -6774.0, 115.0), (7526.0, -6796.0, 200.0), (7558.0, -6920.0, 140.0),
                     (7628.0, -6948.0, 250.0), (7548.0, -6746.0, 30.0)],
            bbox_box=bbox_box,
        )
        explicit_trees = [
            (7506.0, -6772.0, "linden", 0.95, 20.0), (7546.0, -6836.0, "linden", 0.90, 95.0),
            (7580.0, -6894.0, "birch", 0.86, 170.0), (7632.0, -6884.0, "linden", 0.88, 260.0),
            (7610.0, -6922.0, "oak", 0.92, 45.0), (7688.0, -6812.0, "linden", 0.90, 130.0),
            (7560.0, -6756.0, "linden", 0.86, 210.0), (7680.0, -6940.0, "birch", 0.86, 310.0),
        ]
        add_hedge_safe(sc, [(7560.0, -6826.0), (7574.0, -6822.0)], height=1.10, width=0.78, seed=311, block_box=bbox_box)
        add_hedge_safe(sc, [(7622.0, -6892.0), (7636.0, -6888.0)], height=1.05, width=0.75, seed=312, block_box=bbox_box)
        add_hedge_safe(sc, [(7676.0, -6864.0), (7672.0, -6878.0)], height=1.08, width=0.76, seed=313, block_box=bbox_box)
        add_planter_safe(sc, 7522.0, -6784.0, yaw=15.0, seed=31, block_box=bbox_box)
        add_planter_safe(sc, 7528.0, -6786.0, yaw=45.0, seed=32, block_box=bbox_box)
        add_planter_safe(sc, 7554.0, -6760.0, yaw=25.0, seed=33, block_box=bbox_box)
        add_bollard_safe(sc, 7514.0, -6776.0, block_box=bbox_box)
        add_bollard_safe(sc, 7518.0, -6772.0, block_box=bbox_box)
        add_stvo_safe(sc, 7524.0, -6770.0, yaw=30.0, code="Z205", block_box=bbox_box)
        add_crosswalk_safe(sc, (7624.4, -6948.2), (7619.1, -6945.3), width=3.2, style="zebra")
        add_crosswalk_safe(sc, (7673.9, -6913.1), (7676.5, -6908.8), width=3.0, style="zebra")
        add_crosswalk_safe(sc, (7544.7, -6790.8), (7540.3, -6794.9), width=3.0, style="cycle_red_bike")
        add_curb_safe(sc, [(7535.7, -6767.8), (7539.7, -6767.6), (7543.7, -6767.5), (7547.7, -6767.3),
                           (7551.7, -6767.1), (7555.7, -6767.0), (7559.7, -6766.8), (7561.7, -6766.7)])
        add_curb_safe(sc, [(7553.1, -6801.6), (7553.8, -6803.5), (7554.5, -6805.3), (7555.2, -6807.2),
                           (7555.9, -6809.1), (7556.6, -6811.0), (7557.3, -6812.8), (7558.0, -6814.7),
                           (7558.8, -6816.6)])
        add_curb_safe(sc, [(7545.8, -6844.3), (7546.7, -6842.5), (7547.6, -6840.7), (7548.4, -6838.9),
                           (7549.3, -6837.1), (7550.2, -6835.3), (7551.1, -6833.6)])
        add_curb_safe(sc, [(7522.0, -6876.1), (7520.7, -6877.6), (7519.3, -6879.0), (7518.0, -6880.5),
                           (7516.6, -6882.0), (7515.3, -6883.5), (7514.0, -6885.0), (7512.6, -6886.5),
                           (7511.3, -6887.9), (7509.9, -6889.4), (7508.6, -6890.9), (7507.2, -6892.4)])
        add_curb_safe(sc, [(7609.3, -6876.1), (7607.7, -6874.9), (7606.0, -6873.8), (7604.4, -6872.6),
                           (7602.8, -6871.4), (7601.1, -6870.3), (7599.5, -6869.1), (7597.9, -6868.0),
                           (7596.3, -6866.8), (7594.6, -6865.6), (7591.4, -6863.3), (7589.8, -6862.1)])

    elif key == "hafen_sued_ufer":
        # Full south peninsula riverfront promenade + quay wall + railing (x>=7490)
        sq_b4 = [p for p in QUAY_SQ if p[0] >= 7490.0]
        sp_b4 = [p for p in QUAY_SP if p[0] >= 7490.0]
        add_promenade_strip(sc, sp_b4, width=3.3, paver=PROM_MAT_B)
        add_quay_wall(sc, sq_b4, wall_h=0.84, thick=0.74)
        add_quay_railing(sc, sq_b4, height=0.98, post_spacing=2.9)
        # Cycle 6: Historic basalt cobblestone churchyard north/NW terrace replacing bare FSB lawn
        # in foreground of sv_commons_07 & sv_commons_08, with weathered light sandstone retaining curb wall.
        add_kirche_north_terrace(sc)
        # Cycle 3/4: Raised stone planter beds + tight railing-side linden/oak rows along south promenade
        for (bx_p, bz_p) in ((7516.0, -7131.0), (7546.0, -7136.0), (7582.0, -7137.5), (7608.0, -7139.5),
                             (7502.0, -7126.0), (7528.0, -7136.0), (7536.0, -7072.0), (7572.0, -7056.0),
                             (7496.0, -7072.0), (7552.0, -7062.0)):
            add_stone_planter_bed(sc, bx_p, bz_p, length=3.6, width=1.25, along_x=True,
                                  shrub_h=0.88, block_box=bbox_box, double_shrub=True)
        # Cycle 4: Galvanized quay ladders on south peninsula quay face (water side = North / -Z)
        for (lx_q, lz_q) in ((7524.0, -7139.05), (7560.0, -7143.12), (7596.0, -7146.74)):
            add_quay_ladder(sc, lx_q, lz_q, 0.0, -1.0, bottom_y=137.12)
        add_extra_lamps_benches(
            sc,
            lamps=[(7500.0, -7124.0, 7.6), (7530.0, -7135.0, 7.6), (7560.0, -7139.0, 7.6),
                   (7590.0, -7141.0, 7.6), (7612.0, -7143.0, 7.6), (7550.0, -7052.0, 8.0),
                   (7598.0, -6990.0, 8.0)],
            benches=[(7510.0, -7126.0, 180.0), (7540.0, -7134.0, 180.0), (7570.0, -7137.0, 175.0),
                     (7600.0, -7138.0, 165.0), (7524.0, -7054.0, 90.0)],
            bbox_box=bbox_box,
        )
        explicit_trees = [
            (7508.0, -7116.0, "linden", 0.96, 25.0), (7524.0, -7130.0, "linden", 0.88, 95.0),
            (7538.0, -7121.0, "oak", 0.92, 115.0), (7556.0, -7134.0, "linden", 0.88, 160.0),
            (7570.0, -7126.0, "linden", 0.94, 200.0), (7586.0, -7136.0, "linden", 0.86, 240.0),
            (7600.0, -7129.0, "birch", 0.88, 290.0), (7614.0, -7139.0, "linden", 0.86, 340.0),
            (7556.0, -7052.0, "linden", 0.90, 55.0), (7604.0, -6996.0, "linden", 0.88, 160.0),
            (7644.0, -7106.0, "oak", 0.90, 230.0),
        ]
        add_hedge_safe(sc, [(7544.0, -7102.0), (7560.0, -7104.0), (7576.0, -7102.0)],
                       height=1.12, width=0.80, seed=411, block_box=bbox_box)
        add_hedge_safe(sc, [(7532.0, -7048.0), (7546.0, -7044.0)],
                       height=1.06, width=0.76, seed=412, block_box=bbox_box)
        add_planter_safe(sc, 7520.0, -7048.0, yaw=15.0, seed=41, block_box=bbox_box)
        add_bollard_safe(sc, 7496.0, -7118.0, block_box=bbox_box)
        add_bollard_safe(sc, 7500.0, -7122.0, block_box=bbox_box)
        add_bollard_safe(sc, 7620.0, -7138.0, block_box=bbox_box)
        add_bollard_safe(sc, 7624.0, -7134.0, block_box=bbox_box)
        add_stvo_safe(sc, 7506.0, -7106.0, yaw=150.0, code="Z215", block_box=bbox_box)
        add_crosswalk_safe(sc, (7568.7, -7008.5), (7565.2, -7003.7), width=3.2, style="zebra")
        add_crosswalk_safe(sc, (7525.0, -7042.5), (7521.3, -7037.9), width=3.0, style="cycle_red_bike")
        add_curb_safe(sc, [(7540.9, -7079.6), (7539.9, -7081.4), (7538.9, -7083.1), (7537.9, -7084.8),
                           (7536.9, -7086.6), (7535.9, -7088.3), (7534.9, -7090.0), (7533.9, -7091.8),
                           (7532.9, -7093.5)])
        add_curb_safe(sc, [(7574.0, -7072.7), (7573.4, -7074.6), (7572.8, -7076.6), (7572.2, -7078.5),
                           (7571.6, -7080.4), (7571.0, -7082.3), (7570.4, -7084.2), (7569.8, -7086.1),
                           (7569.3, -7088.0), (7568.7, -7089.9), (7568.1, -7091.8)])
        add_curb_safe(sc, [(7513.3, -7041.0), (7514.9, -7039.8), (7516.4, -7038.5), (7518.0, -7037.3),
                           (7519.6, -7036.0), (7521.1, -7034.8), (7522.7, -7033.5), (7524.2, -7032.3),
                           (7525.8, -7031.0), (7527.4, -7029.8), (7528.9, -7028.5), (7530.5, -7027.3),
                           (7532.0, -7026.0), (7533.6, -7024.8)])

    elif key == "schillstrasse_north":
        # Cycle 3: Audi Zentrum forecourt dressing (paved apron, EV pylons, 4 flagpoles, hedges)
        add_dressed_plazas(sc, key, bbox_box)
        add_extra_lamps_benches(
            sc,
            lamps=[(7718.0, -6826.0, 8.0), (7756.0, -6876.0, 8.0), (7772.0, -6916.0, 8.0),
                   (7808.0, -6830.0, 8.0), (7816.0, -6772.0, 8.0), (7738.0, -6770.0, 8.0),
                   (7788.0, -6722.0, 8.0)],
            benches=[(7724.0, -6832.0, 70.0), (7802.0, -6828.0, 110.0)],
            bbox_box=bbox_box,
        )
        explicit_trees = [
            (7774.0, -6944.0, "linden", 0.90, 60.0), (7792.0, -6876.0, "linden", 0.88, 165.0),
            (7748.0, -6832.0, "birch", 0.86, 245.0), (7814.0, -6804.0, "linden", 0.90, 20.0),
            (7770.0, -6762.0, "oak", 0.92, 105.0), (7832.0, -6912.0, "linden", 0.88, 190.0),
            (7712.0, -6740.0, "linden", 0.86, 275.0),
        ]
        add_hedge_safe(sc, [(7782.0, -6936.0), (7796.0, -6934.0)], height=1.05, width=0.75, seed=512, block_box=bbox_box)
        add_hedge_safe(sc, [(7810.0, -6856.0), (7818.0, -6844.0)], height=1.08, width=0.76, seed=513, block_box=bbox_box)
        add_planter_safe(sc, 7748.0, -6940.0, yaw=10.0, seed=51, block_box=bbox_box)
        add_planter_safe(sc, 7754.0, -6944.0, yaw=40.0, seed=52, block_box=bbox_box)
        add_planter_safe(sc, 7808.0, -6820.0, yaw=20.0, seed=53, block_box=bbox_box)
        add_bollard_safe(sc, 7742.0, -6938.0, block_box=bbox_box)
        add_bollard_safe(sc, 7738.0, -6934.0, block_box=bbox_box)
        add_stvo_safe(sc, 7756.0, -6948.0, yaw=70.0, code="Z205", block_box=bbox_box)
        add_crosswalk_safe(sc, (7787.8, -6958.5), (7781.1, -6954.0), width=3.2, style="zebra")
        add_crosswalk_safe(sc, (7792.6, -6886.6), (7789.5, -6891.7), width=3.2, style="zebra")
        add_crosswalk_safe(sc, (7704.0, -6819.5), (7700.0, -6823.8), width=3.0, style="cycle_red_bike")
        add_crosswalk_safe(sc, (7739.6, -6849.7), (7735.9, -6854.4), width=3.0, style="zebra")
        add_curb_safe(sc, [(7689.5, -6804.0), (7688.4, -6802.4), (7687.2, -6800.7), (7686.1, -6799.1),
                           (7684.9, -6797.4), (7683.8, -6795.8), (7682.6, -6794.2), (7681.5, -6792.5),
                           (7680.4, -6790.9)])
        add_curb_safe(sc, [(7810.8, -6851.5), (7811.1, -6849.5), (7811.4, -6847.5), (7811.8, -6845.6),
                           (7812.1, -6843.6), (7812.4, -6841.6), (7812.7, -6839.6), (7813.1, -6837.7),
                           (7813.4, -6835.7), (7813.7, -6833.7)])

    elif key == "schillstrasse_south":
        # Harbor basin north bank promenade + continuous quay wall + railing
        add_promenade_strip(sc, QUAY_BP, width=3.0, paver=PROM_MAT_B)
        # Cycle 6: Quay-side granite apron strip between harbor quay wall and promenade
        # (replaces bare bright-green FSB terrain right behind quay railing in harbor barge shots!)
        QUAY_BA = [(x, round(z + 2.05, 2)) for (x, z) in QUAY_BQ]
        add_promenade_strip(sc, QUAY_BA, width=3.2, paver=PROM_MAT_B)
        add_quay_wall(sc, QUAY_BQ, wall_h=0.82, thick=0.72)
        add_quay_railing(sc, QUAY_BQ, height=0.96, post_spacing=3.0)
        # Bespoke MVZ MS Fulda river clinic barge moored in basin (Cycle 4)
        add_harbor_barge(sc)
        # Cycle 4/5: Weathered timber navigational dolphin piles in the harbor basin + quay ladders
        for di, (dx_d, dz_d, top_d, beacon) in enumerate((
            (7724.0, -7088.5, 139.05, False),
            (7732.0, -7091.0, 139.25, True),
            (7741.0, -7091.0, 138.95, False),
            (7748.0, -7085.5, 138.72, False),
            (7780.0, -7089.0, 139.02, False),
            (7808.0, -7095.8, 139.35, True),
            (7818.0, -7095.0, 139.02, False),
            (7828.0, -7097.0, 139.12, False),
        )):
            add_dolphin_pile(sc, dx_d, dz_d, top_y=top_d, seed=610 + di, with_beacon=beacon)
        # Small weathered rowing dinghy moored beside the harbor basin dolphins (clear deeper water gy=137.26)
        dg_x, dg_z, dg_yaw = 7750.5, -7082.0, 34.0
        if sc.ground_y(dg_x, dg_z) < 137.48:
            dg_r = math.radians(dg_yaw)
            dg_cs, dg_sn = math.cos(dg_r), math.sin(dg_r)
            def dgp(u, v, y_off):
                return (dg_x + u * dg_cs - v * dg_sn, 137.74 + y_off, dg_z + u * dg_sn + v * dg_cs)
            # gunwale rim (flat ring at +0.02m over water) + dark inner well
            add_sign_quad_world(sc, dgp(-1.55, -0.62, 0.0), dgp(1.55, -0.62, 0.0),
                                dgp(1.55, 0.62, 0.0), dgp(-1.55, 0.62, 0.0), "BargeTimberDE")
            add_sign_quad_world(sc, dgp(-1.25, -0.44, 0.015), dgp(1.25, -0.44, 0.015),
                                dgp(1.25, 0.44, 0.015), dgp(-1.25, 0.44, 0.015), "BargeHullDarkDE")
            # 2 wooden thwarts & bow/stern gunwale skids
            for tu in (-0.55, 0.55):
                add_world_box(sc, min(dgp(tu, -0.56, 0.0)[0], dgp(tu, 0.56, 0.0)[0]),
                              dgp(0, 0, -0.45)[1], min(dgp(tu, -0.56, 0.0)[2], dgp(tu, 0.56, 0.0)[2]),
                              max(dgp(tu, -0.56, 0.0)[0], dgp(tu, 0.56, 0.0)[0]),
                              dgp(0, 0, 0.04)[1], max(dgp(tu, -0.56, 0.0)[2], dgp(tu, 0.56, 0.0)[2]),
                              "BargeTimberDE")
            # mooring painter from bow to dolphin (7732,-7091)
            add_beam_world(sc, dgp(1.55, 0.0, 0.0), (7732.0, 138.38, -7091.0), half_w=0.022, mat="CatenaryWireDE", half_h=0.022)
        # Cycle 4: Galvanized quay ladders on harbor basin quay face (water side = North / -Z)
        for (lx_q, lz_q) in ((7720.0, -7084.45), (7744.0, -7086.52), (7804.0, -7087.87), (7828.0, -7093.02)):
            add_quay_ladder(sc, lx_q, lz_q, 0.0, -1.0, bottom_y=137.06)
        # Cycle 3/4: Riverfront cafe terrace on east harbor plaza + dry-bank stone tree beds
        add_riverfront_cafe_terrace(sc, bbox_box, gt)
        for (bx_p, bz_p) in ((7718.0, -7071.0), (7736.0, -7073.2), (7790.0, -7069.2), (7808.0, -7077.0),
                             (7712.0, -7076.0), (7736.0, -7079.0), (7814.0, -7079.5), (7826.0, -7083.0),
                             (7838.0, -7085.0), (7802.0, -7084.0)):
            add_stone_planter_bed(sc, bx_p, bz_p, length=3.2, width=1.15, along_x=True,
                                  shrub_h=0.86, block_box=bbox_box, double_shrub=True)
        add_extra_lamps_benches(
            sc,
            lamps=[(7714.0, -7078.0, 7.8), (7736.0, -7080.0, 7.8), (7758.0, -7066.0, 7.8),
                   (7782.0, -7068.0, 7.8), (7806.0, -7078.0, 7.8), (7832.0, -7088.0, 7.8),
                   (7724.0, -7002.0, 8.0), (7750.0, -6992.0, 8.0)],
            benches=[(7722.0, -7078.0, 180.0), (7748.0, -7076.0, 185.0), (7774.0, -7066.0, 175.0),
                     (7798.0, -7070.0, 165.0), (7826.0, -7084.0, 180.0)],
            bbox_box=bbox_box,
        )
        explicit_trees = [
            (7710.0, -7064.0, "linden", 0.94, 15.0), (7746.0, -7054.0, "oak", 0.90, 110.0),
            (7727.5, -7069.5, "linden", 0.86, 170.0), (7768.0, -7057.5, "birch", 0.84, 250.0),
            (7790.0, -7054.0, "linden", 0.92, 205.0), (7826.0, -7060.0, "birch", 0.86, 300.0),
            (7810.0, -7075.0, "linden", 0.86, 65.0), (7836.0, -7084.5, "linden", 0.84, 140.0),
            (7722.0, -6994.0, "linden", 0.88, 50.0), (7780.0, -6996.0, "linden", 0.90, 140.0),
            (7830.0, -7004.0, "oak", 0.88, 230.0), (7712.0, -7034.0, "birch", 0.86, 320.0),
        ]
        add_hedge_safe(sc, [(7716.0, -7062.0), (7730.0, -7058.0), (7744.0, -7054.0)],
                       height=1.10, width=0.78, seed=511, block_box=bbox_box)
        add_hedge_safe(sc, [(7798.0, -7060.0), (7814.0, -7064.0)],
                       height=1.05, width=0.75, seed=514, block_box=bbox_box)
        add_planter_safe(sc, 7722.0, -7048.0, yaw=15.0, seed=54, block_box=bbox_box)
        add_planter_safe(sc, 7812.0, -7058.0, yaw=30.0, seed=55, block_box=bbox_box)
        add_bollard_safe(sc, 7718.0, -7060.0, block_box=bbox_box)
        add_bollard_safe(sc, 7722.0, -7056.0, block_box=bbox_box)
        add_bollard_safe(sc, 7786.0, -7058.0, block_box=bbox_box)
        add_bollard_safe(sc, 7790.0, -7054.0, block_box=bbox_box)
        add_stvo_safe(sc, 7714.0, -7046.0, yaw=160.0, code="Z274-50", block_box=bbox_box)
        add_crosswalk_safe(sc, (7786.7, -6960.1), (7780.0, -6955.7), width=3.2, style="zebra")

    # Tram rails + catenary wires/masts in this block
    add_tram_corridor(sc, gt, sp["box"], mast_pts=MAST_PTS)

    # Explicit trees first (within block bounds)
    for (tx, tz, spc, scl, yw) in explicit_trees:
        add_tree_safe(sc, tx, tz, species=spc, scale=scl, yaw=yw, block_box=bbox_box)

    # Deterministic native tree scatter to reach target density
    n_auto = scatter_trees(sc, sp["box"], all_bld_aabbs, sp.get("tree_target", 18), seed=700 + sum(ord(c) for c in key))
    print(f"  [trees] explicit={len(explicit_trees)} auto={n_auto} total_so_far={len(TREE_POSITIONS)}", flush=True)

    # Guarantee alphaMode=MASK foliage material in every block (short local hedge)
    if not any(m in ("BotanicalLeafMaskDE", "BotanicalLeafDarkDE") for m in sc.mesh.face_mats):
        found_hedge = False
        for gx in range(int(bbox_box[0] + 4), int(bbox_box[1] - 14), 5):
            for gz in range(int(bbox_box[2] + 4), int(bbox_box[3] - 4), 5):
                if found_hedge:
                    break
                seg = [(float(gx), float(gz)), (float(gx + 3), float(gz)),
                       (float(gx + 6), float(gz)), (float(gx + 9), float(gz))]
                if all(is_clear(sc, q[0], q[1], pad=1.6, min_y=137.85) for q in seg):
                    if add_hedge_safe(sc, seg, height=1.0, width=0.72, seed=991, block_box=bbox_box):
                        found_hedge = True
            if found_hedge:
                break

    # Ensure the newly added custom materials get registered in the material bank before export
    for mn in list(sc.mat_bank._tex_specs.keys()):
        if mn in sc.mesh.face_mats:
            sc.mat_bank.get(mn)
    for mn in list(sc.mat_bank._solid_specs.keys()):
        if mn in sc.mesh.face_mats:
            sc.mat_bank.get(mn)

    glb_path = os.path.join(OUT_DIR, f"{sp['id']}.glb")
    manifest_path = os.path.join(SDIR, "build", f"{sp['id']}_manifest.json")
    ok, report = sc.build_and_verify(glb_path, max_mib=MAX_MIB, out_manifest_json=manifest_path, raise_on_fail=False)
    print(f"[KS-011] {sp['id']}: ok={ok} size={report.get('size_mib')}MiB verts={report.get('verts')} "
          f"tris={report.get('tris')} blds={added}/{len(sub)} road_hits={report.get('road_hits')} "
          f"lev={report.get('max_levitation_m')} wheel_sink={report.get('wheel_sink_m')} "
          f"lamps={report.get('lamp_count')} trees={len(report.get('tree_instances') or [])}", flush=True)
    if not ok:
        print("  [ERRORS]", report.get("errors"))

    return {
        "scene": sc,
        "id": sp["id"],
        "name": sp["name"],
        "glb": glb_path,
        "report": report,
        "extra_masks": [{"minX": bx0, "maxX": bx1, "minZ": bz0, "maxZ": bz1}],
    }


def main():
    import json
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(os.path.join(SDIR, "build"), exist_ok=True)
    gt = kbk.load_sector_gt(SECTOR_ID)
    sec = gt["sector"]
    seed_existing_trees()

    # Filter tiny slivers and exact-ish duplicate overlapping footprints (e.g. xfD3 under xfCZ)
    raw_blds = []
    for b in gt["buildings"]:
        if float(b.get("area_m2") or 0.0) < 14.0 and not b.get("name") and not b.get("shop_name"):
            continue
        # preserve both bespoke way/197664532 church and xfCM school
        raw_blds.append(b)
    raw_blds.sort(key=lambda b: (-1 if (b.get("name") or b.get("shop_name")) else 0,
                                 -float(b.get("area_m2") or 0.0)))
    kept_blds = []
    seen_polys = {}
    for b in raw_blds:
        if b.get("id") in ("way/197664532", "Building_DEHE06180000xfCM"):
            kept_blds.append(b)
            continue
        dup = False
        for k in kept_blds:
            if math.hypot(float(b["cx"]) - float(k["cx"]), float(b["cz"]) - float(k["cz"])) < 1.5 \
               and abs(float(b.get("height_m") or 0.0) - float(k.get("height_m") or 0.0)) < 2.0:
                dup = True
                break
            # also skip xfD3 which sits inside same-small annex as xfCZ
            if b.get("id") == "Building_DEHE06180000xfD3" and k.get("id") == "Building_DEHE06180000xfCZ":
                dup = True
                break
        if not dup:
            # Deduplicate identical composite polygons shared by multiple LoD2 records
            # (e.g. crescent strip records all pointing at the same OSM polygon)
            sig = tuple(sorted((round(float(p[0]), 0), round(float(p[1]), 0)) for p in b["polygon_world"]))
            if len(b["polygon_world"]) > 4 and sig in seen_polys:
                k0 = seen_polys[sig]
                # Keep the record with a name/shop, else taller one
                b_pref = 1 if (b.get("name") or b.get("shop_name")) else 0
                k_pref = 1 if (k0.get("name") or k0.get("shop_name")) else 0
                b_h = float(b.get("height_m") or 0.0)
                k_h = float(k0.get("height_m") or 0.0)
                if (b_pref, b_h) > (k_pref, k_h):
                    kept_blds.remove(k0)
                    kept_blds.append(b)
                    seen_polys[sig] = b
                continue
            if len(b["polygon_world"]) > 4:
                seen_polys[sig] = b
            kept_blds.append(b)

    all_aabbs = []
    for b in kept_blds:
        xs = [float(p[0]) for p in b["polygon_world"]]
        zs = [float(p[1]) for p in b["polygon_world"]]
        all_aabbs.append((min(xs), max(xs), min(zs), max(zs)))

    groups = {sp["key"]: [] for sp in BLOCK_SPECS}
    for b in kept_blds:
        groups[block_of_building(float(b["cx"]), float(b["cz"]))].append(b)

    print("[KS-011] Building counts per block:")
    for sp in BLOCK_SPECS:
        print(f"  {sp['id']}: {len(groups[sp['key']])} buildings")

    scene_specs = []
    for sp in BLOCK_SPECS:
        spec = build_block(gt, sp, groups[sp["key"]], all_aabbs)
        scene_specs.append(spec)

    # Atomic registration via kbk.register_sector_scenes (0 mask overlaps, disjoint tight masks)
    sup = list(sec.get("existing_landmark_ids") or [])
    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=sup)
    print("\n[KS-011] Registration result keys:", {k: res.get(k) for k in ("count", "glbs", "trees", "mask_overlaps") if isinstance(res, dict) and k in res})
    for spec in scene_specs:
        rep = spec["report"]
        print(f"  {spec['id']}: ok={rep.get('ok')} size={rep.get('size_mib')}MiB "
              f"tris={rep.get('tris')} road_hits={rep.get('road_hits')} "
              f"lev={rep.get('max_levitation_m')} errors={rep.get('errors')}")
    if not all(s["report"].get("ok") for s in scene_specs):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
