#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-008 -- Weinberg / Grimmwelt / Sepulkralmuseum (Kassel Suedstadt, Tier 1 Hero)
Cycle 4 Builder.

Builds 5 strictly disjoint full-height vertical strip sub-block GLBs (<= 3.45 MiB):
  1. ks008_grimmwelt_weinberg_hero  (x 6050..6350): Grimmwelt Kassel hero (stepped pale
     limestone, panoramic south glazing, rooftop terrace, grand public stair, red sign),
     Weinberg terraced stone retaining walls & paths, Wimmel-Denkmal, hospital twin wings,
     Amtsgericht, Murhardsche Bibliothek, Hessisches Landesmuseum, Hoelkesches Haus,
     east blocks, park benches/planters/bollards, native trees.
  2. ks008_suedstadt_west_1         (x 5760..5853): Suedstadt west perimeter blocks,
     Hermann-Schafft-Haus, Volkshochschule, shops, trees.
  3. ks008_suedstadt_mitte_2        (x 5853..5911): Kreishaus Nebengebaeude, Suedstadt
     residential blocks, shops.
  4. ks008_suedstadt_mitte_3        (x 5911..5962): dense Suedstadt residential blocks,
     shops, entries.
  5. ks008_sepulkral_nord_4         (x 5962..6050): Museum fuer Sepulkralkultur hero
     (two joined hipped-slate museum wings, tall casement windows, south sculpture garden
     with memorial stones & hedges), SPD-Bezirk, Weinbergstrasse and Frankfurter Nord blocks.

Strictly ASCII / English (zero Cyrillic, zero forbidden hedge core tokens).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import sys
from PIL import Image, ImageDraw, ImageFont

SECTOR_ID = "KS-008"
SECTOR_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-008"
BUILD_DIR = os.path.join(SECTOR_DIR, "build")
EXPORTS_DIR = os.path.join(SECTOR_DIR, "exports")
LANDMARKS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
MODELS_ROOT = "/home/user/Projects/drivesim/driving-simulator.blend/models"
for _p in (
    os.path.join(MODELS_ROOT, "baunatal_redzone_v300"),
    os.path.join(MODELS_ROOT, "baunatal_redzone_v300", "mapkit"),
    os.path.join(MODELS_ROOT, "baunatal_v300"),
    os.path.join(MODELS_ROOT, "kassel_v400", "tools"),
):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

import mapkit
from mapkit import MapScene, furniture_de
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh

SECTOR_BBOX = (5760.0, 6350.0, -6520.0, -6100.0)

# 6 strictly disjoint full-height sub-block strips covering the entire sector bbox
STRIPS = [
    {
        "id": "ks008_grimmwelt_weinberg_hero",
        "name": "KS-008 Grimmwelt, Weinberg Terraces & Weinbergstrasse",
        "x0": 6050.0, "x1": 6350.0, "z0": -6395.0, "z1": -6100.0,
        "mask": (6050.05, 6349.75, -6394.95, -6100.25),
    },
    {
        "id": "ks008_ost_kultur_nord_5",
        "name": "KS-008 Ost Kulturmeile (Amtsgericht, Murhard, Landesmuseum)",
        "x0": 6050.0, "x1": 6350.0, "z0": -6520.0, "z1": -6395.0,
        "mask": (6050.05, 6349.75, -6519.75, -6395.05),
    },
    {
        "id": "ks008_suedstadt_west_1",
        "name": "KS-008 Suedstadt West Blocks",
        "x0": 5760.0, "x1": 5853.0, "z0": -6520.0, "z1": -6100.0,
        "mask": (5760.25, 5852.95, -6519.75, -6100.25),
    },
    {
        "id": "ks008_suedstadt_mitte_2",
        "name": "KS-008 Suedstadt Mitte West",
        "x0": 5853.0, "x1": 5911.0, "z0": -6520.0, "z1": -6100.0,
        "mask": (5853.05, 5910.95, -6519.75, -6100.25),
    },
    {
        "id": "ks008_suedstadt_mitte_3",
        "name": "KS-008 Suedstadt Mitte Ost",
        "x0": 5911.0, "x1": 5962.0, "z0": -6520.0, "z1": -6100.0,
        "mask": (5911.05, 5961.95, -6519.75, -6100.25),
    },
    {
        "id": "ks008_sepulkral_nord_4",
        "name": "KS-008 Sepulkralkultur, Weinbergstrasse & Frankfurter Nord",
        "x0": 5962.0, "x1": 6050.0, "z0": -6520.0, "z1": -6100.0,
        "mask": (5962.05, 6049.95, -6519.75, -6100.25),
    },
]

# Extra solid materials registered once per scene
EXTRA_SOLID_MATS = {
    "KS008LightLimestoneDE": ((0.70, 0.68, 0.63), 0.80, 0.0, 0.22),
    "KS008LimestoneTrimDE": ((0.82, 0.79, 0.71), 0.72, 0.0, 0.24),
    "KS008MuschelkalkDE": ((0.69, 0.65, 0.55), 0.84, 0.0, 0.22),
    "KS008MuschelkalkCapDE": ((0.81, 0.78, 0.69), 0.78, 0.0, 0.24),
    "KS008DeckTimberDE": ((0.31, 0.23, 0.16), 0.82, 0.0, 0.16),
    "KS008RoofTerraceDE": ((0.34, 0.33, 0.31), 0.85, 0.0, 0.16),
    "KS008MemorialStoneDE": ((0.24, 0.24, 0.25), 0.74, 0.04, 0.28),
    "KS008BronzePlaqueDE": ((0.17, 0.13, 0.07), 0.45, 0.68, 0.45),
    "KS008GravelPathDE": ((0.52, 0.47, 0.38), 0.92, 0.0, 0.12),
    "KS008RedSignDE": ((0.58, 0.045, 0.040), 0.42, 0.18, 0.42),
    "KS008DarkBasaltDE": ((0.12, 0.12, 0.13), 0.74, 0.04, 0.26),
    "RM_ZebraStripeDE": ((0.86, 0.86, 0.82), 0.78, 0.0, 0.20),
    "RM_CycleRedDE": ((0.46, 0.085, 0.065), 0.78, 0.0, 0.20),
    "KS008JointSlabDE": ((0.57, 0.56, 0.53), 0.82, 0.0, 0.18),
    "KS008PergolaSteelDE": ((0.56, 0.55, 0.52), 0.55, 0.32, 0.30),
    "KS008PlanterFaceDE": ((0.44, 0.43, 0.40), 0.82, 0.0, 0.18),
    "KS008HospitalCreamDE": ((0.70, 0.68, 0.61), 0.76, 0.0, 0.22),
    "KS008HospitalTrimDE": ((0.82, 0.80, 0.75), 0.62, 0.0, 0.26),
    "KS008AwningBlueDE": ((0.06, 0.16, 0.36), 0.80, 0.0, 0.16),
    "KS008AwningGreenDE": ((0.08, 0.24, 0.12), 0.80, 0.0, 0.16),
    "KS008AwningOchreDE": ((0.44, 0.28, 0.06), 0.80, 0.0, 0.16),
    "KS008AwningCreamDE": ((0.68, 0.62, 0.48), 0.80, 0.0, 0.16),
    "KS008TimetablePaperDE": ((0.86, 0.85, 0.80), 0.88, 0.0, 0.14),
    "KS008BinAnthraciteDE": ((0.10, 0.10, 0.11), 0.58, 0.25, 0.34),
    "KS008ZincFlashingDE": ((0.115, 0.125, 0.140), 0.44, 0.55, 0.42),
    "KS008CatenaryWireDE": ((0.085, 0.090, 0.100), 0.52, 0.55, 0.30),
    "KS008CatenaryMastDE": ((0.24, 0.25, 0.26), 0.56, 0.48, 0.30),
    "BaumscheibeSoilDE": ((0.085, 0.068, 0.048), 0.96, 0.0, 0.08),
}

# Validated clear tram-catenary mast stations along Frankfurter Strasse tram reservation
# (world x, world z, rail0 x, rail0 z, rail1 x, rail1 z), 15 masts ~26m apart, all clear of asphalt/trees/lamps.
FRANKFURTER_CATENARY_STATIONS = [
    (6336.30, -6380.69, 6334.77, -6381.48, 6337.82, -6379.90),
    (6324.46, -6357.53, 6322.94, -6358.33, 6325.97, -6356.73),
    (6312.62, -6334.41, 6311.11, -6335.18, 6314.13, -6333.64),
    (6302.12, -6313.92, 6300.64, -6314.70, 6303.61, -6313.13),
    (6288.50, -6289.39, 6287.16, -6290.18, 6289.84, -6288.60),
    (6271.52, -6267.92, 6270.41, -6269.07, 6272.63, -6266.78),
    (6251.42, -6251.14, 6250.44, -6252.51, 6252.39, -6249.78),
    (6228.16, -6238.85, 6227.47, -6240.47, 6228.85, -6237.23),
    (6203.27, -6230.56, 6202.85, -6232.27, 6203.69, -6228.85),
    (6177.68, -6225.52, 6177.36, -6227.19, 6178.00, -6223.84),
    (6152.08, -6220.95, 6151.75, -6222.68, 6152.41, -6219.23),
    (6127.26, -6214.18, 6126.76, -6215.61, 6127.76, -6212.74),
    (6103.72, -6203.75, 6103.00, -6205.16, 6104.43, -6202.35),
    (6082.75, -6189.18, 6081.58, -6190.48, 6083.93, -6187.87),
    (6063.90, -6171.47, 6062.66, -6172.71, 6065.14, -6170.24),
]

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "brick_sand_de", "brick_red_de", "stone_wall_de",
]

# Unique non-repeating Suedstadt tenant shop/cafe signage pools per block (Cycle 5 shared signage atlas)
SUEDSTADT_TENANT_POOLS = {
    "ks008_suedstadt_west_1": [
        "Reparier Cafe", "Baeckerei Engel", "Salon Haarwerk", "Apotheke West",
        "Buchladen Grimm", "Blumenhaus Flora", "Drogerie Held", "Optik Kassel",
        "Reinigung Suedstadt", "Kiosk Weinberg", "Fahrradwerkstatt", "Eiscafe Venezia",
        "Textilwerk Sued", "Schreibwaren Klinger", "Bistro Frankfurter", "Fleischerei Krug",
    ],
    "ks008_suedstadt_mitte_2": [
        "Cafe Suedstadt", "Konditorei Linden", "Praxis Dr. Weber", "Feinkost Hesse",
        "Bioladen Erlenhof", "Pizzeria Da Marco", "Weinstube Weinberg", "Buchhandlung Murhard",
        "Modehaus Luise", "Uhren & Schmuck Hahn", "Reisebuero Weinberg", "Schuhhaus Siebert",
        "Friseur Kopfkino", "Malerbetrieb Roth", "Steuerberatung Berg", "Wohnen am Weinberg",
    ],
    "ks008_suedstadt_mitte_3": [
        "Antiquariat Jenior", "Valesca Layda", "Cafe am Weinberg", "Galerie Weinberg",
        "Kunsthandlung Grimm", "Teehaus Ost", "Druckerei Sander", "Schneiderei Ilse",
        "Kosmetik Rosengarten", "Fahrschule Suedstadt", "Physio Weinberg", "Zahnarztpraxis Lenz",
        "Gartenbau Kassel", "Partyservice Vogel", "Foto Atelier Sued", "Buecherstube Ost",
    ],
    "ks008_sepulkral_nord_4": [
        "Valesca Layda", "Weinberg Apotheke", "Cafe Sepulkral", "Blumenwerk Nord",
        "Antik & Sammler", "Papeterie Nord", "Bistro am Museum", "Tischlerei Berg",
        "Glaserei Sued", "Weinhandlung Kassel", "Sanitaetshaus Nord", "Hutmacherin Clara",
        "Baeckerei am Weinberg", "Feinkost Marbach", "Kunst & Rahmen", "Elektro Maric",
    ],
}
TENANT_SIGN_PALETTES = [
    ((36, 62, 98), (248, 246, 238)),
    ((132, 32, 26), (250, 246, 234)),
    ((30, 86, 54), (248, 246, 238)),
    ((74, 44, 28), (248, 240, 224)),
    ((42, 42, 48), (244, 240, 230)),
    ((120, 78, 18), (250, 246, 234)),
]
TENANT_ACCENT_MATS = [
    "KS008AwningBlueDE", "RedSteelDE", "KS008AwningGreenDE",
    "KS008AwningOchreDE", "KS008BinAnthraciteDE", "KS008AwningCreamDE",
]
# Shared signage atlases per Suedstadt block: two 384x256 sheets (A & B), each 8 rows of 384x32 cells
# (matches compaction max opaque side 384 so rows stay crisp 32px tall; 16 unique names/block).
SIGN_ATLAS_W = 384
SIGN_ATLAS_H = 256
SIGN_ATLAS_ROWS = 8
SIGN_ATLAS_CH = 32
SHOP_ATLAS_KEY_PREFIX = "ShopSign_Atlas_"


def _atlas_font(size):
    for fp in ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
               "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
               "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
               "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, int(size))
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=int(size))
    except Exception:
        return ImageFont.load_default()


def _tenant_atlas_key(block_id, t_idx):
    return f"{SHOP_ATLAS_KEY_PREFIX}{block_id}_{'A' if int(t_idx) < 8 else 'B'}"


def _tenant_atlas_uv(t_idx):
    row = int(t_idx) % SIGN_ATLAS_ROWS
    v1 = 1.0 - row / float(SIGN_ATLAS_ROWS)
    v0 = 1.0 - (row + 1) / float(SIGN_ATLAS_ROWS)
    return (0.0, v0, 1.0, v1)


def ensure_shop_atlases(scene, block_id):
    """Create 1-2 shared baseline-SOF0 384x256 PIL shop signage atlases per Suedstadt block."""
    pool = SUEDSTADT_TENANT_POOLS.get(block_id)
    if not pool:
        return
    os.makedirs(scene.mat_bank.cache_dir, exist_ok=True)
    for sheet_i, suffix in enumerate(("A", "B")):
        names = pool[sheet_i * 8:(sheet_i + 1) * 8]
        key = _tenant_atlas_key(block_id, sheet_i * 8)
        path = os.path.join(scene.mat_bank.cache_dir, f"mk_ks008_{key.lower()}.jpg")
        if key in scene.mat_bank._proc_files and os.path.exists(path):
            continue
        im = Image.new("RGB", (SIGN_ATLAS_W, SIGN_ATLAS_H), (30, 34, 40))
        dr = ImageDraw.Draw(im)
        for row, text in enumerate(names):
            k = sheet_i * 8 + row
            bg_c, fg_c = TENANT_SIGN_PALETTES[k % len(TENANT_SIGN_PALETTES)]
            y0 = row * SIGN_ATLAS_CH
            y1 = y0 + SIGN_ATLAS_CH
            dr.rectangle([0, y0, SIGN_ATLAS_W, y1], fill=bg_c)
            dr.line([(0, y0), (SIGN_ATLAS_W, y0)], fill=(16, 18, 22), width=1)
            dr.rectangle([5, y0 + 3, SIGN_ATLAS_W - 6, y1 - 4], outline=fg_c, width=2)
            size = 22 if len(text) <= 17 else (19 if len(text) <= 21 else 16)
            fnt = _atlas_font(size)
            bb = dr.textbbox((0, 0), text, font=fnt)
            while (bb[2] - bb[0]) > (SIGN_ATLAS_W - 36) and size > 11:
                size -= 1
                fnt = _atlas_font(size)
                bb = dr.textbbox((0, 0), text, font=fnt)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            tx = (SIGN_ATLAS_W - tw) // 2 - bb[0]
            ty = y0 + (SIGN_ATLAS_CH - th) // 2 - bb[1]
            dr.text((tx, ty), text, font=fnt, fill=fg_c)
        im.save(path, format="JPEG", quality=90, optimize=True, progressive=False, subsampling=0)
        with open(path, "rb") as _bf:
            assert b"\xff\xc2" not in _bf.read(), f"Progressive SOF2 detected in {path}"
        scene.mat_bank._proc_files[key] = path


# Patch BuildingHandle._emit_shopfront_opening to honor per-tenant UV rects into the shared atlas
_SHOP_ATLAS_PATCHED = False


def _ensure_shop_atlas_patch():
    global _SHOP_ATLAS_PATCHED
    if _SHOP_ATLAS_PATCHED:
        return
    import mapkit.architecture as _arch
    _pending = {"uv": None}
    _orig_efq = _arch._emit_face_quad

    def _efq(scene, frame, u0, u1, y0, y1, out_d, mat_name, uv_rect=None, smooth=False):
        if (isinstance(mat_name, str) and mat_name.startswith(SHOP_ATLAS_KEY_PREFIX)
                and _pending["uv"] is not None):
            uv_rect = _pending["uv"]
        return _orig_efq(scene, frame, u0, u1, y0, y1, out_d, mat_name, uv_rect=uv_rect, smooth=smooth)

    _orig_shop = _arch.BuildingHandle._emit_shopfront_opening

    def _shop(self, fr, su0, su1, sy0, sh, cfg):
        sk = str(cfg.get("sign_key") or "")
        _pending["uv"] = cfg.get("sign_uv") if sk.startswith(SHOP_ATLAS_KEY_PREFIX) else None
        try:
            return _orig_shop(self, fr, su0, su1, sy0, sh, cfg)
        finally:
            _pending["uv"] = None

    _arch._emit_face_quad = _efq
    _arch.BuildingHandle._emit_shopfront_opening = _shop
    _SHOP_ATLAS_PATCHED = True


# Patch mapkit.verify GLB compaction to keep all 6 sub-blocks <= 2.95 MiB via 384px opaque textures
_COMPACT_PATCHED = False


def _ensure_compact_patch():
    global _COMPACT_PATCHED
    if _COMPACT_PATCHED:
        return
    import mapkit.verify as _mv
    import baunatal_core_fsb_utils as _fsu

    def _export_raw_and_compact(scene, out_glb, max_mib=3.45):
        import bpy
        _mv._flush_scene(scene)
        if bpy.app.background:
            bpy.ops.wm.read_factory_settings(use_empty=True)
        obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
        print(f"  [mapkit] {scene.name}: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, "
              f"{scene.mesh.triangle_count()} tris", flush=True)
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
        target_mb = min(float(max_mib), 3.10)
        orig_sz, final_sz, last_err = None, None, None
        for jq, max_op, lim in (
            (86, 384, target_mb), (82, 384, target_mb), (78, 384, target_mb),
            (74, 384, target_mb), (68, 384, target_mb), (62, 384, target_mb),
            (56, 320, target_mb), (50, 288, target_mb), (44, 256, target_mb),
        ):
            try:
                orig_sz, final_sz = _fsu.compact_and_validate_glb(
                    raw_glb, out_glb, max_mb=lim, max_opaque_side=max_op,
                    max_alpha_side=512, jpeg_quality=jq,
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

    _mv._export_raw_and_compact = _export_raw_and_compact
    _COMPACT_PATCHED = True

# Tiny nested LoD2 footprint duplicates (22-23 m2 garages 62-100% inside larger blocks)
SKIP_BUILDING_IDS = {
    "Building_DEHE06180001aEQc",
    "Building_DEHE06180000xd73",
}

os.makedirs(EXPORTS_DIR, exist_ok=True)


# ==============================================================================
# Geometry helpers
# ==============================================================================

def poly_signed_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_area(pts):
    return abs(poly_signed_area(pts))


def poly_centroid(pts):
    n = len(pts)
    return sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n


def ensure_ccw(pts):
    # World X East, world Z South -> physical CCW has negative shoelace
    if poly_signed_area(pts) > 0:
        return list(reversed(pts))
    return list(pts)


def clean_poly(poly, min_seg=0.35):
    pts = []
    for p in poly:
        x, z = float(p[0]), float(p[1])
        if not pts or math.hypot(x - pts[-1][0], z - pts[-1][1]) > min_seg:
            pts.append((x, z))
    if len(pts) >= 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < min_seg + 0.05:
        pts.pop()
    return pts


def rect_poly(cx, cz, w, d):
    hw, hd = w * 0.5, d * 0.5
    return [(cx - hw, cz - hd), (cx + hw, cz - hd), (cx + hw, cz + hd), (cx - hw, cz + hd)]


def _asphalt_near(scene, x, z, pad=0.45):
    if scene.is_asphalt(x, z):
        return True
    if pad <= 0.0:
        return False
    for ox, oz in ((pad, 0), (-pad, 0), (0, pad), (0, -pad),
                   (pad * 0.7, pad * 0.7), (-pad * 0.7, pad * 0.7),
                   (pad * 0.7, -pad * 0.7), (-pad * 0.7, -pad * 0.7)):
        if scene.is_asphalt(x + ox, z + oz):
            return True
    return False


def _point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-18) + xi):
            inside = not inside
        j = i
    return inside


def _poly_overlap_area(pa, ba, pb, bb, n=14):
    """Estimated true polygon-polygon overlap area (m2) by deterministic bbox grid sampling."""
    ox0 = max(ba[0], bb[0])
    ox1 = min(ba[1], bb[1])
    oz0 = max(ba[2], bb[2])
    oz1 = min(ba[3], bb[3])
    if ox1 <= ox0 or oz1 <= oz0:
        return 0.0
    dx = (ox1 - ox0) / float(n)
    dz = (oz1 - oz0) / float(n)
    c = 0
    for ix in range(n):
        x = ox0 + (ix + 0.5) * dx
        for iz in range(n):
            z = oz0 + (iz + 0.5) * dz
            if _point_in_poly(x, z, pa) and _point_in_poly(x, z, pb):
                c += 1
    return c * dx * dz


def _style_for(special_styles, bld_rec):
    if not special_styles:
        return None
    return (special_styles.get(bld_rec.get("name") or "", None) or
            special_styles.get(str(bld_rec.get("id") or ""), None))


def prep_building_fp(scene, bld_rec, forced_style=None):
    """Shared footprint preparation for both dedup selection and building emission."""
    style = forced_style or {}
    if style.get("polygon"):
        return safe_poly(scene, style["polygon"], min_area=14.0)
    shrink_fac = float(style.get("shrink", 1.0))
    poly_in = bld_rec["polygon_world"]
    if shrink_fac < 0.9999:
        root_fp = clean_poly(poly_in)
        if len(root_fp) < 3:
            return None
        rcx, rcz = poly_centroid(root_fp)
        poly_in = [(rcx + (p[0] - rcx) * shrink_fac, rcz + (p[1] - rcz) * shrink_fac) for p in root_fp]
    else:
        cp = clean_poly(poly_in)
        # Cycle 5: OBB simplification guarded by <= 12 verts and area growth <= 15% (avoids ballooning
        # L-shaped/complex footprints into oversized rectangles that collide with neighbours).
        if 8 < len(cp) <= 12:
            try:
                corners, _ = kbk.oriented_rect_from_poly(poly_in)
                if poly_area(corners) <= 1.15 * max(1.0, poly_area(cp)):
                    poly_in = corners
            except Exception:
                pass
    return safe_poly(scene, poly_in, min_area=14.0)


def safe_poly(scene, poly, min_area=12.0, pad=0.82):
    """Clean polygon and shrink toward centroid until densely clear of GM_ASPHALT and inside bbox."""
    pts = clean_poly(poly)
    if len(pts) < 3:
        return None
    if poly_area(pts) < min_area:
        return None
    cx, cz = poly_centroid(pts)
    for fac in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.76, 0.72, 0.68, 0.64, 0.60, 0.56, 0.52, 0.48):
        t = [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in pts]
        if any(not (SECTOR_BBOX[0] + 1.2 <= p[0] <= SECTOR_BBOX[1] - 1.2 and
                    SECTOR_BBOX[2] + 1.2 <= p[1] <= SECTOR_BBOX[3] - 1.2) for p in t):
            continue
        if poly_area(t) < min_area:
            return None
        ok = True
        n = len(t)
        for i in range(n):
            x0, z0 = t[i]
            x1, z1 = t[(i + 1) % n]
            L = math.hypot(x1 - x0, z1 - z0)
            ns = max(1, int(math.ceil(L / 0.65)))
            for k in range(ns + 1):
                x = x0 + (x1 - x0) * k / ns
                z = z0 + (z1 - z0) * k / ns
                if _asphalt_near(scene, x, z, pad=pad):
                    ok = False
                    break
            if not ok:
                break
        if ok and not _asphalt_near(scene, cx, cz, pad=pad):
            return ensure_ccw(t)
    return None


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat)


def add_oriented_bar(scene, wx, wy, wz, yaw, dx, dz, dy, mat):
    """Rotated box centered at world (wx, wy, wz); yaw in radians."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    yb, yt = wy - dy * 0.5, wy + dy * 0.5
    lb = [scene.to_local(cx, yb, cz) for cx, cz in corners]
    lt = [scene.to_local(cx, yt, cz) for cx, cz in corners]
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True)
    scene.mesh.add_quad_auto_uv(lb[0], lb[1], lb[2], lb[3], mat, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat)


def add_sloped_bar(scene, p0, p1, width, thick, mat):
    """3D sloped handrail/coping bar between world points p0=(x,y,z) and p1=(x,y,z)."""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    hl = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / hl, dx / hl
    hw, ht = width * 0.5, thick * 0.5
    def ring(p):
        return [
            (p[0] + nx * hw, p[1] - ht, p[2] + nz * hw),
            (p[0] - nx * hw, p[1] - ht, p[2] - nz * hw),
            (p[0] - nx * hw, p[1] + ht, p[2] - nz * hw),
            (p[0] + nx * hw, p[1] + ht, p[2] + nz * hw),
        ]
    ra = [scene.to_local(*q) for q in ring(p0)]
    rb = [scene.to_local(*q) for q in ring(p1)]
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(ra[i], ra[j], rb[j], rb[i], mat)
    scene.mesh.add_quad_auto_uv(ra[0], ra[1], ra[2], ra[3], mat)
    scene.mesh.add_quad_auto_uv(rb[0], rb[1], rb[2], rb[3], mat)


def add_facade_fins(scene, fr, count, y0_fn, y1_fn, depth=0.55, thick=0.34, mat="KS008LimestoneTrimDE",
                    margin=0.6, protrude_center=0.24):
    """Deep vertical architectural fins aligned cleanly to a building face frame."""
    L = float(fr["L"])
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    usable = max(0.5, L - 2.0 * margin)
    yaw = math.atan2(uz, ux)
    for k in range(count):
        uc = margin + usable * k / float(count - 1) if count > 1 else L * 0.5
        ya = y0_fn(uc) if callable(y0_fn) else y0_fn
        yb = y1_fn(uc) if callable(y1_fn) else y1_fn
        wx = p0x + ux * uc + nx * protrude_center
        wz = p0z + uz * uc + nz * protrude_center
        add_oriented_bar(scene, wx, 0.5 * (ya + yb), wz, yaw, thick, depth, yb - ya, mat)


def add_rooftop_pergola(scene, x0, x1, z0, z1, deck_y, posts_x, beam_z, mat="KS008PergolaSteelDE"):
    """Slatted steel pergola shade structure over Grimmwelt roof terrace."""
    top_y = deck_y + 2.65
    for px in posts_x:
        add_world_box(scene, px - 0.07, deck_y, z0 - 0.07, px + 0.07, top_y, z0 + 0.07, mat)
        add_world_box(scene, px - 0.07, deck_y, z1 - 0.07, px + 0.07, top_y, z1 + 0.07, mat)
    # Main longitudinal beams
    for pz in (z0, z1):
        add_world_box(scene, x0, top_y - 0.14, pz - 0.08, x1, top_y, pz + 0.08, mat)
    # Cross rafters every ~1.1m
    n = max(2, int(round((x1 - x0) / 1.15)))
    for k in range(n + 1):
        rx = x0 + (x1 - x0) * k / float(n)
        add_world_box(scene, rx - 0.045, top_y - 0.04, z0 - 0.32, rx + 0.045, top_y + 0.08, z1 + 0.32, mat)


def add_roof_planter_box(scene, cx, cz, y_base, w, d, h=0.62, seed=11):
    """Limestone/concrete roof-terrace planter with dark soil bed and organic shrub tufts."""
    add_world_box(scene, cx - w * 0.5, y_base, cz - d * 0.5, cx + w * 0.5, y_base + h, cz + d * 0.5, "KS008PlanterFaceDE")
    add_world_box(scene, cx - w * 0.5 + 0.10, y_base + h - 0.04, cz - d * 0.5 + 0.10,
                  cx + w * 0.5 - 0.10, y_base + h + 0.03, cz + d * 0.5 - 0.10, "plinth_dark_de")
    rng = random.Random(int(seed))
    n_tufts = max(2, int(round(w * d * 0.42)))
    for k in range(n_tufts):
        ox = rng.uniform(-w * 0.34, w * 0.34)
        oz = rng.uniform(-d * 0.34, d * 0.34)
        sh = rng.uniform(0.38, 0.72)
        sw = rng.uniform(0.32, 0.52)
        tx, tz = cx + ox, cz + oz
        gy = y_base + h + 0.02
        ang = rng.uniform(0.0, math.pi)
        dx_, dz_ = math.cos(ang), math.sin(ang)
        p0 = (tx - dx_ * sw * 0.5, gy - 0.05, tz - dz_ * sw * 0.5)
        p1 = (tx + dx_ * sw * 0.5, gy - 0.05, tz + dz_ * sw * 0.5)
        p2 = (tx + dx_ * sw * 0.42, gy + sh, tz + dz_ * sw * 0.42)
        p3 = (tx - dx_ * sw * 0.42, gy + sh, tz - dz_ * sw * 0.42)
        lpts = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
        idxs = [scene.mesh.add_vert(*p) for p in lpts]
        scene.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        idxs2 = [scene.mesh.add_vert(*p) for p in (p1, p0, p3, p2)]
        scene.mesh.add_face(idxs2, "BotanicalLeafMaskDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        add_world_box(scene, tx - 0.08, gy - 0.06, tz - 0.08, tx + 0.08, gy + sh * 0.45, tz + 0.08, "BotanicalLeafDarkDE")


def add_shelter_details(scene, wx, wz, yaw_deg, L=5.3, D=1.65, H=2.55):
    """Add timetable vitrine, illuminated rear ad panel, and steel trash bin to a de_glass_dark shelter.
    All pieces are built directly in shelter-local coordinates transformed identically to props._xform_point."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    gy = scene.ground_y(wx, wz)

    def wpt(lx, ly):
        return (wx + lx * c - ly * s, wz - (lx * s + ly * c))

    def lbox(lx0, lx1, ly0, ly1, z0, z1, mat):
        corners = [wpt(lx0, ly0), wpt(lx1, ly0), wpt(lx1, ly1), wpt(lx0, ly1)]
        yb, yt = z0, z1
        cb = [scene.to_local(cx, yb, cz) for cx, cz in corners]
        ct = [scene.to_local(cx, yt, cz) for cx, cz in corners]
        scene.mesh.add_quad_auto_uv(ct[0], ct[1], ct[2], ct[3], mat, force_up=True)
        scene.mesh.add_quad_auto_uv(cb[0], cb[1], cb[2], cb[3], mat)
        for i in range(4):
            j = (i + 1) % 4
            scene.mesh.add_quad_auto_uv(cb[i], cb[j], ct[j], ct[i], mat)

    hy = D * 0.5 - 0.12
    # 1) Interior timetable vitrine case mounted on rear glass wall (anthracite casing + paper sheet + glass)
    lbox(0.45, 1.45, hy - 0.20, hy - 0.12, gy + 1.25, gy + 2.15, "KS008BinAnthraciteDE")
    lbox(0.50, 1.40, hy - 0.235, hy - 0.20, gy + 1.33, gy + 2.07, "KS008TimetablePaperDE")
    lbox(0.54, 1.36, hy - 0.25, hy - 0.235, gy + 1.37, gy + 2.03, "BusShelterGlassDE")
    # 2) Rear illuminated advertising lightbox (Stadtlichtspiel / Werbetafel) on shelter back wall end
    lbox(-1.95, -0.70, hy + 0.02, hy + 0.17, gy + 0.65, gy + 2.35, "KS008BinAnthraciteDE")
    lbox(-1.88, -0.77, hy + 0.17, hy + 0.20, gy + 0.74, gy + 2.26, "KS008TimetablePaperDE")
    lbox(-1.82, -0.83, hy + 0.20, hy + 0.215, gy + 0.80, gy + 2.20, "RM_CycleRedDE")
    # 3) Galvanized/anthracite municipal litter bin beside entrance post
    lbox(2.05, 2.15, hy + 0.30, hy + 0.54, gy - 0.10, gy + 1.18, "GalvSteelDE")
    lbox(1.85, 2.35, hy + 0.18, hy + 0.64, gy, gy + 0.88, "KS008BinAnthraciteDE")
    lbox(1.82, 2.38, hy + 0.15, hy + 0.67, gy + 0.88, gy + 0.94, "GalvSteelDE")


def add_avenue_tree_pit(scene, tx, tz, size=1.42, edge_w=0.10):
    """Granite-framed street tree pit (Baumscheibe) with dark soil bed, raised granite curb frame,
    and a buried granite skirt box down to the lowest pit-corner terrain (0 levitation on slopes)."""
    half = 0.5 * float(size)
    ew = float(edge_w)
    gy_corners = [scene.ground_y(tx + dx, tz + dz) for dx in (-0.80, 0.0, 0.80) for dz in (-0.80, 0.0, 0.80)]
    gy_min = min(gy_corners)
    gy_max = max(gy_corners)
    sw_y, sw_slope = None, 0.0
    best_d = 2.2
    for cp in getattr(scene, "curb_profiles", []):
        if cp.get("kind") != "sidewalk":
            continue
        pxz = cp.get("pts_xz")
        ytop = cp.get("y_top")
        if pxz is None or ytop is None or len(pxz) < 2:
            continue
        a = (float(pxz[0][0]), float(pxz[0][1]))
        b = (float(pxz[-1][0]), float(pxz[-1][1]))
        dx, dz = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dz * dz
        if L2 < 1e-4:
            continue
        t = max(0.0, min(1.0, ((tx - a[0]) * dx + (tz - a[1]) * dz) / L2))
        qx, qz = a[0] + dx * t, a[1] + dz * t
        d = math.hypot(qx - tx, qz - tz)
        if d < best_d:
            best_d = d
            sw_y = float(ytop[0]) * (1.0 - t) + float(ytop[-1]) * t
            sw_slope = abs(float(ytop[-1]) - float(ytop[0])) / math.sqrt(L2)
    if sw_y is not None:
        y_pave = max(sw_y + 0.042, gy_max + 0.036)
    else:
        y_pave = gy_max + 0.052
    depth = 0.075
    y_soil = y_pave - depth
    frame_mat = "granite_de"
    o0, o1 = -half - ew, half + ew
    i0, i1 = -half, half

    def quad_top(xa, za, xb, zb, xc, zc, xd, zd):
        pts = [scene.to_local(tx + x, y_pave, tz + z) for x, z in ((xa, za), (xb, zb), (xc, zc), (xd, zd))]
        uvs = [((tx + xa), (tz + za)), ((tx + xb), (tz + zb)), ((tx + xc), (tz + zc)), ((tx + xd), (tz + zd))]
        e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
        e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            pts = [pts[0], pts[3], pts[2], pts[1]]
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], frame_mat, uvs=uvs, smooth=False)

    # 4 granite frame top bars
    for (xa, xb, za, zb) in ((o0, i0, o0, o1), (i1, o1, o0, o1), (i0, i1, o0, i0), (i0, i1, i1, o1)):
        quad_top(xa, za, xb, za, xb, zb, xa, zb)
    # Outer vertical face of granite frame wrapping down to the buried skirt (prevents any gap on slopes)
    c_out = [(tx + dx, tz + dz) for dx, dz in ((o0, o0), (o1, o0), (o1, o1), (o0, o1))]
    y_out_bot = gy_min - 0.15
    scl = scene.to_local(tx, y_pave - 0.15, tz)
    for k in range(4):
        ax, az = c_out[k]
        bx, bz = c_out[(k + 1) % 4]
        t0 = scene.to_local(ax, y_pave, az)
        t1 = scene.to_local(bx, y_pave, bz)
        b0 = scene.to_local(ax, y_out_bot, az)
        b1 = scene.to_local(bx, y_out_bot, bz)
        e1 = (t1[0] - t0[0], t1[1] - t0[1], t1[2] - t0[2])
        e2 = (b0[0] - t0[0], b0[1] - t0[1], b0[2] - t0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        mx = 0.25 * (t0[0] + t1[0] + b0[0] + b1[0])
        my = 0.25 * (t0[1] + t1[1] + b0[1] + b1[1])
        pts = (t0, b0, b1, t1) if (nx * (scl[0] - mx) + ny * (scl[1] - my) >= 0.0) else (t0, t1, b1, b0)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], frame_mat,
                            uvs=[(0, 0), (0, depth), (1.0, depth), (1.0, 0)], smooth=False)
    # 4 inner vertical faces dropping to soil bed
    c = [(tx + dx, tz + dz) for dx, dz in ((i0, i0), (i1, i0), (i1, i1), (i0, i1))]
    scl2 = scene.to_local(tx, y_soil, tz)
    for k in range(4):
        ax, az = c[k]
        bx, bz = c[(k + 1) % 4]
        t0 = scene.to_local(ax, y_pave, az)
        t1 = scene.to_local(bx, y_pave, bz)
        b0 = scene.to_local(ax, y_soil, az)
        b1 = scene.to_local(bx, y_soil, bz)
        e1 = (t1[0] - t0[0], t1[1] - t0[1], t1[2] - t0[2])
        e2 = (b0[0] - t0[0], b0[1] - t0[1], b0[2] - t0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        mx = 0.25 * (t0[0] + t1[0] + b0[0] + b1[0])
        my = 0.25 * (t0[1] + t1[1] + b0[1] + b1[1])
        pts = (t0, t1, b1, b0) if (nx * (scl2[0] - mx) + ny * (scl2[1] - my) >= 0.0) else (t0, b0, b1, t1)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], frame_mat,
                            uvs=[(0, 0), (1.0, 0), (1.0, depth), (0, depth)], smooth=False)
    # Dark soil/mulch bed
    try:
        scene.mat_bank.register_solid_mat("BaumscheibeSoilDE", (0.085, 0.068, 0.048), roughness=0.96, metallic=0.0, spec=0.08)
    except Exception:
        pass
    p = [scene.to_local(tx + dx, y_soil, tz + dz) for dx, dz in ((i0, i0), (i1, i0), (i1, i1), (i0, i1))]
    e1 = (p[1][0] - p[0][0], p[1][1] - p[0][1])
    e2 = (p[3][0] - p[0][0], p[3][1] - p[0][1])
    pts = p if (e1[0] * e2[1] - e1[1] * e2[0] >= 0.0) else [p[0], p[3], p[2], p[1]]
    scene.mesh.add_face([scene.mesh.add_vert(*q) for q in pts], "BaumscheibeSoilDE",
                        uvs=[(0, 0), (size, 0), (size, size), (0, size)], smooth=False)
    # Buried granite skirt box welded to outer frame, extending well below lowest pit-corner terrain
    y_bot = gy_min - 0.40
    add_world_box(scene, tx - 0.745, y_bot, tz - 0.745, tx + 0.745, y_pave - 0.16, tz + 0.745, frame_mat)


def add_north_spur_landing(scene, foot_xz=(6148.0, -6235.0), stair_half_w=1.0):
    """Level two-tier stone lower landing & wrapped steel handrail returns terminating the
    Weinberg north-slope stair spur cleanly (0 levitation, 0 road hits)."""
    fx, fz = float(foot_xz[0]), float(foot_xz[1])
    d = (-0.70710678, 0.70710678)     # stair / landing longitudinal unit (downhill)
    n = (-d[1], d[0])                 # stair lateral unit (-0.7071, -0.7071)
    yaw = math.atan2(d[1], d[0])
    W = 2.4                            # landing width across stairs (matches cheeks/width)

    def wpt(s, u):
        return (fx + d[0] * s + n[0] * u, fz + d[1] * s + n[1] * u)

    # Terrain conform probes
    gys = [scene.ground_y(*wpt(s, u)) for s in (0.0, 1.3, 2.6) for u in (-W * 0.5, 0.0, W * 0.5)]
    gy_min = min(gys)
    gy_max = max(gys)
    y_bot = gy_min - 0.55
    # Upper tier s in [0, 1.30], lower tier s in [1.30, 2.60]
    y_top_upper = max(gy_max + 0.05, 156.40)
    y_top_lower = max(scene.ground_y(*wpt(2.6, 0.0)) + 0.15, 156.28)
    for s0, s1, y_top, mat in ((0.0, 1.30, y_top_upper, "KS008MuschelkalkDE"),
                                (1.30, 2.60, y_top_lower, "KS008MuschelkalkDE")):
        cs, csn = wpt(0.5 * (s0 + s1), 0.0)
        add_oriented_bar(scene, cs, 0.5 * (y_top + y_bot), csn, yaw, (s1 - s0) + 0.02, W, y_top - y_bot, mat)
        # Granite flanking edging curb on the exposed W/E outer flanks of the landing
        for ue in (-W * 0.5 - 0.10, W * 0.5 + 0.10):
            ex, ez = wpt(0.5 * (s0 + s1), ue)
            add_oriented_bar(scene, ex, 0.5 * (y_top + y_bot + 0.12), ez, yaw,
                             (s1 - s0) + 0.14, 0.24, (y_top + 0.12) - y_bot, "granite_de")
        # Pale Muschelkalk cap slab across landing tier
        add_oriented_bar(scene, cs, y_top + 0.04, csn, yaw, (s1 - s0) + 0.06, W + 0.16, 0.08, "KS008MuschelkalkCapDE")
    # Far-end step nosing slab / granite coping across southern landing edge
    nx_e, nz_e = wpt(2.66, 0.0)
    add_oriented_bar(scene, nx_e, y_top_lower - 0.10, nz_e, yaw, 0.34, W + 0.30, 18.0, "granite_de")

    # Continuous wrapped tubular steel handrail: starts at stair rail arrival (s=-0.566, u=±0.9),
    # flares onto landing edge, wraps around the far end, and returns inward at both terminal hooks.
    rail_top = y_top_upper + 0.88
    rail_path = [
        (-0.72, 0.9), (0.15, 1.08), (2.52, 1.08), (2.64, 0.84),
        (2.64, -0.84), (2.52, -1.08), (0.15, -1.08), (-0.72, -0.9),
    ]
    pts = []
    for s, u in rail_path:
        wx, wz = wpt(s, u)
        pts.append((wx, rail_top, wz))
    for i in range(len(pts) - 1):
        add_sloped_bar(scene, pts[i], pts[i + 1], 0.06, 0.06, "GalvSteelDE")
    # Grounded intermediate handrail posts (buried into landing tiers / stair cheeks)
    post_su = [
        (-0.50, 0.9), (0.55, 0.98), (1.50, 1.08), (2.45, 1.08), (2.64, 0.45), (2.64, -0.45),
        (2.45, -1.08), (1.50, -1.08), (0.55, -0.98), (-0.50, -0.9),
    ]
    for s, u in post_su:
        wx, wz = wpt(s, u)
        gy_p = scene.ground_y(wx, wz)
        yb = min(gy_p - 0.25, y_bot + 0.1)
        add_oriented_bar(scene, wx, 0.5 * (rail_top + yb), wz, yaw, 0.09, 0.09, rail_top - yb, "GalvSteelDE")
    # Low granite terminal pedestals anchoring the two arrival rails at the stair foot
    for u in (0.9, -0.9):
        wx, wz = wpt(-0.55, u)
        gy_p = scene.ground_y(wx, wz)
        add_oriented_bar(scene, wx, 0.5 * (rail_top + 0.88 + gy_p - 0.30), wz, yaw,
                         0.24, 0.24, (rail_top + 0.88) - (gy_p - 0.30), "granite_de")


def add_frankfurter_catenary(scene):
    """Overhead tram catenary masts, cantilever arms, droppers, contact wires & span wires
    along the Frankfurter Strasse tram reservation (15 validated clear median mast stations)."""
    stations = FRANKFURTER_CATENARY_STATIONS
    # Height above road: contact wire 5.65m (>= ROAD_CLEARANCE_M 5.20), messenger wire ~6.65m,
    # mast 8.6m above ground, arms clamped onto masts. Wires are catenary-material (levitation-exempt).
    node_pts = []
    for i, (mx, mz, r0x, r0z, r1x, r1z) in enumerate(stations):
        gy = scene.ground_y(mx, mz)
        ry_mid = scene.road_y(mx, mz) if scene.is_asphalt(mx, mz) else gy
        # Concrete pedestal footing + tapered anthracite-steel H-mast
        add_world_box(scene, mx - 0.30, gy - 0.35, mz - 0.30, mx + 0.30, gy + 0.35, mz + 0.30, "KS008HospitalTrimDE")
        add_world_box(scene, mx - 0.115, gy + 0.35, mz - 0.115, mx + 0.115, gy + 7.90, mz + 0.115, "KS008CatenaryMastDE")
        add_world_box(scene, mx - 0.17, gy + 7.90, mz - 0.17, mx + 0.17, gy + 8.35, mz + 0.17, "KS008CatenaryMastDE")
        # Cross-span cantilever arm aligned across both rails at wire height (above contact wire)
        yaw_arm = math.atan2(r1z - r0z, r1x - r0x)
        arm_len = math.hypot(r1x - r0x, r1z - r0z) + 1.35
        arm_cx, arm_cz = 0.5 * (r0x + r1x), 0.5 * (r0z + r1z)
        y_arm = max(scene.road_y(r0x, r0z), scene.road_y(r1x, r1z)) + 6.72
        add_oriented_bar(scene, arm_cx, y_arm, arm_cz, yaw_arm, arm_len, 0.075, 0.075, "KS008CatenaryMastDE")
        # Cycle 6: genuine diagonal tubular tension stays from mast collar to arm outer ends (both sides)
        for (rxx, rzz) in ((r0x, r0z), (r1x, r1z)):
            arm_pt = (rxx + (rxx - mx) * 0.18, y_arm + 0.04, rzz + (rzz - mz) * 0.18)
            add_sloped_bar(scene, (mx, gy + 8.08, mz), arm_pt, 0.055, 0.055, "KS008CatenaryMastDE")
        # Mast collar clamp + twin bracket arms clamping the cross span to the mast
        add_world_box(scene, mx - 0.19, y_arm - 0.16, mz - 0.19, mx + 0.19, y_arm + 0.16, mz + 0.19, "KS008CatenaryMastDE")
        # Support droppers down to both contact wires over rail0 and rail1 + insulator stacks
        for rx_, rz_ in ((r0x, r0z), (r1x, r1z)):
            r_y = scene.road_y(rx_, rz_)
            add_world_box(scene, rx_ - 0.025, r_y + 5.62, rz_ - 0.025, rx_ + 0.025, y_arm + 0.03, rz_ + 0.025, "KS008CatenaryMastDE")
            # Ribbed pale ceramic insulator splice at dropper bottom + contact-wire clamp
            add_world_box(scene, rx_ - 0.055, r_y + 5.52, rz_ - 0.055, rx_ + 0.055, r_y + 5.72, rz_ + 0.055, "KS008HospitalTrimDE")
            add_world_box(scene, rx_ - 0.055, r_y + 5.60, rz_ - 0.055, rx_ + 0.055, r_y + 5.70, rz_ + 0.055, "KS008CatenaryMastDE")
        node_pts.append({
            "mx": mx, "mz": mz, "gy": gy, "y_arm": y_arm,
            "r0": (r0x, scene.road_y(r0x, r0z) + 5.65, r0z),
            "r1": (r1x, scene.road_y(r1x, r1z) + 5.65, r1z),
            "m0": (r0x, scene.road_y(r0x, r0z) + 6.66, r0z),
            "m1": (r1x, scene.road_y(r1x, r1z) + 6.66, r1z),
        })
    # Longitudinal overhead wires: twin contact wires + twin messenger wires + span wires at each mast
    for a, b in zip(node_pts[:-1], node_pts[1:]):
        for ka, kb in (("r0", "r0"), ("r1", "r1"), ("m0", "m0"), ("m1", "m1")):
            add_sloped_bar(scene, a[ka], b[kb], 0.036 if ka == "r0" or ka == "r1" else 0.044, 0.036,
                           "KS008CatenaryWireDE")
        # Cross-span messenger support wire between both rails' messenger wires at each bay start
        add_sloped_bar(scene, a["m0"], a["m1"], 0.032, 0.032, "KS008CatenaryWireDE")
        # Vertical catenary dropper wires (3 per bay) linking messenger down to contact wire
        for t in (0.25, 0.50, 0.75):
            for k_c, k_m in (("r0", "m0"), ("r1", "m1")):
                pa = (a[k_c][0] + (b[k_c][0] - a[k_c][0]) * t,
                      a[k_c][1] + (b[k_c][1] - a[k_c][1]) * t,
                      a[k_c][2] + (b[k_c][2] - a[k_c][2]) * t)
                pb = (a[k_m][0] + (b[k_m][0] - a[k_m][0]) * t,
                      a[k_m][1] + (b[k_m][1] - a[k_m][1]) * t,
                      a[k_m][2] + (b[k_m][2] - a[k_m][2]) * t)
                add_sloped_bar(scene, pa, pb, 0.022, 0.022, "KS008CatenaryWireDE")


def add_shop_awning(scene, fr, u0, u1, aw_y, aw_d=1.15, aw_h=0.38, mat="KS008AwningBlueDE",
                    stripe_mat=None, n_stripes=5):
    """Proud 3D fabric shopfront awning projecting from a building face (grounded/supported).
    When stripe_mat is given, builds crisp alternating woven fabric stripes across the slope & valance."""
    L = float(fr["L"])
    u0 = max(0.2, u0); u1 = min(L - 0.2, u1)
    if u1 - u0 < 1.6:
        return
    if aw_d > 0.9:
        # Verify outer edge off asphalt
        p0x, p0z = fr["p0"]
        for uc in (u0, 0.5 * (u0 + u1), u1):
            wx = p0x + fr["ux"] * uc + fr["nx"] * (aw_d + 0.25)
            wz = p0z + fr["uz"] * uc + fr["nz"] * (aw_d + 0.25)
            if _asphalt_near(scene, wx, wz, pad=0.25):
                return

    def pt(u, y, d):
        return scene.to_local(fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, y,
                              fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)

    if stripe_mat:
        ns = max(3, int(n_stripes))
        for si in range(ns):
            ua = u0 + (u1 - u0) * si / float(ns)
            ub = u0 + (u1 - u0) * (si + 1) / float(ns)
            sm = mat if (si % 2 == 0) else stripe_mat
            # Sloping fabric roof band + underside
            t0 = pt(ua, aw_y, 0.08); t1 = pt(ub, aw_y, 0.08)
            b0 = pt(ua, aw_y - aw_h, 0.08 + aw_d); b1 = pt(ub, aw_y - aw_h, 0.08 + aw_d)
            scene.mesh.add_quad_auto_uv(t0, t1, b1, b0, sm, force_up=True)
            scene.mesh.add_quad_auto_uv(b0, b1, t1, t0, sm)
            # Front valance stripe
            v0 = pt(ua, aw_y - aw_h - 0.16, 0.08 + aw_d)
            v1 = pt(ub, aw_y - aw_h - 0.16, 0.08 + aw_d)
            scene.mesh.add_quad_auto_uv(b0, b1, v1, v0, sm)
            scene.mesh.add_quad_auto_uv(v0, v1, b1, b0, sm)
    else:
        p0_t = pt(u0, aw_y, 0.08)
        p1_t = pt(u1, aw_y, 0.08)
        p2_b = pt(u1, aw_y - aw_h, 0.08 + aw_d)
        p3_b = pt(u0, aw_y - aw_h, 0.08 + aw_d)
        scene.mesh.add_quad_auto_uv(p0_t, p1_t, p2_b, p3_b, mat, force_up=True)
        scene.mesh.add_quad_auto_uv(p3_b, p2_b, p1_t, p0_t, mat)
        # Front valance
        p2_v = pt(u1, aw_y - aw_h - 0.16, 0.08 + aw_d)
        p3_v = pt(u0, aw_y - aw_h - 0.16, 0.08 + aw_d)
        scene.mesh.add_quad_auto_uv(p3_b, p2_b, p2_v, p3_v, mat)
        scene.mesh.add_quad_auto_uv(p3_v, p2_v, p2_b, p3_b, mat)
    # Triangular side cheeks
    for u_s in (u0, u1):
        a = pt(u_s, aw_y, 0.08)
        b = pt(u_s, aw_y - aw_h, 0.08 + aw_d)
        c = pt(u_s, aw_y - aw_h * 0.15, 0.08)
        scene.mesh.add_quad_auto_uv(a, b, c, c, mat)
        # side support bracket strut
    # Thin projecting steel support arms under awning
    for u_s in (u0 + 0.15, u1 - 0.15):
        wx = fr["p0"][0] + fr["ux"] * u_s + fr["nx"] * (aw_d * 0.5 + 0.04)
        wz = fr["p0"][1] + fr["uz"] * u_s + fr["nz"] * (aw_d * 0.5 + 0.04)
        add_oriented_bar(scene, wx, aw_y - aw_h * 0.55, wz, math.atan2(fr["uz"], fr["ux"]),
                         aw_d, 0.05, 0.05, "GalvSteelDE")


def add_folded_parapet(scene, pts_xz, y_tops, thick, y_bottom, mat):
    """Continuous sculpted folded limestone roof crest/parapet with varying top heights."""
    n = len(pts_xz)
    if n < 2 or len(y_tops) != n:
        return
    def strip_pts(wx, wz, i, side):
        i0 = max(0, i - 1); i1 = min(n - 1, i + 1)
        dx = pts_xz[i1][0] - pts_xz[i0][0]
        dz = pts_xz[i1][1] - pts_xz[i0][1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        return (wx + nx * thick * 0.5 * side, wz + nz * thick * 0.5 * side)
    for i in range(n - 1):
        ax, az = pts_xz[i]; bx, bz = pts_xz[i + 1]
        ya, yb = y_tops[i], y_tops[i + 1]
        if math.hypot(bx - ax, bz - az) < 0.2:
            continue
        ai = strip_pts(ax, az, i, +1); ao = strip_pts(ax, az, i, -1)
        bi = strip_pts(bx, bz, i + 1, +1); bo = strip_pts(bx, bz, i + 1, -1)
        l_ai_t = scene.to_local(ai[0], ya, ai[1]); l_bi_t = scene.to_local(bi[0], yb, bi[1])
        l_ao_t = scene.to_local(ao[0], ya, ao[1]); l_bo_t = scene.to_local(bo[0], yb, bo[1])
        l_ai_b = scene.to_local(ai[0], y_bottom, ai[1]); l_bi_b = scene.to_local(bi[0], y_bottom, bi[1])
        l_ao_b = scene.to_local(ao[0], y_bottom, ao[1]); l_bo_b = scene.to_local(bo[0], y_bottom, bo[1])
        # top crest, outer wall, inner wall, bottom
        scene.mesh.add_quad_auto_uv(l_ao_t, l_bo_t, l_bi_t, l_ai_t, mat, force_up=True)
        scene.mesh.add_quad_auto_uv(l_ao_b, l_bo_b, l_bo_t, l_ao_t, mat)
        scene.mesh.add_quad_auto_uv(l_ai_t, l_bi_t, l_bi_b, l_ai_b, mat)
        scene.mesh.add_quad_auto_uv(l_ai_b, l_bi_b, l_bo_b, l_ao_b, mat, force_up=True)
    # end caps
    for idx in (0, n - 1):
        wx, wz = pts_xz[idx]; yt = y_tops[idx]
        pi = strip_pts(wx, wz, idx, +1); po = strip_pts(wx, wz, idx, -1)
        a = scene.to_local(pi[0], y_bottom, pi[1]); b = scene.to_local(po[0], y_bottom, po[1])
        c = scene.to_local(po[0], yt, po[1]); d = scene.to_local(pi[0], yt, pi[1])
        scene.mesh.add_quad_auto_uv(a, b, c, d, mat)


def add_tilted_slab(scene, corners_xyz, thickness, mat):
    """4-corner tilted roof shell slab extruded downward by thickness."""
    top = [scene.to_local(*p) for p in corners_xyz]
    bot = [scene.to_local(p[0], p[1] - thickness, p[2]) for p in corners_xyz]
    scene.mesh.add_quad_auto_uv(top[0], top[1], top[2], top[3], mat, force_up=True)
    scene.mesh.add_quad_auto_uv(bot[0], bot[1], bot[2], bot[3], mat)
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(bot[i], bot[j], top[j], top[i], mat)


def add_valley_flashing(scene, p0, p1, width=0.48, thick=0.36, mat="KS008ZincFlashingDE"):
    """Crisp dark zinc standing-seam valley/ridge flashing cap bridging two folded roof slabs."""
    pa = (p0[0], p0[1] - 0.03, p0[2])
    pb = (p1[0], p1[1] - 0.03, p1[2])
    add_sloped_bar(scene, pa, pb, width, thick, mat)


def add_miter_rib(scene, wx, wz, y0, y1, yaw, thick=0.30, depth=0.28, mat="KS008LimestoneTrimDE"):
    """Angled limestone miter rib bracing an origami roof fold joint."""
    add_oriented_bar(scene, wx, 0.5 * (y0 + y1), wz, yaw, thick, depth, y1 - y0, mat)


def add_terrain_stairs(scene, pts_xz, width=2.5, step_len=1.15, step_mat="KS008LimestoneTrimDE",
                       cheek_mat="stone_wall_de", coping_mat="granite_de", rail_mat="GalvSteelDE"):
    """Grounded terraced hillside switchback stairs conforming to live FSB slope."""
    if len(pts_xz) < 2:
        return
    for i in range(len(pts_xz) - 1):
        ax, az = pts_xz[i]; bx, bz = pts_xz[i + 1]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 0.4:
            continue
        ns = max(1, int(math.ceil(L / step_len)))
        yaw = math.atan2(dz, dx)
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        rail_pts = []
        for k in range(ns):
            t0, t1 = k / float(ns), (k + 1) / float(ns)
            sx, sz = ax + dx * 0.5 * (t0 + t1), az + dz * 0.5 * (t0 + t1)
            seg_len = L / ns
            ga = scene.ground_y(ax + dx * t0, az + dz * t0)
            gb = scene.ground_y(ax + dx * t1, az + dz * t1)
            y_top = 0.5 * (ga + gb) + 0.08
            y_bot = min(ga, gb) - 0.95
            add_oriented_bar(scene, sx, 0.5 * (y_top + y_bot), sz, yaw, seg_len + 0.08, width, y_top - y_bot, step_mat)
            # flanking cheek walls + granite coping
            for side in (-1.0, 1.0):
                cx_w = sx + nx * side * (width * 0.5 + 0.20)
                cz_w = sz + nz * side * (width * 0.5 + 0.20)
                add_oriented_bar(scene, cx_w, 0.5 * (y_top + 0.45 + y_bot), cz_w, yaw,
                                 seg_len + 0.10, 0.38, (y_top + 0.45) - y_bot, cheek_mat)
                add_oriented_bar(scene, cx_w, y_top + 0.50, cz_w, yaw,
                                 seg_len + 0.16, 0.52, 0.12, coping_mat)
            rail_pts.append((sx, y_top, sz))
        # continuous sloped steel handrails along both sides
        for side in (-1.0, 1.0):
            for k in range(len(rail_pts) - 1):
                pa = (rail_pts[k][0] + nx * side * (width * 0.5 - 0.10), rail_pts[k][1] + 0.88, rail_pts[k][2] + nz * side * (width * 0.5 - 0.10))
                pb = (rail_pts[k + 1][0] + nx * side * (width * 0.5 - 0.10), rail_pts[k + 1][1] + 0.88, rail_pts[k + 1][2] + nz * side * (width * 0.5 - 0.10))
                add_sloped_bar(scene, pa, pb, 0.055, 0.055, rail_mat)
            for k in range(0, len(rail_pts), 2):
                rx = rail_pts[k][0] + nx * side * (width * 0.5 - 0.10)
                rz = rail_pts[k][2] + nz * side * (width * 0.5 - 0.10)
                ry = rail_pts[k][1]
                add_world_box(scene, rx - 0.035, ry - 0.45, rz - 0.035, rx + 0.035, ry + 0.88, rz + 0.035, rail_mat)


def add_rm_zebra(scene, p0, p1, width=3.0, stripes=None, lift=0.022, sub_s=0.60, sub_v=0.80):
    """Carriageway-aligned RM_ painted zebra crossing (sub-quad grid, 0 road hits, +0.022m lift)."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.2:
        return 0
    ux, uz = dx / L, dz / L      # across-road walk direction
    vx, vz = -uz, ux             # along-road traffic direction
    bar_w = 0.50
    gap_w = 0.50
    pitch = bar_w + gap_w
    n_bars = max(3, int(math.ceil(L / pitch)))
    margin = max(0.15, (L - n_bars * pitch) * 0.5)
    sw = width * 0.5
    nv = max(2, int(math.ceil(width / sub_v)))
    quads = 0
    for si in range(n_bars):
        sa0 = margin + si * pitch + gap_w * 0.5
        sa1 = sa0 + bar_w
        if sa1 > L - 0.05:
            break
        na = max(1, int(math.ceil((sa1 - sa0) / sub_s)))
        for jv in range(nv):
            vb0 = -sw + width * jv / nv
            vb1 = -sw + width * (jv + 1) / nv
            for ia in range(na):
                a0 = sa0 + (sa1 - sa0) * ia / na
                a1 = sa0 + (sa1 - sa0) * (ia + 1) / na
                    # verify 4 corners + center on live asphalt
                cx_q = x0 + ux * 0.5 * (a0 + a1) + vx * 0.5 * (vb0 + vb1)
                cz_q = z0 + uz * 0.5 * (a0 + a1) + vz * 0.5 * (vb0 + vb1)
                pts_xz = [
                    (x0 + ux * a0 + vx * vb0, z0 + uz * a0 + vz * vb0),
                    (x0 + ux * a1 + vx * vb0, z0 + uz * a1 + vz * vb0),
                    (x0 + ux * a1 + vx * vb1, z0 + uz * a1 + vz * vb1),
                    (x0 + ux * a0 + vx * vb1, z0 + uz * a0 + vz * vb1),
                ]
                if not (scene.fsb.is_asphalt(cx_q, cz_q) and all(scene.fsb.is_asphalt(qx, qz) for qx, qz in pts_xz)):
                    continue
                q_loc = [scene.to_local(qx, scene.fsb.surface_y(qx, qz, mode="road") + lift, qz) for qx, qz in pts_xz]
                idxs = [scene.mesh.add_vert(*v) for v in q_loc]
                scene.mesh.add_face(idxs, "RM_ZebraStripeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
                quads += 1
    return quads


def add_rm_cycle_crossing(scene, p0, p1, width=1.55, lift=0.020, sub_s=0.85):
    """Brick-red RM_ cycle-lane crossing strip with crisp white edge markings (sub-quad grid)."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.2:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    nu = max(2, int(math.ceil(L / sub_s)))
    nv = 2
    sw = width * 0.5
    quads = 0
    for iu in range(nu):
        sa0 = L * iu / nu
        sa1 = L * (iu + 1) / nu
        for jv in range(nv):
            vb0 = -sw + width * jv / nv
            vb1 = -sw + width * (jv + 1) / nv
            cx_q = x0 + ux * 0.5 * (sa0 + sa1) + vx * 0.5 * (vb0 + vb1)
            cz_q = z0 + uz * 0.5 * (sa0 + sa1) + vz * 0.5 * (vb0 + vb1)
            pts_xz = [
                (x0 + ux * sa0 + vx * vb0, z0 + uz * sa0 + vz * vb0),
                (x0 + ux * sa1 + vx * vb0, z0 + uz * sa1 + vz * vb0),
                (x0 + ux * sa1 + vx * vb1, z0 + uz * sa1 + vz * vb1),
                (x0 + ux * sa0 + vx * vb1, z0 + uz * sa0 + vz * vb1),
            ]
            if not (scene.fsb.is_asphalt(cx_q, cz_q) and all(scene.fsb.is_asphalt(qx, qz) for qx, qz in pts_xz)):
                continue
            q_loc = [scene.to_local(qx, scene.fsb.surface_y(qx, qz, mode="road") + lift, qz) for qx, qz in pts_xz]
            idxs = [scene.mesh.add_vert(*v) for v in q_loc]
            scene.mesh.add_face(idxs, "RM_CycleRedDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            quads += 1
    # Thin white border stripes flanking the red cycle strip
    for side_v in (-sw - 0.09, sw + 0.09):
        for iu in range(nu):
            sa0 = L * iu / nu
            sa1 = L * (iu + 1) / nu
            vb0, vb1 = side_v - 0.055, side_v + 0.055
            cx_q = x0 + ux * 0.5 * (sa0 + sa1) + vx * side_v
            cz_q = z0 + uz * 0.5 * (sa0 + sa1) + vz * side_v
            pts_xz = [
                (x0 + ux * sa0 + vx * vb0, z0 + uz * sa0 + vz * vb0),
                (x0 + ux * sa1 + vx * vb0, z0 + uz * sa1 + vz * vb0),
                (x0 + ux * sa1 + vx * vb1, z0 + uz * sa1 + vz * vb1),
                (x0 + ux * sa0 + vx * vb1, z0 + uz * sa0 + vz * vb1),
            ]
            if not (scene.fsb.is_asphalt(cx_q, cz_q) and all(scene.fsb.is_asphalt(qx, qz) for qx, qz in pts_xz)):
                continue
            q_loc = [scene.to_local(qx, scene.fsb.surface_y(qx, qz, mode="road") + lift + 0.002, qz) for qx, qz in pts_xz]
            idxs = [scene.mesh.add_vert(*v) for v in q_loc]
            scene.mesh.add_face(idxs, "RM_ZebraStripeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    return quads


def add_sidewalk_joint_fillers(scene, pts, side, width, profiles):
    """Close the 0.36m transverse cosmetic seam between adjacent 2-point steep sidewalk
    segments with an overlapping paver bridge quad. Lateral extent starts at d=0.42m
    (clear of the granite curb top outer edge d<=0.38m), so the curb weld components
    stay strictly separate (curb_wavy == 0) while visually sealing the paver joint."""
    if len(profiles) < 2:
        return 0
    added = 0
    sgn = 1.0 if float(side) >= 0.0 else -1.0
    d_in = 0.60
    d_out = float(width) - 0.24
    for i in range(len(profiles) - 1):
        pa_prof, pb_prof = profiles[i], profiles[i + 1]
        if pa_prof is None or pb_prof is None:
            continue
        pa = (float(pa_prof["pts_xz"][-1][0]), float(pa_prof["pts_xz"][-1][1]))
        pb = (float(pb_prof["pts_xz"][0][0]), float(pb_prof["pts_xz"][0][1]))
        dx, dz = pb[0] - pa[0], pb[1] - pa[1]
        d = math.hypot(dx, dz)
        if d < 0.05 or d > 1.2:
            continue
        ux, uz = dx / d, dz / d
        nx, nz = -uz * sgn, ux * sgn
        ya = float(pa_prof["y_top"][-1])
        yb = float(pb_prof["y_top"][0])

        def corner(base, y, off):
            wx = base[0] + nx * off
            wz = base[1] + nz * off
            gy = scene.ground_y(wx, wz)
            yy = max(y + 0.012, gy + 0.020)
            return (wx, yy, wz)

        p00 = corner(pa, ya, d_in)
        p01 = corner(pa, ya, d_out)
        p11 = corner(pb, yb, d_out)
        p10 = corner(pb, yb, d_in)
        if _asphalt_near(scene, 0.5 * (p00[0] + p11[0]), 0.5 * (p00[2] + p11[2]), pad=0.06):
            continue
        gy_m = scene.ground_y(0.5 * (p00[0] + p11[0]), 0.5 * (p00[2] + p11[2]))
        ym = max(0.5 * (p00[1] + p10[1]), 0.5 * (p01[1] + p11[1])) + 0.012
        ym = max(ym, gy_m + 0.020)
        p_m_in = (0.5 * (p00[0] + p10[0]), ym, 0.5 * (p00[2] + p10[2]))
        p_m_out = (0.5 * (p01[0] + p11[0]), ym, 0.5 * (p01[2] + p11[2]))
        l00, l01, lm1, lm0 = [scene.to_local(*p) for p in (p00, p01, p_m_out, p_m_in)]
        l10, l11 = scene.to_local(*p10), scene.to_local(*p11)
        scene.mesh.add_quad_auto_uv(l00, l01, lm1, lm0, "concrete_block_de", force_up=True)
        scene.mesh.add_quad_auto_uv(lm0, lm1, l11, l10, "concrete_block_de", force_up=True)
        # Buried concrete paver sub-slab below the bridge quad (grounded, clear of curb weld zone d<0.55m)
        gy_pair = min(scene.ground_y(q[0], q[2]) for q in (p00, p01, p10, p11, p_m_in, p_m_out))
        y_bot = min(ya, yb, gy_pair) - 0.35
        for q, yq in ((p_m_in, p_m_in[1]), (p_m_out, p_m_out[1])):
            add_world_box(scene, q[0] - 0.14, y_bot, q[2] - 0.14,
                          q[0] + 0.14, yq - 0.015, q[2] + 0.14, "concrete_conc")
        added += 1
    return added


def emit_ribbon_band(scene, fr, wy0, band_h, margin=1.0, mullion_step=1.5, frame_mat="DarkMetalFrameDE",
                     glass_mat="THA7WindowAtlasDE", spandrel=True):
    """Crisp horizontal ribbon-glazing band on a building face with 3D proud rails, mullions & spandrel."""
    L = float(fr["L"])
    u0, u1 = margin, L - margin
    if u1 - u0 < 1.0:
        return
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    y0, y1 = wy0, wy0 + band_h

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
        onx, ony = nx, -nz
        pts = (la, lb, lc, ld) if (cnx * onx + cny * ony >= 0.0) else (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    # Continuous glass strip
    quad(u0, u1, y0, y1, 0.035, glass_mat, uv=(0.05, 0.08, 0.45, 0.92))
    # Non-emissive lower spandrel panel band (0.34m)
    if spandrel:
        sp_h = min(0.36, band_h * 0.26)
        quad(u0, u1, y0 - sp_h, y0, 0.04, "SpandrelPanelDE")
    # Proud top and bottom aluminum rails
    quad(u0, u1, y1 - 0.09, y1, 0.09, frame_mat)
    quad(u0, u1, y0, y0 + 0.09, 0.09, frame_mat)
    # Proud side jambs
    quad(u0, u0 + 0.09, y0, y1, 0.09, frame_mat)
    quad(u1 - 0.09, u1, y0, y1, 0.09, frame_mat)
    # Vertical mullions pacing the ribbon
    n_m = 1 if (u1 - u0) < 2.1 else max(2, int(round((u1 - u0) / mullion_step)))
    for k in range(1, n_m):
        um = u0 + (u1 - u0) * k / n_m
        quad(um - 0.04, um + 0.04, y0 + 0.06, y1 - 0.06, 0.075, frame_mat)


def add_street_package(scene, sidewalks, lamps=None, crosswalks=None, cycle_crossings=None,
                       lamp_spacing=22.0, lamp_h=8.0, segment_m2=False, joint_fillers=False):
    """Add validated asphalt-safe sidewalks, joint fillers, curbs, lamp rows and RM crossings."""
    for pts, side, width in sidewalks:
        if len(pts) < 2 or any(scene.is_asphalt(x, z) for x, z in pts):
            continue
        try:
            if segment_m2 and len(pts) > 2:
                # Two-point curtailed segments avoid median-bin curb step on sloped Weinbergstrasse
                profs = []
                for i in range(len(pts) - 1):
                    a, b = pts[i], pts[i + 1]
                    L = math.hypot(b[0] - a[0], b[1] - a[1])
                    if L < 0.8:
                        profs.append(None)
                        continue
                    ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
                    p0 = (a[0] + ux * 0.18, a[1] + uz * 0.18)
                    p1 = (b[0] - ux * 0.18, b[1] - uz * 0.18)
                    prof = scene.add_sidewalk([p0, p1], side=side, width=width, curb_h=0.12,
                                              paver="concrete_block_de", sett_gutter=0.22, guard_asphalt=True)
                    profs.append(prof)
                if joint_fillers:
                    add_sidewalk_joint_fillers(scene, pts, side, width, profs)
            else:
                scene.add_sidewalk(pts, side=side, width=width, curb_h=0.12,
                                   paver="concrete_block_de", sett_gutter=0.22, guard_asphalt=True)
        except Exception as e:
            print(f"  [warn] sidewalk err: {e}")
    for lpts in (lamps or []):
        if len(lpts) >= 2:
            try:
                scene.add_lamp_row(lpts, spacing=lamp_spacing, style="de_galv_led", min_dedup_m=11.0, height=lamp_h)
            except Exception as e:
                print(f"  [warn] lamp_row err: {e}")
    for p0, p1, wdt, nst in (crosswalks or []):
        try:
            nq = add_rm_zebra(scene, p0, p1, width=wdt, stripes=nst)
            print(f"    zebra {p0}->{p1}: {nq} sub-quads", flush=True)
        except Exception as e:
            print(f"  [warn] zebra err: {e}")
    for p0, p1, wdt in (cycle_crossings or []):
        try:
            nq = add_rm_cycle_crossing(scene, p0, p1, width=wdt)
            print(f"    cycle_cross {p0}->{p1}: {nq} sub-quads", flush=True)
        except Exception as e:
            print(f"  [warn] cycle crossing err: {e}")


def add_safe_lamps(scene, pts_xz, height=7.8):
    """Place single streetlamps at pre-validated asphalt-clear points (dedup >= 11m)."""
    for px, pz in pts_xz:
        if _asphalt_near(scene, px, pz, pad=0.95):
            continue
        try:
            scene.add_lamp_row([(px, pz)], spacing=10.0, style="de_galv_led", min_dedup_m=11.0, height=height)
        except Exception as e:
            print(f"  [warn] lamp err: {e}")


def add_simple_stvo_sign(scene, pos_xz, yaw_deg, code="Z205", height=2.2):
    """Grounded German StVO traffic sign built in absolute world coords (anchor-independent)."""
    from mapkit.props import STVO_ATLAS_UV
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if _asphalt_near(scene, wx, wz, pad=0.7):
        return
    gy = scene.ground_y(wx, wz)
    lx, ly, lz = scene.to_local(wx, gy, wz)
    # Buried galvanized pole
    scene.mesh.add_cylinder_world(lx, ly, lz - 0.45, lz + height, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    # Sign plate facing local direction (cos yaw, sin yaw)
    uv = STVO_ATLAS_UV.get(code, STVO_ATLAS_UV.get("Z205"))
    if uv is None:
        return
    u0, v0, u1, v1 = uv
    rad = math.radians(float(yaw_deg))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    pw, ph = 0.64, 0.64
    hw, hh = pw * 0.5, ph * 0.5
    cz = lz + height - 0.42
    d_f, d_b = 0.024, 0.008
    # front face
    fpts = [
        (lx + fx * d_f - rx * hw, ly + fy * d_f - ry * hw, cz - hh),
        (lx + fx * d_f + rx * hw, ly + fy * d_f + ry * hw, cz - hh),
        (lx + fx * d_f + rx * hw, ly + fy * d_f + ry * hw, cz + hh),
        (lx + fx * d_f - rx * hw, ly + fy * d_f - ry * hw, cz + hh),
    ]
    f_idx = [scene.mesh.add_vert(*p) for p in (fpts[0], fpts[3], fpts[2], fpts[1])]
    scene.mesh.add_face(f_idx, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    # back face
    bpts = [
        (lx + fx * d_b - rx * hw, ly + fy * d_b - ry * hw, cz - hh),
        (lx + fx * d_b + rx * hw, ly + fy * d_b + ry * hw, cz - hh),
        (lx + fx * d_b + rx * hw, ly + fy * d_b + ry * hw, cz + hh),
        (lx + fx * d_b - rx * hw, ly + fy * d_b - ry * hw, cz + hh),
    ]
    b_idx = [scene.mesh.add_vert(*p) for p in bpts]
    scene.mesh.add_face(b_idx, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def add_rook_plinth_mat(scene):
    for nm, (rgb, rough, metal, spec) in EXTRA_SOLID_MATS.items():
        try:
            scene.mat_bank.register_solid_mat(nm, rgb, roughness=rough, metallic=metal, spec=spec)
        except Exception:
            pass


# ==============================================================================
# Fast grounded 3D proud-framed windows (attached to building spine -> 0 levitation)
# ==============================================================================

def emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, wall_mat, style="casement", y_ground_base=None, lite=False):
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
        onx, ony = nx, -nz
        if cnx * onx + cny * ony >= 0.0:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    # Glass pane (proud of facade; building mass itself is grounded -> attached)
    quad(u0, u1, y0, y1, 0.03, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    # 3D outer frame
    fw = 0.085
    fd = 0.075
    quad(u0, u0 + fw, y0, y1, fd, frame_mat)
    quad(u1 - fw, u1, y0, y1, fd, frame_mat)
    quad(u0, u1, y1 - fw, y1, fd, frame_mat)
    quad(u0, u1, y0, y0 + fw, fd, frame_mat)
    if style != "simple" and not lite:
        um = uc
        quad(um - 0.035, um + 0.035, y0 + fw, y1 - fw, 0.065, frame_mat)
    if style == "raffstore":
        quad(u0 + fw, u1 - fw, y1 - wh * 0.24, y1 - fw, 0.045, "RedSteelDE")
    if style == "curtain_wall":
        quad(u0 + fw, u1 - fw, y0 + wh * 0.64, y0 + wh * 0.67, 0.06, frame_mat)
        quad(u0, u1, y0 - 0.45, y0 - 0.04, 0.03, "SpandrelPanelDE")
    # Single projecting sill
    if not lite:
        quad(u0 - 0.07, u1 + 0.07, y0 - 0.11, y0 - 0.05, 0.13, frame_mat)


def add_roof_clutter(scene, bld, seed=1, add_hvac=True, add_chimney=True):
    rng = random.Random(int(seed))
    fp = bld.footprint
    cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in fp])
    roof_top = bld.eave_y + (0.16 if bld.roof == "flat" else bld.roof_h * 0.55)
    if bld.roof == "flat" and add_hvac and poly_area([(float(p[0]), float(p[1])) for p in fp]) > 140.0:
        ox = rng.uniform(-1.2, 1.2)
        oz = rng.uniform(-1.2, 1.2)
        w = rng.uniform(1.8, 2.8)
        h = rng.uniform(0.95, 1.65)
        add_world_box(scene, cx + ox - w * 0.5, roof_top - 0.05, cz + oz - w * 0.5,
                      cx + ox + w * 0.5, roof_top + h, cz + oz + w * 0.5, "plaster_grey_de")
    if add_chimney and bld.roof in ("gable", "hip"):
        ang = rng.uniform(0, 6.28)
        ox = math.cos(ang) * 1.2
        oz = math.sin(ang) * 1.2
        top = bld.eave_y + bld.roof_h + 0.85
        add_world_box(scene, cx + ox - 0.34, bld.eave_y + bld.roof_h * 0.15, cz + oz - 0.34,
                      cx + ox + 0.34, top, cz + oz + 0.34, "brick_red_de")


def add_roof_dormers_cornice(scene, bld, idx, wall_mat, roof_mat, add_dormer=True):
    """Cycle 8: lightweight eave cornice, floor string-course and gable dormer detail for
    pitched-roof Suedstadt buildings (keeps polygon budget tiny; all parts intersect roof/wall)."""
    try:
        if len(bld.footprint) != 4:
            return
    except Exception:
        return
    L0 = float(bld.faces["0"]["L"])
    L1 = float(bld.faces["1"]["L"])
    L2 = float(bld.faces["2"]["L"])
    L3 = float(bld.faces["3"]["L"])
    eave_y = float(bld.eave_y)
    roof_h = float(getattr(bld, "roof_h", 2.0))
    long_edges = [0, 2] if (L0 + L2) >= (L1 + L3) else [1, 3]
    floors_l = int(getattr(bld, "floors", 0))
    floor_h_l = float(getattr(bld, "floor_h", 3.0))
    plinth_top_l = float(getattr(bld, "plinth_top_y", eave_y - floors_l * floor_h_l))
    # 1) projecting pale limestone eave cornice along the two long faces
    for ei in long_edges:
        fr = bld.faces[str(ei)]
        Lf = float(fr["L"])
        if Lf < 5.0:
            continue
        yaw_f = math.atan2(fr["uz"], fr["ux"])
        mx = fr["p0"][0] + fr["ux"] * Lf * 0.5 + fr["nx"] * 0.11
        mz = fr["p0"][1] + fr["uz"] * Lf * 0.5 + fr["nz"] * 0.11
        add_oriented_bar(scene, mx, eave_y - 0.12, mz, yaw_f, Lf + 0.08, 0.26, 0.18, "KS008LimestoneTrimDE")
    # 2) slim horizontal string course between ground floor and first floor on taller buildings
    if floors_l >= 3:
        y_sc = plinth_top_l + floor_h_l
        if y_sc < eave_y - 1.1:
            for ei in long_edges:
                fr = bld.faces[str(ei)]
                Lf = float(fr["L"])
                if Lf < 6.0:
                    continue
                yaw_f = math.atan2(fr["uz"], fr["ux"])
                mx = fr["p0"][0] + fr["ux"] * Lf * 0.5 + fr["nx"] * 0.075
                mz = fr["p0"][1] + fr["uz"] * Lf * 0.5 + fr["nz"] * 0.075
                add_oriented_bar(scene, mx, y_sc, mz, yaw_f, Lf + 0.02, 0.15, 0.13, "KS008LightLimestoneDE")
    # 3) gable dormer with tiny glazed front window and slanted roof cap
    if not add_dormer or str(getattr(bld, "roof", "")) != "gable" or roof_h < 1.7:
        return
    if L0 >= L1:
        eave_edges_d = [0, 2]
        half_span = L1 * 0.5
    else:
        eave_edges_d = [1, 3]
        half_span = L0 * 0.5
    if half_span < 4.1:
        return
    ei_d = eave_edges_d[idx % 2]
    fr = bld.faces[str(ei_d)]
    Lf = float(fr["L"])
    if Lf < 7.0:
        return
    uc = Lf * (0.33 if idx % 2 == 0 else 0.67)
    uc = max(1.6, min(Lf - 1.6, uc))
    d_in = 0.25 * half_span
    # Cycle 10: exact mapkit gable roof plane: roof eaves sit 0.32 m outside the wall at (eave_y - 0.08)
    # and ridge sits at the footprint midline at (eave_y + roof_h). Using the exact plane guarantees
    # dormer cap backs bury cleanly into the main roof even on very low-pitch gables.
    roof_overhang = 0.32
    slope_main = (roof_h + 0.08) / max(0.6, half_span + roof_overhang)
    def _main_roof_y(d_from_wall):
        return (eave_y - 0.08) + slope_main * (d_from_wall + roof_overhang)
    y_roof = _main_roof_y(d_in) - 0.04
    ux, uz, nx, nz = float(fr["ux"]), float(fr["uz"]), float(fr["nx"]), float(fr["nz"])
    p0x, p0z = float(fr["p0"][0]), float(fr["p0"][1])
    wx = p0x + ux * uc - nx * d_in
    wz = p0z + uz * uc - nz * d_in
    yaw_f = math.atan2(uz, ux)
    # dormer wall body (1.18 wide along facade, 1.06 deep, 1.32 tall, buried into roof slope)
    add_oriented_bar(scene, wx, y_roof + 0.12, wz, yaw_f, 1.18, 1.06, 1.32, wall_mat)
    # proud dark frame + glazed front window facing the eave
    w_wx = wx + nx * 0.57
    w_wz = wz + nz * 0.57
    add_oriented_bar(scene, w_wx, y_roof + 0.17, w_wz, yaw_f, 0.82, 0.07, 0.66, "DarkMetalFrameDE")
    add_oriented_bar(scene, w_wx + nx * 0.035, y_roof + 0.17, w_wz + nz * 0.035, yaw_f, 0.68, 0.05, 0.52, "THA7WindowAtlasDE")
    # small sill / lintel trim under & above dormer window for street-level detail
    add_oriented_bar(scene, w_wx + nx * 0.02, y_roof - 0.20, w_wz + nz * 0.02, yaw_f, 0.92, 0.12, 0.08, "KS008LimestoneTrimDE")
    # Cycle 9: proper gable dormer cap meeting the main roof cleanly.
    # Ridge runs from the front gable peak (downslope) back to the main roof surface (upslope) so
    # the back end is buried in the main roof plane instead of floating above it; a front gable
    # triangle closes the dormer face between the ridge and the side eaves.
    hd_f = 0.56   # front face offset toward eave (+n)
    hd_b = 0.62   # back face offset upslope (-n)
    # exact main roof heights at front/back faces of the dormer cap
    y_front_roof = _main_roof_y(max(0.0, d_in - hd_f))
    y_back_main = _main_roof_y(d_in + hd_b) - 0.035   # buried 3.5 cm inside main roof plane
    y_peak = y_front_roof + 1.24
    y_eave_side = y_front_roof + 0.84
    half_w = 0.66
    # front gable peak world point & back buried ridge world point
    rf = (wx + nx * hd_f, y_peak, wz + nz * hd_f)
    rb = (wx - nx * hd_b, y_back_main, wz - nz * hd_b)
    for side in (-1.0, 1.0):
        # front eave corner and back eave corner (back drops 2 cm further to close any seam)
        ff = (wx + nx * hd_f + ux * (side * half_w), y_eave_side, wz + nz * hd_f + uz * (side * half_w))
        fb = (wx - nx * hd_b + ux * (side * half_w), y_back_main - 0.04, wz - nz * hd_b + uz * (side * half_w))
        l_rf = scene.to_local(*rf); l_rb = scene.to_local(*rb)
        l_ff = scene.to_local(*ff); l_fb = scene.to_local(*fb)
        scene.mesh.add_quad_auto_uv(l_rf, l_ff, l_fb, l_rb, roof_mat, force_up=True)
        # thin fascia underside edge so cap reads from street level
        l_ff_lo = scene.to_local(ff[0], ff[1] - 0.10, ff[2])
        l_rf_lo = scene.to_local(rf[0], rf[1] - 0.08, rf[2])
        scene.mesh.add_quad_auto_uv(l_ff_lo, l_ff, l_rf, l_rf_lo, "plinth_dark_de")
    # front gable triangle (wall_mat) filling between side eaves and ridge peak
    lf_l = scene.to_local(wx + nx * hd_f + ux * (-0.59), y_eave_side + 0.02, wz + nz * hd_f + uz * (-0.59))
    lf_r = scene.to_local(wx + nx * hd_f + ux * (0.59), y_eave_side + 0.02, wz + nz * hd_f + uz * (0.59))
    lf_p = scene.to_local(rf[0], y_peak - 0.01, rf[2])
    tri_ids = [scene.mesh.add_vert(*lf_l), scene.mesh.add_vert(*lf_r), scene.mesh.add_vert(*lf_p)]
    scene.mesh.add_face(tri_ids, wall_mat, uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)])


# ==============================================================================
# Custom retaining walls, park paths, hedges, memorials
# ==============================================================================

def clip_polyline_off_asphalt(scene, pts_xz, pad=1.2):
    """Return list of contiguous polyline segments whose vertices+midpoints are clear of asphalt."""
    segs = []
    cur = []
    for i in range(len(pts_xz) - 1):
        a = pts_xz[i]
        b = pts_xz[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(1, int(math.ceil(L / 0.8)))
        seg_ok = True
        for k in range(ns + 1):
            x = a[0] + (b[0] - a[0]) * k / ns
            z = a[1] + (b[1] - a[1]) * k / ns
            if _asphalt_near(scene, x, z, pad=pad):
                seg_ok = False
                break
        if seg_ok:
            if not cur:
                cur = [a]
            cur.append(b)
        else:
            if len(cur) >= 2:
                segs.append(cur)
            cur = []
    if len(cur) >= 2:
        segs.append(cur)
    return segs


def add_retaining_wall(scene, pts_xz, thickness=0.65, height_above=0.95, mat="stone_wall_de",
                       cap_mat="granite_de", pad=1.1):
    """Stepped historic stone retaining wall conforming to terrain with granite coping & buried skirt."""
    segs = clip_polyline_off_asphalt(scene, pts_xz, pad=pad)
    for seg in segs:
        for i in range(len(seg) - 1):
            a, b = seg[i], seg[i + 1]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz)
            if L < 0.6:
                continue
            yaw = math.atan2(dz, dx)
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            ga = scene.ground_y(a[0], a[1])
            gb = scene.ground_y(b[0], b[1])
            g_top = max(ga, gb) + height_above
            g_bot = min(ga, gb) - 1.0
            # Main stone body
            add_oriented_bar(scene, mx, 0.5 * (g_top + g_bot), mz, yaw, L + 0.12, thickness, g_top - g_bot, mat)
            # Granite coping slab overhang on top
            add_oriented_bar(scene, mx, g_top + 0.08, mz, yaw, L + 0.20, thickness + 0.18, 0.16, cap_mat)
            # Vertical stone buttress/pilaster at joint
            add_oriented_bar(scene, a[0], 0.5 * (g_top + g_bot), a[1], yaw, 0.55, thickness + 0.16, g_top - g_bot, mat)


def add_terrain_path(scene, pts_xz, width=2.2, mat="KS008GravelPathDE", pad=1.2, lift=0.025):
    """Grounded terrain-conforming park path ribbon with buried edge skirts."""
    if len(pts_xz) < 2:
        return
    samples = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / 1.8)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    rows = []
    hw = width * 0.5
    for idx, (wx, wz) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(len(samples) - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / tl, dx / tl
        lx, lz = wx + nx * hw, wz + nz * hw
        rx, rz = wx - nx * hw, wz - nz * hw
        if _asphalt_near(scene, wx, wz, pad=pad) or _asphalt_near(scene, lx, lz, pad=pad * 0.6) or _asphalt_near(scene, rx, rz, pad=pad * 0.6):
            rows.append(None)
            continue
        ly = scene.ground_y(lx, lz) + lift
        ry = scene.ground_y(rx, rz) + lift
        my = scene.ground_y(wx, wz) + lift
        rows.append(((lx, ly, lz), (wx, my, wz), (rx, ry, rz)))

    def quad3(p0, p1, p2, p3, m):
        l0, l1, l2, l3 = scene.to_local(*p0), scene.to_local(*p1), scene.to_local(*p2), scene.to_local(*p3)
        scene.mesh.add_quad_auto_uv(l0, l1, l2, l3, m, force_up=True)

    for i in range(len(rows) - 1):
        r0, r1 = rows[i], rows[i + 1]
        if r0 is None or r1 is None:
            continue
        quad3(r0[0], r0[1], r1[1], r1[0], mat)
        quad3(r0[1], r0[2], r1[2], r1[1], mat)
        # Buried side skirts (no levitation)
        for a, b in ((r0[0], r1[0]), (r0[2], r1[2])):
            ab = (a[0], a[1] - 0.35, a[2])
            bb = (b[0], b[1] - 0.35, b[2])
            la, lb, lb2, la2 = scene.to_local(*a), scene.to_local(*b), scene.to_local(*bb), scene.to_local(*ab)
            scene.mesh.add_quad_auto_uv(la, lb, lb2, la2, mat)


def add_hedge_grounded(scene, pts_xz, height=1.05, width=0.82, seed=42, pad=0.85, step=0.85):
    """Grounded organic alpha-MASK hedge (buried dark foliage trough + double-sided leaf cards)."""
    if len(pts_xz) < 2:
        return
    rng = random.Random(int(seed))
    samples = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / float(step))))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    for idx, (wx, wz) in enumerate(samples):
        if _asphalt_near(scene, wx, wz, pad=pad):
            continue
        gy = scene.ground_y(wx, wz)
        bw = width * 0.32
        add_world_box(scene, wx - bw, gy - 0.65, wz - bw, wx + bw, gy + height * 0.58, wz + bw, "BotanicalLeafDarkDE")
        for _ in range(2):
            ang = rng.uniform(0.0, math.pi)
            dx_, dz_ = math.cos(ang), math.sin(ang)
            hw = width * rng.uniform(0.52, 0.74)
            ht_bot = gy - 0.38
            ht_top = gy + height * rng.uniform(0.88, 1.10)
            cx_ = wx + rng.uniform(-0.10, 0.10)
            cz_ = wz + rng.uniform(-0.10, 0.10)
            p0 = (cx_ - dx_ * hw, ht_bot, cz_ - dz_ * hw)
            p1 = (cx_ + dx_ * hw, ht_bot, cz_ + dz_ * hw)
            p2 = (cx_ + dx_ * hw * 0.86, ht_top, cz_ + dz_ * hw * 0.86)
            p3 = (cx_ - dx_ * hw * 0.86, ht_top, cz_ - dz_ * hw * 0.86)
            lpts = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
            idxs = [scene.mesh.add_vert(*p) for p in lpts]
            scene.mesh.add_face(idxs, "BotanicalLeafMaskDE",
                                uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
            idxs2 = [scene.mesh.add_vert(*p) for p in (p1, p0, p3, p2)]
            scene.mesh.add_face(idxs2, "BotanicalLeafMaskDE",
                                uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


# ==============================================================================
# Generic matched LoD2/OSM building
# ==============================================================================

def build_regular_building(scene, bld_rec, idx, block_id, forced_style=None, precomputed_fp=None):
    lite_win = bool((forced_style or {}).get("lite_windows", False)) or (block_id == "ks008_ost_kultur_nord_5")
    fp = precomputed_fp if precomputed_fp is not None else prep_building_fp(scene, bld_rec, forced_style)
    if fp is None:
        return None
    n_edges = len(fp)
    cx, cz = poly_centroid(fp)
    area = poly_area(fp)
    h_total = max(4.0, float(bld_rec.get("height_m") or 10.0))
    if n_edges > 14:
        step = max(1, n_edges // 12)
        fp = ensure_ccw(fp[::step])
        n_edges = len(fp)
        if poly_area(fp) < 14.0:
            return None

    rshp = (bld_rec.get("roof_shape") or "").lower()
    rcol = (bld_rec.get("roof_colour") or "").lower()
    bcol = (bld_rec.get("building_colour") or "").lower()
    bmat = (bld_rec.get("building_material") or "").lower()
    btype = (bld_rec.get("building_type") or "").lower()
    bname = (bld_rec.get("name") or "").strip()

    # Roof style (pitched only for 4-vert footprints; >4 edges use flat parapet roof)
    if n_edges != 4:
        roof = "flat"
    elif forced_style and forced_style.get("roof"):
        roof = forced_style["roof"]
    elif "flat" in rshp or btype in ("commercial", "retail", "office", "supermarket", "industrial", "warehouse", "parking", "school", "hospital"):
        roof = "flat"
    elif "hipped" in rshp or "hip" in rshp or "pyramidal" in rshp:
        roof = "hip"
    elif "gabled" in rshp or "gable" in rshp or "mansard" in rshp:
        roof = "gable"
    else:
        roof = "flat" if (h_total >= 15.5 or area > 420.0) else ("hip" if idx % 3 == 0 else "gable")

    if forced_style and forced_style.get("roof_mat"):
        roof_mat = forced_style["roof_mat"]
    elif roof == "flat":
        roof_mat = "concrete_conc"
    elif "black" in rcol or "grey" in rcol or "gray" in rcol or "slate" in rcol:
        roof_mat = "roof_slate_de"
    else:
        roof_mat = "roof_clay_de" if (idx % 4 != 0) else "roof_slate_de"

    if forced_style and forced_style.get("wall_mat"):
        wall_mat = forced_style["wall_mat"]
    elif "brick" in bmat or "red" in bcol or "brown" in bcol:
        wall_mat = "brick_red_de" if idx % 2 == 0 else "brick_sand_de"
    elif "stone" in bmat or "sandstone" in bmat or btype in ("church", "public", "civic"):
        wall_mat = "stone_wall_de"
    elif "concrete" in bmat or "grey" in bcol or "gray" in bcol or btype in ("industrial", "warehouse", "parking", "hospital"):
        wall_mat = "plaster_grey_de" if h_total > 10.0 else "concrete_conc"
    elif "yellow" in bcol or "beige" in bcol or "cream" in bcol or "ochre" in bcol:
        wall_mat = "plaster_warm_de"
    else:
        wall_mat = WALL_MATS[(idx * 7 + 3) % len(WALL_MATS)]

    if roof == "flat":
        floor_h = 3.25 if h_total > 14 else 3.0
        floors = max(1, min(11, int(round((h_total - 0.65 - 0.55) / floor_h))))
        floor_h = max(2.7, (h_total - 0.65 - 0.55) / floors)
    else:
        roof_add = min(3.4, max(1.6, min(18.0, area / max(1.0, n_edges * 4.0)) * 0.30))
        floor_h = 3.05 if h_total > 8.5 else 2.85
        floors = max(1, min(8, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.6, (h_total - 0.65 - roof_add) / floors)

    try:
        bld = scene.add_building(
            footprint_xz=fp,
            floors=floors,
            floor_h=round(floor_h, 3),
            roof=roof,
            roof_mat=roof_mat,
            wall_mat=wall_mat,
            plinth_h=0.65,
            mask=False,
            collider=True,
            name=f"{block_id}_b{idx:03d}",
        )
    except Exception as e:
        print(f"  [warn] {block_id} b{idx} add_building err: {e}")
        return None

    frame_mat = "WhiteFrameDE" if idx % 3 != 0 else "DarkMetalFrameDE"
    if forced_style and forced_style.get("win_style"):
        win_style = forced_style["win_style"]
    elif h_total >= 15.0 and area > 260.0 and idx % 3 == 0:
        win_style = "curtain"
    elif idx % 5 == 0:
        win_style = "raffstore"
    else:
        win_style = "casement"

    edge_lens = [(i, bld.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge

    shop_name = kbk._ascii_clean(bld_rec.get("shop_name") or "", 22)
    # Do not put shop signage on named civic/public institutions whose OSM name leaked into shop_name
    if shop_name in ("Hermann-Schafft-Haus", "Kreishaus Nebengeb", "SPD-Bezirk Hessen-N", "Museum fuer Sepulkral"):
        shop_name = ""
    suedstadt_shop_block = block_id in SUEDSTADT_TENANT_POOLS
    if suedstadt_shop_block:
        ensure_shop_atlases(scene, block_id)

    def face_shop_clear(fr, pad_front=0.30):
        p0x, p0z = fr["p0"]
        for t in (0.15, 0.5, 0.85):
            uc = fr["L"] * t
            wx = p0x + fr["ux"] * uc + fr["nx"] * pad_front
            wz = p0z + fr["uz"] * uc + fr["nz"] * pad_front
            if _asphalt_near(scene, wx, wz, pad=0.30):
                return False
        return True

    def face_awning_clear(fr, aw_d=1.15):
        p0x, p0z = fr["p0"]
        for t in (0.12, 0.35, 0.65, 0.88):
            uc = fr["L"] * t
            wx = p0x + fr["ux"] * uc + fr["nx"] * (aw_d + 0.55)
            wz = p0z + fr["uz"] * uc + fr["nz"] * (aw_d + 0.55)
            if _asphalt_near(scene, wx, wz, pad=0.25):
                return False
        return True

    btype_shop = any(k in btype for k in ("commercial", "retail", "mixed", "office", "apartments", "house", "yes"))
    auto_shop = (suedstadt_shop_block and btype_shop and floors >= 2 and h_total < 17.0 and
                 edge_lens[0][1] >= 8.5 and (idx % 2 == 0))
    has_shop = bool(shop_name) or (floors >= 2 and edge_lens[0][1] >= 12.0 and h_total >= 9.0 and
                                   btype in ("commercial", "retail", "mixed", "office") and idx % 2 == 0) or auto_shop
    shop_edge_idx = None
    if has_shop and floors >= 2:
        # Choose the longest asphalt-clear edge (main first, else second)
        for cand_e in (main_edge, second_edge):
            if face_shop_clear(bld.faces[str(cand_e)], pad_front=0.35):
                shop_edge_idx = cand_e
                break
        if shop_edge_idx is not None:
            fr_s = bld.faces[str(shop_edge_idx)]
            # Cycle 5: shared 384x256 PIL tenant signage atlas per Suedstadt block (unique non-repeating
            # names, 12:1 aspect-matched cells, zero per-sign images) + matching striped fabric awnings.
            aw_pairs = [
                ("RedSteelDE", "KS008AwningCreamDE"),
                ("KS008AwningBlueDE", "KS008AwningCreamDE"),
                ("KS008AwningGreenDE", "KS008AwningCreamDE"),
                ("RedSteelDE", "KS008AwningCreamDE"),
                ("KS008AwningOchreDE", "KS008AwningCreamDE"),
                ("KS008AwningBlueDE", "KS008AwningCreamDE"),
                ("KS008AwningGreenDE", "KS008AwningCreamDE"),
                ("KS008AwningOchreDE", "KS008AwningCreamDE"),
            ]
            aw_mat, aw_stripe = aw_pairs[(idx * 5 + 1) % len(aw_pairs)]
            try:
                # Add custom colored 3D striped awning only when clear of asphalt; else glazed shopfront with fascia only
                want_awning = face_awning_clear(fr_s, 1.15) and fr_s["L"] >= 7.0
                if suedstadt_shop_block:
                    pool = SUEDSTADT_TENANT_POOLS[block_id]
                    seq = int(getattr(scene, "_ks_shop_seq", 0))
                    scene._ks_shop_seq = seq + 1
                    t_idx = seq % len(pool)
                    tenant = pool[t_idx]
                    shop_name = tenant
                    bld.add_shopfront(str(shop_edge_idx), ground_h=min(floor_h + 0.30, 3.55),
                                      sign_text=None, awning_color=None,
                                      frame_mat="DarkMetalFrameDE")
                    cfg = bld._shopfronts[id(fr_s)]
                    cfg["sign_key"] = _tenant_atlas_key(block_id, t_idx)
                    cfg["sign_uv"] = _tenant_atlas_uv(t_idx)
                else:
                    bld.add_shopfront(str(shop_edge_idx), ground_h=min(floor_h + 0.30, 3.55),
                                      sign_text=shop_name or None, awning_color=None,
                                      frame_mat="DarkMetalFrameDE")
                if want_awning:
                    L_s = fr_s["L"]
                    n_str = 4 if L_s < 9.5 else (6 if L_s < 14.0 else 8)
                    add_shop_awning(scene, fr_s, 0.55, L_s - 0.55, bld.plinth_top_y + 2.95,
                                    aw_d=1.05, aw_h=0.34, mat=aw_mat,
                                    stripe_mat=aw_stripe, n_stripes=n_str)
                main_edge = shop_edge_idx  # suppress ground-floor windows on shopfront edge
            except Exception as e:
                print(f"  [warn] shopfront err {block_id} b{idx}: {e}")
                has_shop = False
                shop_edge_idx = None
        else:
            has_shop = False

    # Lightweight 3D proud-framed windows on ALL faces
    max_bays_cap = 5 if n_edges == 4 else 3
    for ei in range(n_edges):
        fr = bld.faces[str(ei)]
        L = float(fr["L"])
        if L < 4.6:
            continue
        is_main = (ei == main_edge)
        u_off = 0.9
        usable = max(0.8, L - 2.0 * u_off)
        bay_w = 4.8 if is_main else 5.5
        nb = max(1, min(max_bays_cap, int(round(usable / bay_w))))
        start_fl = 1 if (has_shop and ei == main_edge) else 0
        if floors <= start_fl:
            continue
        ww = min(1.42 if is_main else 1.28, bay_w * 0.46)
        wh = min(1.50, floor_h - 1.08)
        if wh < 0.55:
            continue
        wy_base = 0.86
        for fl in range(start_fl, floors):
            fl_y0 = bld.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + wy_base
            if wy0 + wh > bld.eave_y - 0.22:
                wy0 = max(fl_y0 + 0.35, bld.eave_y - 0.22 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, wall_mat,
                                 style=win_style, y_ground_base=bld.y_base + 0.15, lite=lite_win)

    # Entry door on secondary edge for smaller residential buildings
    if (not has_shop) and floors >= 1 and edge_lens[1][1] >= 6.5 and idx % 3 == 0:
        try:
            bld.add_entry_door(str(second_edge), center_u=bld.faces[str(second_edge)]["L"] * 0.5,
                               width=1.08, height=2.15, frame_mat="DarkMetalFrameDE",
                               door_mat="plinth_dark_de", with_canopy=True)
        except Exception:
            pass

    # Occasional lightweight balcony slabs/rails on residential blocks (only if balcony zone is clear of asphalt)
    if (not lite_win) and floors >= 3 and floors <= 5 and area >= 160.0 and n_edges == 4 and idx % 5 == 1:
        fr_m = bld.faces[str(main_edge)]
        yaw_f = math.atan2(fr_m["uz"], fr_m["ux"])
        L_m = fr_m["L"]
        balc_ok = True
        for uc in (L_m * 0.34, L_m * 0.66):
            wx_chk = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 1.55
            wz_chk = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 1.55
            if _asphalt_near(scene, wx_chk, wz_chk, pad=0.75):
                balc_ok = False
                break
        if balc_ok:
            for fl in range(1, floors):
                wy_b = bld.plinth_top_y + fl * floor_h
                for uc in (L_m * 0.34, L_m * 0.66):
                    wx_b = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 0.58
                    wz_b = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 0.58
                    add_oriented_bar(scene, wx_b, wy_b - 0.08, wz_b, yaw_f, 2.1, 1.02, 0.13, "concrete_conc")
                    wx_r = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 1.02
                    wz_r = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 1.02
                    add_oriented_bar(scene, wx_r, wy_b + 0.90, wz_r, yaw_f, 2.1, 0.06, 0.90, "GalvSteelDE")

    add_roof_clutter(scene, bld, seed=idx * 97 + 5, add_hvac=(roof == "flat"), add_chimney=(roof != "flat"))
    # Cycle 8: pitched-roof Suedstadt facade/roof enrichment (cornice + string course + dormers)
    if roof in ("gable", "hip") and area >= 75.0 and n_edges == 4 and not lite_win:
        add_dormer_flag = (roof == "gable") and (idx % 3 == 0) and area >= 95.0
        add_roof_dormers_cornice(scene, bld, idx, wall_mat, roof_mat, add_dormer=add_dormer_flag)
    return bld


# ==============================================================================
# HERO 1: Grimmwelt Kassel (East strip)
# ==============================================================================

def build_grimmwelt_hero(scene):
    """Grimmwelt Kassel: pale limestone stepped museum, panoramic south glazing, rooftop terrace."""
    # Cleaned 10-vertex LoD2 polygon of Grimmwelt (verified asphalt-free)
    poly = [
        (6075.8, -6298.2), (6077.8, -6330.2), (6105.9, -6327.2), (6118.2, -6326.0),
        (6118.3, -6328.5), (6144.0, -6326.3), (6143.0, -6306.6), (6129.6, -6306.6),
        (6129.4, -6301.8), (6129.2, -6294.9),
    ]
    fp = ensure_ccw(poly)
    bld = scene.add_building(
        footprint_xz=fp,
        floors=3, floor_h=3.85,
        roof="flat", roof_mat="KS008RoofTerraceDE", wall_mat="KS008LightLimestoneDE",
        plinth_h=0.85, mask=False, collider=True, name="ks008_grimmwelt_hero",
    )
    # Identify edges by outward normal & length for detailed glazing
    # South facade: edge with normal pointing south (+z) and longest length (~53m)
    south_e = 0
    best = -1e9
    for i in range(len(fp)):
        fr = bld.faces[str(i)]
        score = fr["nz"] * fr["L"]
        if score > best:
            best = score
            south_e = i
    south_fr = bld.faces[str(south_e)]
    Ls = south_fr["L"]
    # Panoramic glazing curtain wall across all 3 floors of the south facade
    n_bays_s = 12
    usable = Ls - 3.0
    bay_w = usable / n_bays_s
    for fl in range(3):
        fl_y0 = bld.plinth_top_y + fl * 3.85
        wy0 = fl_y0 + 0.55
        wh = min(2.85, 3.85 - 0.85)
        for b in range(n_bays_s):
            uc = 1.5 + usable * (b + 0.5) / n_bays_s
            emit_fast_window(scene, south_fr, uc, wy0, min(3.25, bay_w * 0.90), wh,
                             "DarkMetalFrameDE", "KS008LightLimestoneDE",
                             style="curtain_wall", y_ground_base=bld.y_base + 0.15)
    # West and East facades: limestone fins + casement/ribbon windows
    # Cycle 5: varied exhibition-bay rhythm on the panoramic south facade (1.55x tall curtain bays +
    # double-width feature bays at x-index 2/5/8/11 and a recessed dark pavilion bay at bay 7).
    feat_bays = {2, 5, 8, 11}
    for fl in range(3):
        fl_y0 = bld.plinth_top_y + fl * 3.85
        wy0 = fl_y0 + 0.55
        wh = min(2.85, 3.85 - 0.85)
        for b in range(n_bays_s):
            uc = 1.5 + usable * (b + 0.5) / n_bays_s
            if b == 7:
                # Recessed dark-bronze exhibition entrance bay with full-height glass entry
                emit_fast_window(scene, south_fr, uc, fl_y0 + 0.42, min(bay_w * 0.74, 2.0), min(3.05, 3.85 - 0.60),
                                 "KS008BinAnthraciteDE", "KS008LightLimestoneDE",
                                 style="curtain_wall", y_ground_base=bld.y_base + 0.15)
            elif b in feat_bays:
                # Double-width feature gallery window with transom & spandrel
                emit_fast_window(scene, south_fr, uc + 0.25, wy0 - 0.08, min(bay_w * 1.28, 4.1), wh + 0.18,
                                 "KS008BinAnthraciteDE", "KS008LightLimestoneDE",
                                 style="curtain_wall", y_ground_base=bld.y_base + 0.15)
            else:
                # Narrow vertical exhibition slot window with high limestone spandrel base
                emit_fast_window(scene, south_fr, uc, wy0 + 0.18, min(bay_w * 0.66, 2.35), wh - 0.36,
                                 "DarkMetalFrameDE", "KS008LightLimestoneDE",
                                 style="curtain_wall", y_ground_base=bld.y_base + 0.15)
    for ei in range(len(fp)):
        if ei == south_e:
            continue
        fr = bld.faces[str(ei)]
        L = fr["L"]
        if L < 5.0:
            continue
        nb = max(1, min(5, int(round(L / 5.5))))
        b_w = L / nb
        for fl in range(3):
            fl_y0 = bld.plinth_top_y + fl * 3.85
            wy0 = fl_y0 + 0.95
            wh = min(1.75, 3.85 - 1.55)
            for b in range(nb):
                uc = b_w * (b + 0.5)
                emit_fast_window(scene, fr, uc, wy0, min(2.0, b_w * 0.52), wh,
                                 "DarkMetalFrameDE", "KS008LightLimestoneDE",
                                 style="casement", y_ground_base=bld.y_base + 0.15)

    # Architectural limestone vertical fins along south facade (grounded to plinth top)
    eave = bld.eave_y
    y_top = eave + 0.58
    for b in range(n_bays_s + 1):
        uc = 1.5 + usable * b / n_bays_s
        wx = south_fr["p0"][0] + south_fr["ux"] * uc + south_fr["nx"] * 0.34
        wz = south_fr["p0"][1] + south_fr["uz"] * uc + south_fr["nz"] * 0.34
        # Cycle 5: alternate fin depths/heights for varied sculptural vertical rhythm
        f_dep = 0.66 if (b % 3 == 0) else 0.50
        f_wid = 0.40 if (b % 3 == 0) else 0.28
        f_add = 0.20 if (b % 4 == 0) else 0.0
        add_oriented_bar(scene, wx, 0.5 * (bld.ground_y_min - 0.6 + y_top + 1.35 + f_add), wz,
                         math.atan2(south_fr["uz"], south_fr["ux"]),
                         f_wid, f_dep, (y_top + 1.35 + f_add) - (bld.ground_y_min - 0.6), "KS008LimestoneTrimDE")
    # Deep vertical limestone fin relief on west & east flanks + north facades (origami-like thick blade fins)
    for ei in range(len(fp)):
        if ei == south_e:
            continue
        fr = bld.faces[str(ei)]
        L = fr["L"]
        if L < 5.0:
            continue
        n_fins = max(3, min(9, int(round(L / 3.6))))
        # alternate taller/shorter blade fins for crisp relief and folded cornice silhouette
        def _fin_top(uc, _fr=fr, _L=L):
            # tallest near south corners, folded lower mid-flank
            t = uc / max(1.0, _L)
            return eave + (1.15 + 0.95 * abs(t - 0.5) * 2.0)
        add_facade_fins(scene, fr, n_fins, bld.ground_y_min - 0.6, _fin_top,
                        depth=0.62, thick=0.38, mat="KS008LimestoneTrimDE", margin=0.55, protrude_center=0.30)
        # Secondary shallower inner limestone reveal fin strips between main fins
        add_facade_fins(scene, fr, max(2, n_fins - 1), bld.plinth_top_y + 0.35, eave + 0.35,
                        depth=0.36, thick=0.24, mat="KS008LightLimestoneDE", margin=1.2, protrude_center=0.18)
    # Horizontal limestone belt course between floors on south & side faces
    for ei in range(len(fp)):
        fr = bld.faces[str(ei)]
        if fr["L"] < 4.0:
            continue
        for y_band in (bld.plinth_top_y + 3.75, bld.plinth_top_y + 7.65):
            p0 = (fr["p0"][0] + fr["nx"] * 0.14, y_band, fr["p0"][1] + fr["nz"] * 0.14)
            p1 = (fr["p0"][0] + fr["ux"] * fr["L"] + fr["nx"] * 0.14, y_band, fr["p0"][1] + fr["uz"] * fr["L"] + fr["nz"] * 0.14)
            add_oriented_bar(scene, 0.5 * (p0[0] + p1[0]), y_band, 0.5 * (p0[2] + p1[2]),
                             math.atan2(fr["uz"], fr["ux"]), fr["L"] + 0.2, 0.44, 0.26, "KS008LimestoneTrimDE")

    # Stepped sculpted origami folded limestone roof shell over east/central wing, glass balustrade & roof terrace
    deck_y = eave + 0.18
    # Cycle 5: Recessed warm timber roof terrace deck flush INSIDE the parapet/foundation envelope
    # (inset 1.1m from west/north/south edge -> eliminates brown projecting corner lip over slope)
    add_world_box(scene, 6081.0, eave, -6323.6, 6124.0, deck_y + 0.02, -6301.2, "KS008DeckTimberDE")
    # Recessed stone foundation plinth skirt under west terrace perimeter (seamless grounded support)
    add_world_box(scene, 6079.6, eave - 0.85, -6324.4, 6124.4, eave - 0.02, -6301.0, "KS008LightLimestoneDE")
    # 10cm warm limestone edge kerb framing the recessed timber deck flush with parapet
    add_world_box(scene, 6080.2, deck_y - 0.04, -6324.2, 6081.0, deck_y + 0.06, -6301.0, "KS008LightLimestoneDE")
    add_world_box(scene, 6080.2, deck_y - 0.04, -6324.2, 6124.2, deck_y + 0.06, -6323.4, "KS008LightLimestoneDE")
    # --- Dramatic folded limestone roof shell (multi-facet origami prism) ---
    # High origami spine ridge across central-east roof running SW-NE (x 6102..6138, z -6323..-6306)
    # Facet A: steep tilted west slope from high spine down to west terrace edge
    add_tilted_slab(scene, [
        (6094.0, eave + 1.05, -6325.8),
        (6118.0, eave + 3.65, -6321.0),
        (6131.0, eave + 3.25, -6307.4),
        (6104.0, eave + 1.45, -6304.8),
    ], thickness=0.42, mat="KS008LightLimestoneDE")
    # Facet B: eastern origami wing sweeping down toward east facade (steep fold)
    add_tilted_slab(scene, [
        (6118.0, eave + 3.65, -6321.0),
        (6144.3, eave + 2.15, -6326.5),
        (6143.4, eave + 1.25, -6306.2),
        (6131.0, eave + 3.25, -6307.4),
    ], thickness=0.40, mat="KS008LimestoneTrimDE")
    # Facet C: sculptural prow / east high end folded gable wing cantilevering over SE red sign corner
    add_tilted_slab(scene, [
        (6126.0, eave + 3.35, -6312.5),
        (6144.8, eave + 2.35, -6319.0),
        (6144.5, eave + 1.55, -6307.5),
        (6131.2, eave + 3.10, -6307.2),
    ], thickness=0.34, mat="KS008LightLimestoneDE")
    # Facet D: low folded limestone prow / stepped terrace wing at north-west corner
    add_tilted_slab(scene, [
        (6078.2, eave + 2.55, -6330.6),
        (6104.0, eave + 1.75, -6327.8),
        (6105.5, eave + 0.55, -6318.0),
        (6080.0, eave + 0.95, -6322.0),
    ], thickness=0.36, mat="KS008LimestoneTrimDE")
    # Cycle 4: Crisp dark zinc valley-flashing strips concealing straight slab joins between the 4 folds
    fold_edges = [
        ((6118.0, eave + 3.65, -6321.0), (6131.0, eave + 3.25, -6307.4)),
        ((6104.0, eave + 1.45, -6304.8), (6104.0, eave + 1.75, -6327.8)),
        ((6131.0, eave + 3.25, -6307.4), (6144.3, eave + 2.15, -6326.5)),
        ((6126.0, eave + 3.35, -6312.5), (6131.2, eave + 3.10, -6307.2)),
        ((6104.0, eave + 1.45, -6304.8), (6118.0, eave + 3.65, -6321.0)),
        ((6104.0, eave + 1.75, -6327.8), (6118.0, eave + 3.65, -6321.0)),
    ]
    for pa_f, pb_f in fold_edges:
        add_valley_flashing(scene, pa_f, pb_f, width=0.46, thick=0.34, mat="KS008ZincFlashingDE")
    # Angled limestone miter ribs bracing the principal roof fold joints
    add_miter_rib(scene, 6104.0, -6304.8, eave + 0.85, eave + 1.55, math.radians(90.0), thick=0.30, depth=0.28)
    add_miter_rib(scene, 6104.0, -6327.8, eave + 1.15, eave + 1.85, math.radians(90.0), thick=0.30, depth=0.28)
    add_miter_rib(scene, 6131.0, -6307.4, eave + 2.55, eave + 3.35, math.radians(28.0), thick=0.30, depth=0.30)
    add_miter_rib(scene, 6118.0, -6321.0, eave + 3.05, eave + 3.75, math.radians(64.0), thick=0.30, depth=0.30)
    # Faceted skylight glazing strip inlaid along the east origami wing fold
    add_tilted_slab(scene, [
        (6122.5, eave + 3.24, -6318.2),
        (6141.2, eave + 2.22, -6323.4),
        (6140.9, eave + 1.75, -6312.4),
        (6129.2, eave + 3.05, -6309.5),
    ], thickness=0.12, mat="THA7WindowAtlasDE")
    # Sculpted deep folded limestone parapet crest along south & west edges (dramatic origami zig-zag)
    south_pts = [(6076.2, -6298.2), (6084.5, -6297.8), (6092.2, -6297.2), (6100.0, -6296.8),
                 (6112.0, -6296.4), (6123.0, -6295.6), (6129.4, -6294.9), (6143.2, -6306.6), (6144.2, -6326.3)]
    south_tops = [eave + 2.15, eave + 1.35, eave + 2.65, eave + 1.55,
                  eave + 2.95, eave + 2.15, eave + 3.15, eave + 2.75, eave + 1.95]
    add_folded_parapet(scene, south_pts, south_tops, thick=0.86, y_bottom=eave - 0.35, mat="KS008LimestoneTrimDE")
    # North terraced folded roof crest overlooking Weinberg park
    north_pts = [(6077.8, -6330.2), (6090.0, -6329.0), (6105.9, -6327.2), (6118.2, -6326.0), (6132.0, -6326.4), (6144.0, -6326.3)]
    north_tops = [eave + 2.55, eave + 1.75, eave + 2.95, eave + 1.95, eave + 2.85, eave + 2.35]
    add_folded_parapet(scene, north_pts, north_tops, thick=0.82, y_bottom=eave - 0.35, mat="KS008LightLimestoneDE")
    # West folded limestone crest with strong 3-fold origami cadence
    west_pts = [(6075.8, -6298.2), (6076.4, -6308.0), (6076.8, -6316.0), (6077.3, -6323.5), (6077.8, -6330.2)]
    west_tops = [eave + 2.25, eave + 1.45, eave + 2.85, eave + 1.60, eave + 2.45]
    add_folded_parapet(scene, west_pts, west_tops, thick=0.78, y_bottom=eave - 0.35, mat="KS008LimestoneTrimDE")
    # Vertical limestone origami fold ribs bracing the roof shell (structural rhythm, grounded on deck/eave)
    for rx, rz, ry in [(6100.0, -6316.5, 1.55), (6107.5, -6315.5, 2.05), (6115.5, -6314.5, 2.65),
                       (6123.5, -6313.5, 2.85), (6133.0, -6309.5, 2.55)]:
        add_world_box(scene, rx - 0.14, eave, rz - 0.24, rx + 0.14, eave + ry + 0.45, rz + 0.24, "KS008LimestoneTrimDE")

    # Glass balustrade along south terrace & west/north edges (grounded on roof deck)
    for k in range(10):
        px = 6081.5 + k * 4.2
        add_world_box(scene, px - 0.045, deck_y, -6301.5, px + 0.045, deck_y + 1.12, -6301.35, "GalvSteelDE")
    for k in range(9):
        px0 = 6081.5 + k * 4.2
        px1 = px0 + 4.2
        la = scene.to_local(px0 + 0.10, deck_y + 0.14, -6301.42)
        lb = scene.to_local(px1 - 0.10, deck_y + 0.14, -6301.42)
        lc = scene.to_local(px1 - 0.10, deck_y + 1.06, -6301.42)
        ld = scene.to_local(px0 + 0.10, deck_y + 1.06, -6301.42)
        scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "BusShelterGlassDE")
    # Top handrail along south glass balustrade
    add_world_box(scene, 6081.4, deck_y + 1.08, -6301.50, 6119.4, deck_y + 1.14, -6301.36, "GalvSteelDE")
    # West terrace glass windbreak fin along west roof edge (robust mullioned structural frame)
    la = scene.to_local(6079.6, deck_y, -6325.0)
    lb = scene.to_local(6079.6, deck_y, -6302.0)
    lc = scene.to_local(6079.6, deck_y + 1.15, -6302.0)
    ld = scene.to_local(6079.6, deck_y + 1.15, -6325.0)
    scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "BusShelterGlassDE")
    # Chillier 0.18m steel mullions + 0.18m top/bottom rails + mid-bay dividers
    for pz in (-6324.8, -6319.0, -6313.2, -6307.4, -6302.2):
        add_world_box(scene, 6079.48, deck_y, pz - 0.09, 6079.72, deck_y + 1.26, pz + 0.09, "GalvSteelDE")
    add_world_box(scene, 6079.40, deck_y + 1.10, -6325.05, 6079.74, deck_y + 1.28, -6302.0, "GalvSteelDE")
    add_world_box(scene, 6079.42, deck_y, -6325.05, 6079.74, deck_y + 0.14, -6302.0, "GalvSteelDE")
    for k_b in range(4):
        pz_c = -6322.0 + k_b * 5.8
        add_world_box(scene, 6079.46, deck_y + 0.14, pz_c - 0.05, 6079.72, deck_y + 1.10, pz_c + 0.05, "GalvSteelDE")

    # Rooftop terrace pergola over west seating zone (slatted steel shade structure)
    add_rooftop_pergola(scene, 6083.5, 6096.5, -6320.5, -6313.5, deck_y, posts_x=[6084.0, 6090.0, 6096.0], beam_z=None)

    # Rooftop planters with organic shrubs along south/west terrace edge & pergola flank
    add_roof_planter_box(scene, 6088.0, -6303.6, deck_y, 5.2, 1.25, h=0.62, seed=41)
    add_roof_planter_box(scene, 6097.5, -6303.6, deck_y, 5.2, 1.25, h=0.62, seed=42)
    add_roof_planter_box(scene, 6097.5, -6322.0, deck_y, 4.6, 1.35, h=0.66, seed=43)
    add_roof_planter_box(scene, 6088.0, -6311.2, deck_y, 1.30, 4.2, h=0.60, seed=44)
    # Rooftop terrace benches (grounded concrete feet + timber seat/backrests)
    for bx, bz, byaw in [(6088.5, -6316.8, 0.0), (6093.5, -6316.8, 0.0), (6102.0, -6309.2, 90.0)]:
        r_b = math.radians(byaw)
        c_b, s_b = math.cos(r_b), math.sin(r_b)
        for lx in (-0.68, 0.68):
            px = bx + lx * c_b
            pz = bz - lx * s_b
            add_world_box(scene, px - 0.10, deck_y, pz - 0.10, px + 0.10, deck_y + 0.42, pz + 0.10, "KS008PergolaSteelDE")
        add_oriented_bar(scene, bx, deck_y + 0.47, bz, r_b, 1.75, 0.48, 0.08, "block_warm_de")
        # Backrest tilted subtly behind seat
        bx_b = bx - 0.22 * s_b
        bz_b = bz + 0.22 * c_b
        add_oriented_bar(scene, bx_b, deck_y + 0.78, bz_b, r_b, 1.75, 0.08, 0.38, "block_warm_de")
    # Rooftop HVAC / lift machine penthouse box behind east wing
    add_world_box(scene, 6114.0, eave, -6321.5, 6121.0, eave + 1.35, -6314.5, "KS008PlanterFaceDE")
    add_world_box(scene, 6115.2, eave + 1.35, -6320.3, 6119.8, eave + 1.72, -6315.7, "plaster_grey_de")
    # Red GRIMMWELT monolith sign on roof SE corner (grounded on parapet)
    add_world_box(scene, 6127.5, eave, -6306.0, 6131.8, eave + 3.2, -6303.2, "KS008RedSignDE")
    # Sign text fascia on the red monolith using mapkit shop sign texture
    sign_key = scene.mat_bank.make_shop_sign_tex("GRIMMWELT", bg_rgb=(168, 22, 20), fg_rgb=(248, 246, 240))
    q0 = scene.to_local(6131.85, eave + 0.75, -6305.8)
    q1 = scene.to_local(6131.85, eave + 0.75, -6303.4)
    q2 = scene.to_local(6131.85, eave + 2.45, -6303.4)
    q3 = scene.to_local(6131.85, eave + 2.45, -6305.8)
    idxs = [scene.mesh.add_vert(*p) for p in (q0, q1, q2, q3)]
    scene.mesh.add_face(idxs, sign_key, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

    # Grand warm Muschelkalk limestone public stair & terraced forecourt (Cycle 5 rebuild)
    # South of Grimmwelt: terrain slopes from ~184.4 (z=-6294) down to ~179.7 (z=-6278).
    # Completed clean continuous Muschelkalk cheek walls, wide tiered stone landings, sculpted
    # basalt planters, museum benches, bike racks, bins and bold tall red GRIMMWELT totem.
    step_tread = 1.0
    n_steps = 16
    g_top = scene.ground_y(6105.0, -6294.0) + 0.05
    for st in range(n_steps):
        z0 = -6294.0 + st * step_tread
        z1 = z0 + step_tread
        y_terr = scene.ground_y(6105.0, 0.5 * (z0 + z1))
        y_top_s = max(g_top - st * 0.275, y_terr + 0.16)
        add_world_box(scene, 6096.2, y_top_s - 0.62, z0, 6113.8, y_top_s, z1, "KS008MuschelkalkDE")
        # Crisp pale Muschelkalk light step nosing lip
        add_world_box(scene, 6096.0, y_top_s - 0.05, z1 - 0.16, 6114.0, y_top_s + 0.025, z1 + 0.02,
                      "KS008MuschelkalkCapDE")
    # Continuous clean warm weathered Muschelkalk cheek walls with sloped pale cap coping
    # (replaces chunky dark-grey blocky side steps bordering the grand GRIMMWELT staircase)
    for sx_c in (6095.6, 6114.4):
        for st in range(n_steps):
            z0 = -6294.0 + st * step_tread
            z1 = z0 + step_tread
            y_terr_c = scene.ground_y(sx_c, 0.5 * (z0 + z1))
            y_top_s = max(g_top - st * 0.275, y_terr_c + 0.16)
            add_world_box(scene, sx_c - 0.40, min(y_terr_c, y_top_s) - 1.15, z0,
                          sx_c + 0.40, y_top_s + 0.36, z1, "KS008MuschelkalkDE")
            # Continuous pale Muschelkalk cap segment + vertical joint shadow course
            add_world_box(scene, sx_c - 0.47, y_top_s + 0.36, z0 - 0.015,
                          sx_c + 0.47, y_top_s + 0.49, z1 + 0.015, "KS008MuschelkalkCapDE")
        # Short stone cheek plinth returns flush into upper forecourt level
        add_world_box(scene, sx_c - 0.40, g_top - 0.95, -6294.6, sx_c + 0.40, g_top + 0.46, -6293.7,
                      "KS008MuschelkalkDE")
        add_world_box(scene, sx_c - 0.47, g_top + 0.46, -6294.7, sx_c + 0.47, g_top + 0.59, -6293.6,
                      "KS008MuschelkalkCapDE")
    # Wide flanking warm Muschelkalk terraced museum landings beside grand stair (3 clean step tiers/side)
    # West x[6082.5..6095.2], East x[6114.8..6127.5] stepping gently down the slope with flat stone terraces
    for side_nm, xa, xb in (("W", 6082.5, 6095.2), ("E", 6114.8, 6127.5)):
        for ti, (ta, tb) in enumerate(((-6294.6, -6291.0), (-6291.0, -6287.4), (-6287.4, -6283.8), (-6283.8, -6280.2))):
            tvals = [scene.ground_y(x, z) for x in (xa, 0.5 * (xa + xb), xb) for z in (ta, 0.5 * (ta + tb), tb)]
            y_t = max(g_top - 0.55 - ti * 0.62, max(tvals) + 0.16)
            y_bot_t = min(y_t - 0.65, min(tvals) - 0.70)
            add_world_box(scene, xa, y_bot_t, ta, xb, y_t, tb, "KS008MuschelkalkDE")
            # Pale full-width stone landing slab / bench-seat cap
            add_world_box(scene, xa - 0.06, y_t, ta + 0.04, xb + 0.06, y_t + 0.11, tb - 0.04, "KS008MuschelkalkCapDE")
            # At upper first tier, add a clean 0.42m sculpted Muschelkalk seating bench block along outer flank
            if ti == 0:
                add_world_box(scene, xa + 0.35, y_t + 0.11, ta + 0.35, xb - 0.35, y_t + 0.54, ta + 1.05, "KS008MuschelkalkCapDE")
        # Clean outer low terrain-retaining Muschelkalk wall edging the flank terraces
        add_retaining_wall(scene, [(xa if side_nm == "W" else xb, -6293.8), (xa if side_nm == "W" else xb, -6281.2)],
                           thickness=0.45, height_above=0.38, mat="KS008MuschelkalkDE", cap_mat="KS008MuschelkalkCapDE", pad=0.8)
        # Cycle 6: ashlar belt courses + recessed horizontal shadow joints + basalt plinth band on outer
        # flank retaining faces so E/W stepped terraces show warm coursed Muschelkalk rather than monolith slabs.
        x_out = xa if side_nm == "W" else xb
        x_in = x_out + (-0.045 if side_nm == "W" else 0.045)
        for ti, (ta, tb) in enumerate(((-6294.6, -6291.0), (-6291.0, -6287.4), (-6287.4, -6283.8), (-6283.8, -6280.2))):
            tvals = [scene.ground_y(x, z) for x in (xa, 0.5 * (xa + xb), xb) for z in (ta, 0.5 * (ta + tb), tb)]
            y_t = max(g_top - 0.55 - ti * 0.62, max(tvals) + 0.16)
            y_bot_t = min(y_t - 0.65, min(tvals) - 0.70)
            # ashlar belt course at mid-height + pale cap string course under floor slab edge
            y_mid = y_bot_t + 0.52 * (y_t - y_bot_t)
            add_world_box(scene, min(x_out, x_in) - (0.04 if side_nm == "W" else 0.0),
                          y_mid - 0.09, ta + 0.05,
                          max(x_out, x_in) + (0.04 if side_nm == "E" else 0.0),
                          y_mid + 0.09, tb - 0.05, "KS008MuschelkalkCapDE")
            add_world_box(scene, min(x_out, x_in) - (0.015 if side_nm == "W" else 0.0),
                          y_bot_t, ta + 0.05,
                          max(x_out, x_in) + (0.015 if side_nm == "E" else 0.0),
                          min(y_bot_t + 0.48, y_t - 0.16), tb - 0.05, "KS008DarkBasaltDE")
            # south-facing exposed riser on each tier gets horizontal ashlar belt courses too
            add_world_box(scene, xa + 0.05, y_t - 0.20, tb - 0.045, xb - 0.05, y_t + 0.10, tb + 0.025, "KS008MuschelkalkCapDE")
            if ti < 3:
                add_world_box(scene, xa + 0.05, y_t - 0.62, tb - 0.04, xb - 0.05, y_t - 0.52, tb + 0.02, "KS008DarkBasaltDE")
    # Cycle 6: stepped planting beds with dark basalt kerbs & organic shrubs flanking the forecourt outer flanks
    # (West x[6077.2..6080.0] and East x[6128.1..6131.1] in three tiered beds; validated 0 asphalt hits).
    rng_fb = random.Random(806)
    for side_b, xa_b, xb_b in (("W", 6077.35, 6080.0), ("E", 6128.15, 6131.0)):
        for bi, (za_b, zb_b) in enumerate(((-6291.9, -6288.5), (-6288.5, -6285.1), (-6285.1, -6281.9))):
            vals_b = [scene.ground_y(x, z) for x in (xa_b, 0.5 * (xa_b + xb_b), xb_b) for z in (za_b, 0.5 * (za_b + zb_b), zb_b)]
            yb_top = max(vals_b) + 0.14
            yb_bot = min(vals_b) - 0.55
            add_world_box(scene, xa_b, yb_bot, za_b, xb_b, yb_top, zb_b, "KS008MuschelkalkDE")
            # dark basalt edging kerb around bed top + pale soil/shrub bed
            add_world_box(scene, xa_b - 0.07, yb_top, za_b - 0.07, xb_b + 0.07, yb_top + 0.10, zb_b + 0.07, "KS008DarkBasaltDE")
            add_world_box(scene, xa_b + 0.12, yb_top + 0.08, za_b + 0.14, xb_b - 0.12, yb_top + 0.13, zb_b - 0.14, "BaumscheibeSoilDE")
            # dark basalt horizontal band under bed kerb (matches forecourt plinth)
            add_world_box(scene, xa_b - 0.02, yb_bot, zb_b - 0.02, xb_b + 0.02, min(yb_bot + 0.40, yb_top - 0.12), zb_b + 0.06, "KS008DarkBasaltDE")
            # organic shrub tufts (distinct leaf-card clusters)
            for k_s in range(4):
                sx_b = rng_fb.uniform(xa_b + 0.32, xb_b - 0.32)
                sz_b = rng_fb.uniform(za_b + 0.42, zb_b - 0.42)
                sh_b = rng_fb.uniform(0.42, 0.78)
                sw_b = rng_fb.uniform(0.40, 0.62)
                ang_b = rng_fb.uniform(0.0, math.pi)
                dx_, dz_ = math.cos(ang_b), math.sin(ang_b)
                gy_b = yb_top + 0.11
                p0 = (sx_b - dx_ * sw_b * 0.5, gy_b - 0.03, sz_b - dz_ * sw_b * 0.5)
                p1 = (sx_b + dx_ * sw_b * 0.5, gy_b - 0.03, sz_b + dz_ * sw_b * 0.5)
                p2 = (sx_b + dx_ * sw_b * 0.40, gy_b + sh_b, sz_b + dz_ * sw_b * 0.40)
                p3 = (sx_b - dx_ * sw_b * 0.40, gy_b + sh_b, sz_b - dz_ * sw_b * 0.40)
                lpts = [scene.to_local(*pp) for pp in (p0, p1, p2, p3)]
                ids_k = [scene.mesh.add_vert(*pp) for pp in lpts]
                scene.mesh.add_face(ids_k, "BotanicalLeafMaskDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
                ids_k2 = [scene.mesh.add_vert(*pp) for pp in (p1, p0, p3, p2)]
                scene.mesh.add_face(ids_k2, "BotanicalLeafMaskDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
            # one native small ornamental tree on the two outer lower beds only (limit tree overlap/budget)
            if bi in (0, 2) and (side_b == "E" or bi == 2):
                tx_b = 0.5 * (xa_b + xb_b)
                tz_b = 0.5 * (za_b + zb_b)
                if not _asphalt_near(scene, tx_b, tz_b, pad=1.55):
                    if not any(math.hypot(tx_b - ot["x"], tz_b - ot["z"]) < 6.0 for ot in scene.tree_instances):
                        sp_b = ("birch", "linden", "oak")[(bi + (0 if side_b == "W" else 1)) % 3]
                        te_b = scene.add_tree((tx_b, tz_b), species=sp_b, scale=0.70)
                        te_b["species"] = sp_b
    # Forecourt pale Muschelkalk terraced plaza cells (3 x-bands x 3 z-tiers following live slope)
    # Each cell top derives from max local terrain + lift; bottom anchors below min terrain (no gaps/levitation).
    fc_xbands = ((6080.0, 6096.0), (6096.0, 6114.0), (6114.0, 6128.0))
    fc_zbands = ((-6298.0, -6294.2), (-6294.2, -6291.0), (-6291.0, -6289.4))

    def _fc_samples(xa, xb, za, zb):
        return [scene.ground_y(x, z) for x in (xa, 0.5 * (xa + xb), xb)
                for z in (za, 0.5 * (za + zb), zb)]

    fc_tops = {}
    for xi, (xa, xb) in enumerate(fc_xbands):
        for zi, (za, zb) in enumerate(fc_zbands):
            fvals = _fc_samples(xa, xb, za, zb)
            yt = max(fvals) + 0.07
            y_bot_f = min(yt - 0.85, min(fvals) - 0.75)
            fc_tops[(xi, zi)] = yt
            add_world_box(scene, xa, y_bot_f, za, xb, yt - 0.055, zb, "KS008MuschelkalkDE")
            add_world_box(scene, xa - 0.04, yt - 0.055, za - 0.04, xb + 0.04, yt, zb + 0.04, "KS008MuschelkalkCapDE")
    # Cycle 6: Rich horizontal ashlar banding + dark basalt plinths + recessed shadow joints on every
    # exposed Muschelkalk forecourt / flank terrace face so shaded retaining walls read as coursed stone
    # masonry rather than flat monolith slabs.
    def _course_face_bands(xa, zb, xb, y_bot, y_top, n_bands=3, course_h=0.36):
        # Horizontal pale cap + slightly projecting pale ashlar string course + dark recessed shadow band
        # applied on the south-facing exposed face z = zb (and east/west outer faces handled by caller).
        rise = max(0.2, y_top - y_bot)
        nb = max(1, int(min(n_bands, round(rise / course_h))))
        for bi in range(nb):
            yb_i = y_bot + rise * bi / float(nb)
            yt_i = y_bot + rise * (bi + 1) / float(nb)
            if bi == nb - 1:
                continue
            # projecting pale ashlar belt course every band boundary (alternating tone)
            add_world_box(scene, xa - 0.015, yt_i - 0.085, zb - 0.055, xb + 0.015, yt_i + 0.085, zb + 0.05,
                          "KS008MuschelkalkCapDE" if bi % 2 == 0 else "KS008LimestoneTrimDE")
        # dark recessed base plinth band just above terrain so the bottom 0.42m reads grounded & shadowed
        add_world_box(scene, xa - 0.02, y_bot, zb - 0.04, xb + 0.02, min(y_bot + 0.46, y_top - 0.15), zb + 0.05, "KS008DarkBasaltDE")
        # vertical ashlar joint blocks (proud slim piers) for horizontal masonry rhythm
        n_j = max(1, min(3, int(round((xb - xa) / 5.6))))
        for jk in range(1, n_j):
            xj = xa + (xb - xa) * jk / float(n_j)
            add_world_box(scene, xj - 0.045, y_bot + 0.10, zb - 0.045, xj + 0.045, y_top - 0.05, zb + 0.04, "KS008MuschelkalkCapDE")

    for xi, (xa, xb) in enumerate(fc_xbands):
        for zi, (za, zb) in enumerate(fc_zbands):
            fvals = _fc_samples(xa, xb, za, zb)
            yt = fc_tops[(xi, zi)]
            yb_c = min(fvals) - 0.20
            _course_face_bands(xa, zb, xb, yb_c, yt, n_bands=2)
    # Dark basalt feature paving strips flanking the grand stair arrival (on middle x-band terraces)
    for xi_d, sxa, sxb in ((0, 6094.8, 6095.8), (2, 6114.2, 6115.2)):
        for zi_d, (za, zb) in enumerate(fc_zbands):
            ytd = fc_tops[(xi_d, zi_d)]
            add_world_box(scene, sxa, ytd - 0.03, za + 0.12, sxb, ytd + 0.025, zb - 0.12, "KS008DarkBasaltDE")
    # Glass balustrade panels flanking the upper stair terrace (grounded on cheek walls/terrace)
    for b_x, b_z0, b_z1 in ((6096.0, -6294.0, -6287.0), (6114.0, -6294.0, -6287.0)):
        y_rail_base = g_top + 0.45
        for k in range(4):
            zz = b_z0 + 0.25 + k * 1.6
            add_world_box(scene, b_x - 0.04, y_rail_base - 0.50, zz - 0.04, b_x + 0.04, y_rail_base + 0.92, zz + 0.04, "GalvSteelDE")
        la = scene.to_local(b_x, y_rail_base + 0.08, b_z0)
        lb = scene.to_local(b_x, y_rail_base + 0.08, b_z1)
        lc = scene.to_local(b_x, y_rail_base + 0.86, b_z1)
        ld = scene.to_local(b_x, y_rail_base + 0.86, b_z0)
        scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "BusShelterGlassDE")
    # Cycle 6: continuous sloped galvanized steel stair handrails (top + mid rail) linking all posts
    def _stair_surface_y(zq):
        # matches stair step top profile along zq (north-south stair axis)
        if zq < -6294.0:
            return g_top
        if zq > -6294.0 + n_steps * step_tread:
            return max(g_top - (n_steps - 1) * 0.275, scene.ground_y(6105.0, zq) + 0.16)
        stq = int((zq + 6294.0) / step_tread)
        zc = -6294.0 + (stq + 0.5) * step_tread
        return max(g_top - stq * 0.275, scene.ground_y(6105.0, zc) + 0.16)
    for rx in (6100.5, 6109.5):
        # discrete galvanized posts every 2 steps, grounded 0.40m into step bodies
        for st in range(0, n_steps, 2):
            z_m = -6294.0 + st * step_tread + 0.5
            y_s = max(g_top - st * 0.275, scene.ground_y(6105.0, z_m) + 0.16)
            add_world_box(scene, rx - 0.038, y_s - 0.40, z_m - 0.038, rx + 0.038, y_s + 1.00, z_m + 0.038, "GalvSteelDE")
        # continuous top handrail & mid safety rail spanning top forecourt lip to bottom stair landing
        z_a, z_b = -6295.10, -6277.55
        y_a = _stair_surface_y(z_a) + 1.02
        y_b = _stair_surface_y(z_b) + 1.02
        add_sloped_bar(scene, (rx, y_a, z_a), (rx, y_b, z_b), 0.085, 0.075, "GalvSteelDE")
        add_sloped_bar(scene, (rx, y_a - 0.36, z_a), (rx, y_b - 0.36, z_b), 0.048, 0.048, "GalvSteelDE")
        # short level top/bottom return bends anchored into the Muschelkalk terraces
        add_sloped_bar(scene, (rx, y_a + 0.01, z_a), (rx, y_a + 0.01, z_a - 0.70), 0.085, 0.075, "GalvSteelDE")
        add_sloped_bar(scene, (rx, y_b + 0.01, z_b), (rx, y_b + 0.01, z_b + 0.72), 0.085, 0.075, "GalvSteelDE")
        # Cycle 7: grounded galvanized end posts + dark basalt curb anchor blocks pinning the
        # bottom and top return bends into the stair/forecourt paving (no floating rail ends).
        for ze, ye in ((z_a - 0.72, y_a), (z_b + 0.72, y_b)):
            gy_e = scene.ground_y(rx, ze)
            add_world_box(scene, rx - 0.045, min(gy_e - 0.35, ye - 1.35), ze - 0.045,
                          rx + 0.045, ye + 0.03, ze + 0.045, "GalvSteelDE")
            # dark basalt anchor curb block visible at ground level
            add_world_box(scene, rx - 0.17, gy_e - 0.28, ze - 0.19,
                          rx + 0.17, gy_e + 0.20, ze + 0.19, "KS008DarkBasaltDE")
            add_world_box(scene, rx - 0.20, gy_e + 0.20, ze - 0.22,
                          rx + 0.20, gy_e + 0.27, ze + 0.22, "KS008MuschelkalkCapDE")
        # bottom landing threshold: low pale Muschelkalk landing block beneath each rail end
        # (terrain-conformed per rail so no edge floats or buries the rail post)
        gy_land_i = max(scene.ground_y(rx, -6277.0), scene.ground_y(rx, -6276.6))
        add_world_box(scene, rx - 0.42, gy_land_i - 0.40, -6277.15, rx + 0.42, gy_land_i + 0.10, -6276.45, "KS008MuschelkalkDE")
        add_world_box(scene, rx - 0.45, gy_land_i + 0.10, -6277.18, rx + 0.45, gy_land_i + 0.17, -6276.42, "KS008MuschelkalkCapDE")
    # --- Bold tall red GRIMMWELT entrance monolith / totem (highly readable from west & south approaches) ---
    t_x0, t_x1, t_z0, t_z1 = 6080.6, 6084.2, -6293.35, -6292.05
    t_base = fc_tops[(0, 1)] - 0.06      # grounded into upper west forecourt terrace cap (~184.30)
    t_y1 = t_base + 4.45
    add_world_box(scene, t_x0, t_base, t_z0, t_x1, t_y1, t_z1, "KS008RedSignDE")
    # Dark anthracite base plinth + steel footing collar
    add_world_box(scene, t_x0 - 0.08, t_base - 0.05, t_z0 - 0.08, t_x1 + 0.08, t_base + 0.50, t_z1 + 0.08, "KS008BinAnthraciteDE")
    # Pale limestone framing cap / edge strip
    add_world_box(scene, t_x0 - 0.05, t_y1, t_z0 - 0.05, t_x1 + 0.05, t_y1 + 0.12, t_z1 + 0.05, "KS008LimestoneTrimDE")
    # Cycle 7: purpose-made high-contrast totem sign textures:
    #  - narrow faces (west/east, 1.30m wide) get a 256x128 stacked two-line GRIMM / WELT panel 1cm proud
    #  - broad faces (south/north, 3.6m wide) get a crisp 512x128 single-line GRIMMWELT panel 1cm proud
    def _totem_custom_tex(key_tag, size, lines, bg_rgb, fg_rgb, line_sizes):
        from PIL import Image as _PILIm, ImageDraw as _PILDr, ImageFont as _PILFont
        key = "ShopSign_totem_" + key_tag
        path = os.path.join(scene.mat_bank.cache_dir, f"mk_{key}.jpg")
        os.makedirs(scene.mat_bank.cache_dir, exist_ok=True)
        scene.mat_bank._proc_files[key] = path
        W, H = size
        im = _PILIm.new("RGB", (W, H), bg_rgb)
        dr = _PILDr.Draw(im)
        # crisp inner border + thin pale horizontal divider between stacked lines
        dr.rectangle([5, 5, W - 6, H - 6], outline=fg_rgb, width=3)
        if len(lines) > 1:
            mid_y = H // 2
            dr.line([(22, mid_y), (W - 22, mid_y)], fill=fg_rgb, width=3)
        for li, (txt, fsz) in enumerate(zip(lines, line_sizes)):
            # auto-fit bold font to the panel width (never clip/overflow at panel edges)
            fsz_cur = int(fsz)
            fnt = _atlas_font(fsz_cur)
            bb = dr.textbbox((0, 0), txt, font=fnt)
            max_w = W - (36 if len(lines) > 1 else 44)
            while (bb[2] - bb[0]) > max_w and fsz_cur > 12:
                fsz_cur -= 2
                fnt = _atlas_font(fsz_cur)
                bb = dr.textbbox((0, 0), txt, font=fnt)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            tx = (W - tw) // 2 - bb[0]
            if len(lines) == 1:
                ty = (H - th) // 2 - bb[1]
            else:
                cy = int(H * (0.27 if li == 0 else 0.75))
                ty = cy - th // 2 - bb[1]
            dr.text((tx, ty), txt, font=fnt, fill=fg_rgb)
        im.save(path, format="JPEG", quality=92, optimize=True, progressive=False, subsampling=0)
        with open(path, "rb") as _bf:
            assert b"\xff\xc2" not in _bf.read(), f"Progressive SOF2 detected in {path}"
        return key

    _red_bg = (176, 18, 16)
    _white_fg = (255, 253, 248)
    totem_narrow_tex = _totem_custom_tex("narrow_256x128", (256, 128), ["GRIMM", "WELT"], _red_bg, _white_fg, [58, 58])
    totem_wide_tex = _totem_custom_tex("wide_512x128", (512, 128), ["GRIMMWELT"], _red_bg, _white_fg, [66])

    def _totem_tex_quad(p0, p1, p2, p3, mat_key):
        q = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
        ids = [scene.mesh.add_vert(*p) for p in q]
        scene.mesh.add_face(ids, mat_key, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

    # 1 cm proud sign panels. West (x0) & East (x1) narrow 1.30m faces -> stacked GRIMM/WELT 256x128.
    # Cycle 7 UV/winding fix: viewed from outside, west face has south (z0) on the left and north (z1) on the
    # right; east face has north (z1) on the left and south (z0) on the right -> assign u=0 at left edge so
    # the lettering reads left-to-right on every face (no horizontal mirroring).
    _totem_tex_quad((t_x0 - 0.010, t_base + 2.58, t_z0 + 0.03), (t_x0 - 0.010, t_base + 2.58, t_z1 - 0.03),
                    (t_x0 - 0.010, t_base + 4.20, t_z1 - 0.03), (t_x0 - 0.010, t_base + 4.20, t_z0 + 0.03), totem_narrow_tex)
    _totem_tex_quad((t_x1 + 0.010, t_base + 2.58, t_z1 - 0.03), (t_x1 + 0.010, t_base + 2.58, t_z0 + 0.03),
                    (t_x1 + 0.010, t_base + 4.20, t_z0 + 0.03), (t_x1 + 0.010, t_base + 4.20, t_z1 - 0.03), totem_narrow_tex)
    # Forecourt-facing (z1) & rear (z0) broad 3.6m faces -> wide single-line GRIMMWELT 512x128, 1 cm proud
    _totem_tex_quad((t_x0 + 0.04, t_base + 2.82, t_z1 + 0.010), (t_x1 - 0.04, t_base + 2.82, t_z1 + 0.010),
                    (t_x1 - 0.04, t_base + 3.88, t_z1 + 0.010), (t_x0 + 0.04, t_base + 3.88, t_z1 + 0.010), totem_wide_tex)
    _totem_tex_quad((t_x1 - 0.04, t_base + 2.82, t_z0 - 0.010), (t_x0 + 0.04, t_base + 2.82, t_z0 - 0.010),
                    (t_x0 + 0.04, t_base + 3.88, t_z0 - 0.010), (t_x1 - 0.04, t_base + 3.88, t_z0 - 0.010), totem_wide_tex)

    # Cycle 8: small high-contrast side entrance icon stripe (MUSEUM + chevron arrow) 1 cm proud
    # between the GRIMM/WELT panel and the dark basalt visitor band on narrow west & east faces.
    def _totem_icon_tex(key_tag, W, H, text, bg_rgb, fg_rgb):
        key = "ShopSign_totem_" + key_tag
        path = os.path.join(scene.mat_bank.cache_dir, f"mk_{key}.jpg")
        os.makedirs(scene.mat_bank.cache_dir, exist_ok=True)
        scene.mat_bank._proc_files[key] = path
        im_i = Image.new("RGB", (W, H), bg_rgb)
        dr_i = ImageDraw.Draw(im_i)
        dr_i.rectangle([3, 3, W - 4, H - 4], outline=fg_rgb, width=2)
        fsz_i = 40
        fnt_i = _atlas_font(fsz_i)
        bb_i = dr_i.textbbox((0, 0), text, font=fnt_i)
        while (bb_i[2] - bb_i[0]) > (W - 104) and fsz_i > 16:
            fsz_i -= 2
            fnt_i = _atlas_font(fsz_i)
            bb_i = dr_i.textbbox((0, 0), text, font=fnt_i)
        tw_i, th_i = bb_i[2] - bb_i[0], bb_i[3] - bb_i[1]
        dr_i.text((16 - bb_i[0], (H - th_i) // 2 - bb_i[1]), text, font=fnt_i, fill=fg_rgb)
        # bold right-pointing chevron arrow (shaft + triangle head) at right edge
        ay_i = H // 2
        ax0_i, ax1_i = W - 62, W - 14
        dr_i.rectangle([ax0_i - 20, ay_i - 4, ax0_i + 2, ay_i + 4], fill=fg_rgb)
        dr_i.polygon([(ax0_i, ay_i - 17), (ax1_i, ay_i), (ax0_i, ay_i + 17)], fill=fg_rgb)
        im_i.save(path, format="JPEG", quality=92, optimize=True, progressive=False, subsampling=0)
        with open(path, "rb") as _bf:
            assert b"\xff\xc2" not in _bf.read(), f"Progressive SOF2 detected in {path}"
        return key

    totem_icon_tex = _totem_icon_tex("entrance_256x64", 256, 64, "MUSEUM", (24, 24, 28), (255, 253, 248))
    # 0.50 m tall stripe (Cycle 9) for crisp mid-distance readability, 1 cm proud
    _totem_tex_quad((t_x0 - 0.010, t_base + 2.00, t_z0 + 0.035), (t_x0 - 0.010, t_base + 2.00, t_z1 - 0.035),
                    (t_x0 - 0.010, t_base + 2.50, t_z1 - 0.035), (t_x0 - 0.010, t_base + 2.50, t_z0 + 0.035), totem_icon_tex)
    _totem_tex_quad((t_x1 + 0.010, t_base + 2.00, t_z1 - 0.035), (t_x1 + 0.010, t_base + 2.00, t_z0 + 0.035),
                    (t_x1 + 0.010, t_base + 2.50, t_z0 + 0.035), (t_x1 + 0.010, t_base + 2.50, t_z1 - 0.035), totem_icon_tex)
    # lower secondary GRIMMWELT KASSEL visitor fascia band at eye level on west & south faces
    def _totem_band(p0, p1, p2, p3, mat):
        q = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
        ids = [scene.mesh.add_vert(*p) for p in q]
        scene.mesh.add_face(ids, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    _totem_band((t_x0 - 0.010, t_base + 1.05, t_z1 - 0.06), (t_x0 - 0.010, t_base + 1.05, t_z0 + 0.06),
                (t_x0 - 0.010, t_base + 1.62, t_z0 + 0.06), (t_x0 - 0.010, t_base + 1.62, t_z1 - 0.06), "KS008DarkBasaltDE")
    _totem_band((t_x0 + 0.06, t_base + 1.05, t_z1 + 0.010), (t_x1 - 0.06, t_base + 1.05, t_z1 + 0.010),
                (t_x1 - 0.06, t_base + 1.62, t_z1 + 0.010), (t_x0 + 0.06, t_base + 1.62, t_z1 + 0.010), "KS008DarkBasaltDE")
    # --- Forecourt street furniture: basalt planters, modern museum benches, bike racks & bins ---
    # Low dark basalt cubic planters with pale limestone rims, soil bed and organic shrub tufts
    for pi, (xi_p, zi_p, px, pz, hp) in enumerate([
        (0, 1, 6091.8, -6293.55, 0.44),
        (2, 1, 6123.6, -6293.55, 0.48),
    ]):
        ytp = fc_tops[(xi_p, zi_p)]
        pz0, pz1 = pz - 0.42, pz + 0.42
        add_world_box(scene, px - 0.74, ytp - 0.25, pz0, px + 0.74, ytp + hp, pz1, "KS008DarkBasaltDE")
        add_world_box(scene, px - 0.80, ytp + hp, pz0 - 0.06, px + 0.80, ytp + hp + 0.11, pz1 + 0.06, "KS008LimestoneTrimDE")
        add_world_box(scene, px - 0.61, ytp + hp + 0.03, pz0 + 0.12, px + 0.61, ytp + hp + 0.10, pz1 - 0.12, "BaumscheibeSoilDE")
        rngp = random.Random(160 + pi)
        for k_t in range(7):
            tx = px + rngp.uniform(-0.50, 0.50)
            tz = pz + rngp.uniform(-0.20, 0.20)
            sh = rngp.uniform(0.34, 0.56)
            sw = rngp.uniform(0.30, 0.46)
            ang = rngp.uniform(0.0, math.pi)
            dx_, dz_ = math.cos(ang), math.sin(ang)
            gy_t = ytp + hp + 0.08
            p0 = (tx - dx_ * sw * 0.5, gy_t - 0.04, tz - dz_ * sw * 0.5)
            p1 = (tx + dx_ * sw * 0.5, gy_t - 0.04, tz + dz_ * sw * 0.5)
            p2 = (tx + dx_ * sw * 0.42, gy_t + sh, tz + dz_ * sw * 0.42)
            p3 = (tx - dx_ * sw * 0.42, gy_t + sh, tz - dz_ * sw * 0.42)
            lpts = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
            ids = [scene.mesh.add_vert(*p) for p in lpts]
            scene.mesh.add_face(ids, "BotanicalLeafMaskDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
            ids2 = [scene.mesh.add_vert(*p) for p in (p1, p0, p3, p2)]
            scene.mesh.add_face(ids2, "BotanicalLeafMaskDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    # Modern museum benches (warm timber seat + backrest, anthracite steel frame, bolted feet) on terraces
    for bx, bz, byaw, b_y in [(6087.6, -6295.55, 0.0, fc_tops[(0, 0)] + 0.01),
                              (6120.2, -6293.40, 0.0, fc_tops[(2, 1)] + 0.01)]:
        r_b = math.radians(byaw)
        c_b, s_b = math.cos(r_b), math.sin(r_b)
        gyb = b_y
        for lx in (-0.72, 0.72):
            for lz in (-0.20, 0.20):
                px = bx + lx * c_b - lz * s_b
                pz = bz + lx * s_b + lz * c_b
                add_world_box(scene, px - 0.055, gyb - 0.02, pz - 0.055, px + 0.055, gyb + 0.43, pz + 0.055, "KS008BinAnthraciteDE")
        add_oriented_bar(scene, bx, gyb + 0.47, bz, r_b, 1.90, 0.54, 0.09, "block_warm_de")
        add_oriented_bar(scene, bx - 0.24 * s_b, gyb + 0.78, bz + 0.24 * c_b, r_b, 1.90, 0.085, 0.34, "block_warm_de")
        add_oriented_bar(scene, bx - 0.27 * s_b, gyb + 0.58, bz + 0.27 * c_b, r_b, 1.90, 0.05, 0.05, "KS008BinAnthraciteDE")
    # Modern galvanized steel bike racks (parallel x-aligned hoop bays, 2.1m wide x 0.62m deep)
    # repositioned clear of the enlarged red totem on the west terrace (x 6086..6088.1)
    for rx, rz, r_y in [(6087.0, -6293.15, fc_tops[(0, 1)] + 0.01),
                        (6116.1, -6293.25, fc_tops[(2, 1)] + 0.01)]:
        gyr = r_y
        for z_off in (-0.28, 0.28):
            hz = rz + z_off
            # two upright hoop posts per row
            for lx in (-1.02, 1.02):
                add_world_box(scene, rx + lx - 0.042, gyr - 0.04, hz - 0.042,
                              rx + lx + 0.042, gyr + 0.86, hz + 0.042, "GalvSteelDE")
            # top hoop rail + lower stability rail along x
            add_oriented_bar(scene, rx, gyr + 0.83, hz, 0.0, 2.12, 0.075, 0.075, "GalvSteelDE")
            add_oriented_bar(scene, rx, gyr + 0.44, hz, 0.0, 2.04, 0.055, 0.055, "GalvSteelDE")
        # center slot dividers linking the two parallel hoops
        for lx in (-0.34, 0.34):
            add_oriented_bar(scene, rx + lx, gyr + 0.83, rz, math.pi * 0.5, 0.60, 0.055, 0.055, "GalvSteelDE")
            add_world_box(scene, rx + lx - 0.032, gyr - 0.03, rz - 0.032,
                          rx + lx + 0.032, gyr + 0.83, rz + 0.032, "GalvSteelDE")
        # two dark basalt ground anchor pads pinning each rack to the terrace slabs
        for lx in (-1.02, 1.02):
            add_world_box(scene, rx + lx - 0.12, gyr - 0.04, rz - 0.40,
                          rx + lx + 0.12, gyr + 0.035, rz + 0.40, "KS008DarkBasaltDE")
    # Municipal anthracite/steel litter bins on terraces
    for xi_b, zi_b, bx, bz in [(0, 2, 6088.2, -6290.15), (2, 1, 6126.0, -6292.35)]:
        gyb = fc_tops[(xi_b, zi_b)] + 0.005
        add_world_box(scene, bx - 0.20, gyb - 0.02, bz - 0.20, bx + 0.20, gyb + 0.82, bz + 0.20, "KS008BinAnthraciteDE")
        add_world_box(scene, bx - 0.23, gyb + 0.82, bz - 0.23, bx + 0.23, gyb + 0.90, bz + 0.23, "GalvSteelDE")
    # Low dark basalt guide bollards along south open forecourt edge (on terrain just south of terraces)
    for bx, bz in [(6081.4, -6288.9), (6087.2, -6288.9), (6116.0, -6288.9), (6126.4, -6289.0)]:
        if not _asphalt_near(scene, bx, bz, pad=0.65):
            bgy = scene.ground_y(bx, bz)
            add_world_box(scene, bx - 0.07, bgy - 0.25, bz - 0.07, bx + 0.07, bgy + 0.86, bz + 0.07, "KS008DarkBasaltDE")
            add_world_box(scene, bx - 0.09, bgy + 0.78, bz - 0.09, bx + 0.09, bgy + 0.86, bz + 0.09, "KS008LimestoneTrimDE")
    return bld


# ==============================================================================
# HERO 2: Museum fuer Sepulkralkultur + Sculpture Garden (Strip 4)
# ==============================================================================

def build_sepulkral_hero(scene):
    """Museum fuer Sepulkralkultur: two joined hipped-slate museum wings + sculpture garden."""
    # West wing (~27 x 21m) and East wing (~26 x 25m), both verified clear of asphalt
    west_poly = [(5988.9, -6325.0), (6017.0, -6324.5), (6016.0, -6302.2), (5989.1, -6303.1)]
    east_poly = [(6017.0, -6324.5), (6043.2, -6324.5), (6042.1, -6298.3), (6016.0, -6302.2)]
    # Note: give both wings the same wall/roof style; 16.6m max height
    bld_w = scene.add_building(
        footprint_xz=ensure_ccw(west_poly), floors=4, floor_h=3.35,
        roof="hip", roof_mat="roof_slate_de", wall_mat="plaster_warm_de",
        plinth_h=0.85, mask=False, collider=True, name="ks008_sepulkral_west",
    )
    bld_e = scene.add_building(
        footprint_xz=ensure_ccw(east_poly), floors=4, floor_h=3.55,
        roof="hip", roof_mat="roof_slate_de", wall_mat="plaster_warm_de",
        plinth_h=0.85, mask=False, collider=True, name="ks008_sepulkral_east",
    )
    for bld, nb_side in ((bld_w, 5), (bld_e, 5)):
        n_edges = len(bld.footprint)
        for ei in range(n_edges):
            fr = bld.faces[str(ei)]
            L = fr["L"]
            if L < 4.0:
                continue
            nb = max(2, min(nb_side, int(round(L / 4.8))))
            usable = max(1.0, L - 1.6)
            bay_w = usable / nb
            for fl in range(bld.floors):
                fl_y0 = bld.plinth_top_y + fl * bld.floor_h
                wy0 = fl_y0 + 0.82
                wh = min(1.75, bld.floor_h - 1.05)
                for b in range(nb):
                    uc = 0.8 + bay_w * (b + 0.5)
                    emit_fast_window(scene, fr, uc, wy0, min(1.55, bay_w * 0.48), wh,
                                     "WhiteFrameDE", "plaster_warm_de",
                                     style="casement", y_ground_base=bld.y_base + 0.15)
    # South entry portal on west wing (facing sculpture garden)
    fr_s = bld_w.faces["3"] if abs(bld_w.faces["3"]["nz"]) > 0.7 and bld_w.faces["3"]["nz"] > 0 else max(
        [bld_w.faces[str(i)] for i in range(len(bld_w.footprint))], key=lambda f: f["nz"] * f["L"])
    try:
        # place entry canopy & dark glazed door on south-facing longest edge of west wing
        s_e = max(range(len(bld_w.footprint)), key=lambda i: bld_w.faces[str(i)]["nz"] * bld_w.faces[str(i)]["L"])
        bld_w.add_entry_door(str(s_e), center_u=bld_w.faces[str(s_e)]["L"] * 0.52,
                             width=1.85, height=2.55, frame_mat="DarkMetalFrameDE",
                             door_mat="DarkMetalFrameDE", with_canopy=True)
    except Exception:
        pass
    # Museum roof lantern / skylight on east wing
    add_world_box(scene, 6022.0, bld_e.eave_y + bld_e.roof_h * 0.55, -6316.5,
                  6034.0, bld_e.eave_y + bld_e.roof_h * 0.55 + 1.05, -6310.5, "THA7WindowAtlasDE")

    # Low modern entrance annex pavilion south of west wing (LoD2 xd8S around 6001.7,-6295.8)
    # Keep strictly off asphalt: box x[5996.2, 6007.6] z[-6302.2, -6292.6] — separated from asphalt
    annex_poly = [(5996.3, -6302.0), (6007.4, -6302.0), (6007.4, -6292.8), (5996.3, -6292.8)]
    try:
        bld_a = scene.add_building(
            footprint_xz=ensure_ccw(annex_poly), floors=2, floor_h=3.3,
            roof="flat", roof_mat="concrete_conc", wall_mat="KS008LightLimestoneDE",
            plinth_h=0.6, mask=False, collider=True, name="ks008_sepulkral_annex",
        )
        for ei in range(len(annex_poly)):
            fr = bld_a.faces[str(ei)]
            if fr["L"] >= 5.0:
                emit_fast_window(scene, fr, fr["L"] * 0.5, bld_a.plinth_top_y + 0.8, 2.4, 1.9,
                                 "DarkMetalFrameDE", "KS008LightLimestoneDE", style="casement",
                                 y_ground_base=bld_a.y_base + 0.15)
    except Exception:
        pass

    # Sculpture garden south of Sepulkralmuseum (clear terrace strip z -6293..-6290 + lower lawn z < -6278)
    add_terrain_path(scene, [(5992.0, -6292.0), (6004.0, -6291.2), (6016.0, -6291.0), (6027.0, -6290.5)],
                     width=2.4, mat="KS008GravelPathDE")
    # Memorial stones / sepulchral sculptural plinths (grounded on terrain, verified off asphalt)
    memorial_specs = [
        (5994.0, -6293.0, 1.1, 1.85, 0.52, 0.35),
        (6001.5, -6288.8, 0.90, 1.50, 0.48, 0.90),
        (6008.5, -6290.2, 1.20, 2.15, 0.58, 0.10),
        (6017.0, -6289.2, 0.95, 1.70, 0.50, -0.40),
        (6024.0, -6290.4, 1.35, 0.85, 0.68, 0.25),
        (6006.0, -6276.0, 0.85, 1.65, 0.50, 0.60),
        (6018.0, -6276.5, 1.05, 1.95, 0.52, -0.25),
        (6026.5, -6278.0, 0.90, 1.55, 0.48, 0.40),
    ]
    for mx, mz, w_st, h_st, d_st, yaw_d in memorial_specs:
        if _asphalt_near(scene, mx, mz, pad=0.6):
            continue
        yaw_r = math.radians(yaw_d * 30.0)
        ca, sa = math.cos(yaw_r), math.sin(yaw_r)
        hx = (w_st + 0.35) * 0.5
        hz = (d_st + 0.35) * 0.5
        g_corners = []
        for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz), (0.0, 0.0)):
            cx_c = mx + lx * ca - lz * sa
            cz_c = mz + lx * sa + lz * ca
            g_corners.append(scene.ground_y(cx_c, cz_c))
        gy_min = min(g_corners)
        gy_max = max(g_corners)
        y_plinth_bot = gy_min - 0.55
        y_plinth_top = gy_max + 0.36
        # Grounded plinth spanning lowest to highest corner so zero gap on steep slopes
        add_oriented_bar(scene, mx, 0.5 * (y_plinth_bot + y_plinth_top), mz, yaw_r,
                         w_st + 0.35, d_st + 0.35, y_plinth_top - y_plinth_bot, "concrete_conc")
        # Memorial stele anchored into plinth (bottom overlaps 0.25m into plinth top)
        add_oriented_bar(scene, mx, y_plinth_top - 0.25 + h_st * 0.5, mz, yaw_r,
                         w_st, d_st, h_st + 0.25, "KS008MemorialStoneDE")
        # Carved bronze relief plaque & vertical carved groove accent on stele front
        add_oriented_bar(scene, mx, y_plinth_top + h_st * 0.62, mz + 0.03, yaw_r,
                         w_st * 0.68, d_st + 0.06, h_st * 0.48, "KS008BronzePlaqueDE")
        add_oriented_bar(scene, mx, y_plinth_top + 0.145, mz, yaw_r,
                         w_st + 0.12, d_st + 0.12, 0.10, "KS008LimestoneTrimDE")
    # Low stone boundary wall along sculpture garden upper terrace edge
    add_retaining_wall(scene, [(5993.0, -6294.0), (6003.0, -6293.4), (6014.0, -6292.8), (6024.0, -6292.2)],
                       thickness=0.45, height_above=0.55, mat="stone_wall_de", pad=0.9)
    # Sculpture garden bronze memorial obelisk & granite water basin
    for gx, gz in [(5998.0, -6275.5), (6012.0, -6275.0), (6022.0, -6276.5)]:
        if not _asphalt_near(scene, gx, gz, pad=0.6):
            g_y = scene.ground_y(gx, gz)
            add_world_box(scene, gx - 0.45, g_y - 0.5, gz - 0.45, gx + 0.45, g_y + 0.55, gz + 0.45, "granite_de")
            add_world_box(scene, gx - 0.28, g_y + 0.55, gz - 0.28, gx + 0.28, g_y + 1.45, gz + 0.28, "KS008DarkBasaltDE")
            add_world_box(scene, gx - 0.32, g_y + 1.05, gz - 0.32, gx + 0.32, g_y + 1.25, gz + 0.32, "KS008BronzePlaqueDE")
    # Low hedge along clear garden border (organic alpha-MASK, grounded)
    add_hedge_grounded(scene, [(5992.0, -6293.5), (6004.0, -6293.0), (6016.0, -6292.5), (6025.0, -6292.0)],
                       height=0.95, width=0.78, seed=811)
    # Park benches & bollards for sculpture garden
    for bx, bz, yaw in [(6002.0, -6273.2, 0.0), (6016.0, -6273.5, 0.0)]:
        if not _asphalt_near(scene, bx, bz, pad=1.0):
            try:
                furniture_de.add_german_park_bench(scene, (bx, bz), yaw=float(yaw), add_collider=False)
            except Exception:
                pass
    return bld_e


# ==============================================================================
# HERO 3: Weinberg terraces, walls, paths, Wimmel-Denkmal & hospital wings
# ==============================================================================

def build_weinberg_park(scene):
    """Weinberg & Fuerstengarten hillside: terraced stone retaining walls, park paths,
    Wimmel-Denkmal (Einigungsdenkmal), benches, planters, bollards, native trees."""
    # 1) Stepped historic stone retaining walls along Weinberg plateau terraces
    # Wall 1 (southern upper terrace overlook, z ~ -6378)
    add_retaining_wall(scene, [(6162.0, -6378.0), (6178.0, -6378.0), (6194.0, -6379.0), (6210.0, -6379.0), (6226.0, -6378.0)],
                       thickness=0.68, height_above=1.05, mat="stone_wall_de")
    # Wall 2 (middle terrace retaining wall, z ~ -6337)
    add_retaining_wall(scene, [(6156.0, -6337.0), (6176.0, -6337.5), (6196.0, -6337.0), (6216.0, -6336.5), (6238.0, -6336.0)],
                       thickness=0.64, height_above=0.90, mat="stone_wall_de")
    # Wall 3 (lower terrace wall, z ~ -6290)
    add_retaining_wall(scene, [(6164.0, -6290.0), (6184.0, -6290.5), (6206.0, -6290.0), (6228.0, -6289.5), (6246.0, -6289.0)],
                       thickness=0.62, height_above=0.82, mat="stone_wall_de")
    # Wall 4 (short terrace edge wall east of Grimmwelt terrace, x 6158..6162, z -6322..-6304)
    add_retaining_wall(scene, [(6159.0, -6323.0), (6160.0, -6313.0), (6159.5, -6303.0)],
                       thickness=0.55, height_above=0.78, mat="stone_wall_de")

    # 2) Weinberg park gravel/paver paths linking terraces
    add_terrain_path(scene, [(6200.0, -6396.0), (6200.0, -6370.0), (6200.0, -6340.0), (6200.0, -6312.0), (6200.0, -6298.0)],
                     width=2.3, mat="KS008GravelPathDE")
    add_terrain_path(scene, [(6228.0, -6396.0), (6228.0, -6368.0), (6228.0, -6340.0), (6228.0, -6312.0), (6228.0, -6298.0)],
                     width=2.3, mat="KS008GravelPathDE")
    add_terrain_path(scene, [(6156.0, -6312.0), (6180.0, -6312.5), (6200.0, -6312.0), (6228.0, -6312.0), (6248.0, -6312.0)],
                     width=2.2, mat="KS008GravelPathDE")
    add_terrain_path(scene, [(6178.0, -6322.0), (6178.0, -6340.0), (6240.0, -6340.0)],
                     width=2.0, mat="KS008GravelPathDE")
    # Northern extension paths across upper slope toward Weinberg north terrace
    add_terrain_path(scene, [(6200.0, -6298.0), (6198.0, -6288.0), (6194.0, -6279.0), (6186.0, -6278.0)],
                     width=2.0, mat="KS008GravelPathDE")
    add_terrain_path(scene, [(6228.0, -6298.0), (6224.0, -6284.0), (6206.0, -6275.0), (6186.0, -6278.0)],
                     width=1.9, mat="KS008GravelPathDE")
    # 2b) Weinberg terraced switchback hillside stairs descending north slope (off asphalt)
    add_terrain_stairs(scene, [(6176.0, -6256.0), (6190.0, -6256.0), (6202.0, -6256.0), (6210.0, -6257.5),
                               (6211.0, -6253.0), (6210.0, -6249.5), (6206.0, -6248.0)],
                       width=2.45, step_len=1.15, step_mat="KS008LimestoneTrimDE", cheek_mat="stone_wall_de")
    # Terrace overlook plaza at foot of switchback stairs
    gy_ov = scene.ground_y(6202.0, -6247.0)
    add_world_box(scene, 6194.5, gy_ov - 0.7, -6248.5, 6208.5, gy_ov + 0.14, -6245.5, "granite_de")
    # Stone buttress retaining wall along upper north edge
    add_retaining_wall(scene, [(6174.0, -6246.5), (6188.0, -6245.0), (6204.0, -6244.5)], thickness=0.60, height_above=0.75, mat="stone_wall_de")
    # Overlook furniture: 2 park benches facing north valley view, 2 concrete planters, info signage & litter bin
    for bx, bz, byaw in [(6197.0, -6247.0, 0.0), (6207.0, -6247.2, 0.0)]:
        if not _asphalt_near(scene, bx, bz, pad=1.0):
            try:
                furniture_de.add_german_park_bench(scene, (bx, bz), yaw=float(byaw), add_collider=False)
            except Exception:
                pass
    for pi, (px, pz) in enumerate([(6193.2, -6246.6), (6210.6, -6246.8)]):
        if not _asphalt_near(scene, px, pz, pad=0.9):
            try:
                furniture_de.add_hex_concrete_planter(scene, (px, pz), yaw=25.0 * pi, with_shrub=True, seed=91 + pi, add_collider=False)
            except Exception:
                pass
    # Overlook orientation map board / park info stele ("Aussicht Weinberg / Fuerstengarten")
    ov_sx, ov_sz = 6202.0, -6245.6
    if not _asphalt_near(scene, ov_sx, ov_sz, pad=0.8):
        gy_s = gy_ov + 0.14
        add_world_box(scene, ov_sx - 1.15, gy_s, ov_sz - 0.08, ov_sx - 1.00, gy_s + 1.20, ov_sz + 0.08, "KS008BinAnthraciteDE")
        add_world_box(scene, ov_sx + 1.00, gy_s, ov_sz - 0.08, ov_sx + 1.15, gy_s + 1.20, ov_sz + 0.08, "KS008BinAnthraciteDE")
        add_world_box(scene, ov_sx - 1.25, gy_s + 1.05, ov_sz - 0.09, ov_sx + 1.25, gy_s + 1.78, ov_sz + 0.09, "KS008PergolaSteelDE")
        add_world_box(scene, ov_sx - 1.15, gy_s + 1.13, ov_sz + 0.09, ov_sx + 1.15, gy_s + 1.70, ov_sz + 0.105, "KS008TimetablePaperDE")
        add_world_box(scene, ov_sx - 0.75, gy_s + 1.16, ov_sz + 0.105, ov_sx + 0.75, gy_s + 1.50, ov_sz + 0.115, "KS008AwningGreenDE")
    # Overlook litter bin
    if not _asphalt_near(scene, 6209.4, -6245.6, pad=0.6):
        bgy = gy_ov + 0.14
        add_world_box(scene, 6209.15, bgy, -6245.82, 6209.65, bgy + 0.86, -6245.38, "KS008BinAnthraciteDE")
        add_world_box(scene, 6209.12, bgy + 0.86, -6245.85, 6209.68, bgy + 0.92, -6245.35, "GalvSteelDE")
    # Extended northern switchback spur & terraced stone landing on Weinberg north slope
    # Kept strictly clear of GM_ASPHALT (validated 0 hits with full stair width + cheeks).
    add_terrain_path(scene, [(6194.5, -6245.5), (6182.0, -6246.5), (6168.0, -6245.5), (6156.0, -6244.0)],
                     width=1.8, mat="KS008GravelPathDE")
    add_terrain_stairs(scene, [(6156.0, -6244.0), (6152.0, -6239.0), (6148.0, -6235.0)],
                       width=2.0, step_len=1.15, step_mat="KS008LimestoneTrimDE", cheek_mat="stone_wall_de")
    # Cycle 4: Level two-tier stone lower landing with wrapped steel handrail returns
    add_north_spur_landing(scene, foot_xz=(6148.0, -6235.0), stair_half_w=1.0)
    # Cycle 5: Smooth paved lower-valley park walkway linking the landing (6146.2,-6233.2)
    # westward along the valley floor to the Sepulkral/Weinbergstrasse park approach (off GM_ASPHALT).
    valley_walk = [(6146.2, -6233.2), (6144.0, -6235.0), (6141.5, -6237.8), (6136.0, -6238.4),
                   (6128.0, -6237.8), (6120.0, -6238.2), (6112.0, -6238.6), (6104.0, -6238.2),
                   (6096.0, -6237.8), (6086.0, -6238.4), (6074.0, -6238.0), (6062.0, -6238.5),
                   (6053.0, -6238.4)]
    add_terrain_path(scene, valley_walk, width=2.15, mat="concrete_block_de", pad=1.15)
    # Paved stone step apron connecting the lower landing tier edge cleanly onto the walkway
    add_world_box(scene, 6142.8, 155.86, -6236.9, 6147.6, 156.32, -6235.8, "KS008MuschelkalkDE")
    add_world_box(scene, 6143.0, 156.32, -6236.7, 6147.4, 156.40, -6236.0, "KS008MuschelkalkCapDE")
    # Low dark anthracite/steel valley guide bollards flanking walkway & landing approach
    valley_bollards = [(6146.6, -6235.2), (6143.2, -6232.4), (6139.0, -6239.5), (6131.0, -6239.7),
                       (6123.0, -6239.8), (6115.0, -6240.0), (6106.5, -6239.7), (6096.0, -6239.4),
                       (6085.0, -6239.8), (6075.0, -6239.5)]
    for bx, bz in valley_bollards:
        if not _asphalt_near(scene, bx, bz, pad=0.70):
            try:
                furniture_de.add_stvo_bollard(scene, (bx, bz), yaw=0.0, style="drop_post", add_collider=False)
            except Exception:
                pass
    # Valley park benches & native trees beside the new walkway (all validated >=0.9m off asphalt)
    for bx, bz, byaw in [(6130.0, -6240.8, 180.0), (6110.0, -6241.0, 180.0)]:
        if not _asphalt_near(scene, bx, bz, pad=0.95):
            try:
                furniture_de.add_german_park_bench(scene, (bx, bz), yaw=float(byaw), add_collider=False)
            except Exception:
                pass
    valley_trees_c5 = [
        ("linden", 6168.0, -6238.0, 0.88), ("oak", 6158.0, -6240.0, 0.86),
        ("linden", 6144.0, -6241.8, 0.84), ("birch", 6132.0, -6243.0, 0.86),
        ("oak", 6118.0, -6243.5, 0.88), ("linden", 6104.0, -6243.0, 0.86),
        ("oak", 6090.0, -6243.5, 0.88),
    ]
    for sp, tx, tz, sc_s in valley_trees_c5:
        if _asphalt_near(scene, tx, tz, pad=1.65):
            continue
        if any(math.hypot(tx - ot["x"], tz - ot["z"]) < 6.5 for ot in scene.tree_instances):
            continue
        te = scene.add_tree((tx, tz), species=sp, scale=sc_s)
        te["species"] = sp
    # Cycle 4: Organic scrub & vine-hedge clusters filling sparse east/north Weinberg terraces
    # (all segments pre-validated >=0.95 m clear of GM_ASPHALT and off buildings)
    east_scrub_clusters = [
        ([(6164.0, -6368.0), (6164.0, -6356.0)], 1.05, 0.95, 121),
        ([(6186.0, -6366.0), (6197.5, -6366.0)], 0.95, 0.88, 122),
        ([(6205.5, -6364.0), (6222.0, -6364.0)], 1.15, 1.00, 123),
        ([(6234.0, -6362.0), (6248.0, -6364.0)], 1.05, 0.92, 124),
        ([(6166.0, -6330.0), (6174.0, -6329.5)], 0.90, 0.82, 125),
        ([(6204.0, -6330.0), (6216.0, -6328.5)], 1.05, 0.92, 126),
        ([(6234.0, -6326.0), (6246.0, -6324.0)], 0.95, 0.86, 127),
        ([(6166.0, -6297.0), (6178.0, -6297.0)], 0.90, 0.82, 128),
        ([(6210.0, -6297.5), (6220.0, -6298.0)], 0.95, 0.85, 129),
        ([(6238.0, -6302.0), (6248.0, -6300.0)], 0.90, 0.82, 130),
    ]
    for c_pts, c_h, c_w, c_seed in east_scrub_clusters:
        add_hedge_grounded(scene, c_pts, height=c_h, width=c_w, seed=c_seed, pad=0.92, step=1.42)
    # Extra native trees across Weinberg north slope & east park flank (denser native canopy)
    extra_park_trees = [
        ("linden", 6176.0, -6270.0, 0.90), ("oak", 6188.0, -6268.0, 0.86),
        ("linden", 6200.0, -6268.0, 0.88), ("oak", 6240.0, -6280.0, 0.88),
        ("birch", 6224.0, -6276.0, 0.84), ("linden", 6250.0, -6294.0, 0.90),
        ("oak", 6260.0, -6296.0, 0.86), ("birch", 6168.0, -6288.0, 0.86),
        ("linden", 6182.0, -6292.0, 0.88),
        # Cycle 3: validated north-slope canopy trees (>=1.65m off asphalt & >=6.5m dedup)
        ("linden", 6150.0, -6276.0, 0.90), ("oak", 6162.0, -6262.0, 0.88),
        ("birch", 6168.0, -6250.0, 0.86), ("linden", 6152.0, -6244.0, 0.88),
        ("oak", 6186.0, -6254.0, 0.90), ("linden", 6180.0, -6242.0, 0.86),
        ("oak", 6226.0, -6256.0, 0.88), ("oak", 6252.0, -6272.0, 0.88),
        ("linden", 6262.0, -6284.0, 0.86), ("oak", 6150.0, -6258.0, 0.86),
        ("birch", 6140.0, -6280.0, 0.84), ("linden", 6140.0, -6264.0, 0.86),
        ("oak", 6140.0, -6248.0, 0.86), ("linden", 6140.0, -6232.0, 0.84),
        # Cycle 4: terraced east Weinberg slope orchard / canopy infill (validated >=1.65m off asphalt,
        # >=7m from existing trees, >=3.0m clear of all buildings)
        ("oak", 6222.0, -6362.0, 0.88), ("linden", 6232.0, -6346.0, 0.90),
        ("oak", 6212.0, -6344.0, 0.86), ("linden", 6220.0, -6322.0, 0.88),
        ("oak", 6242.0, -6318.0, 0.88), ("linden", 6258.0, -6306.0, 0.86),
        ("oak", 6254.0, -6334.0, 0.90), ("linden", 6266.0, -6350.0, 0.88),
        ("birch", 6240.0, -6384.0, 0.86), ("oak", 6226.0, -6386.0, 0.88),
    ]
    for sp, tx, tz, sc_s in extra_park_trees:
        if _asphalt_near(scene, tx, tz, pad=1.65):
            continue
        if not (6052.0 < tx < 6348.0 and -6518.0 < tz < -6102.0):
            continue
        if any(math.hypot(tx - ot["x"], tz - ot["z"]) < 6.5 for ot in scene.tree_instances):
            continue
        te = scene.add_tree((tx, tz), species=sp, scale=sc_s)
        te["species"] = sp

    # 3) Wimmel-Denkmal / Einigungsdenkmal at (6131.3, -6389.0) (granite stepped base + stele + bronze plaques)
    wx_d, wz_d = 6131.3, -6389.0
    gy_d = scene.ground_y(wx_d, wz_d)
    # Gravel memorial apron
    add_world_box(scene, wx_d - 4.0, gy_d - 0.6, wz_d - 4.0, wx_d + 4.0, gy_d + 0.04, wz_d + 4.0, "KS008GravelPathDE")
    # 3 stepped granite plinth tiers
    add_world_box(scene, wx_d - 2.5, gy_d - 0.5, wz_d - 2.5, wx_d + 2.5, gy_d + 0.35, wz_d + 2.5, "granite_de")
    add_world_box(scene, wx_d - 1.95, gy_d + 0.35, wz_d - 1.95, wx_d + 1.95, gy_d + 0.72, wz_d + 1.95, "KS008MemorialStoneDE")
    add_world_box(scene, wx_d - 1.35, gy_d + 0.72, wz_d - 1.35, wx_d + 1.35, gy_d + 1.10, wz_d + 1.35, "granite_de")
    # Tall obelisk / memorial stele (~5.6m total)
    add_world_box(scene, wx_d - 0.85, gy_d + 1.10, wz_d - 0.85, wx_d + 0.85, gy_d + 4.90, wz_d + 0.85, "KS008MemorialStoneDE")
    add_world_box(scene, wx_d - 0.62, gy_d + 4.90, wz_d - 0.62, wx_d + 0.62, gy_d + 5.65, wz_d + 0.62, "granite_de")
    add_world_box(scene, wx_d - 0.36, gy_d + 5.65, wz_d - 0.36, wx_d + 0.36, gy_d + 6.05, wz_d + 0.36, "KS008BronzePlaqueDE")
    # Bronze portrait relief plaques on front & back faces
    add_world_box(scene, wx_d - 0.55, gy_d + 1.75, wz_d + 0.85, wx_d + 0.55, gy_d + 3.25, wz_d + 0.92, "KS008BronzePlaqueDE")
    add_world_box(scene, wx_d - 0.55, gy_d + 1.75, wz_d - 0.92, wx_d + 0.55, gy_d + 3.25, wz_d - 0.85, "KS008BronzePlaqueDE")

    # 4) Organic wild hedges along Weinberg terrace edges (grounded alpha-MASK leaf cards)
    add_hedge_grounded(scene, [(6170.0, -6388.0), (6188.0, -6388.5), (6206.0, -6389.0), (6224.0, -6390.0)],
                       height=1.15, width=0.92, seed=101)
    add_hedge_grounded(scene, [(6160.0, -6352.0), (6178.0, -6353.0), (6198.0, -6353.0), (6218.0, -6352.5), (6236.0, -6352.0)],
                       height=0.95, width=0.82, seed=102)
    add_hedge_grounded(scene, [(6156.0, -6304.0), (6172.0, -6305.0), (6190.0, -6305.0)],
                       height=0.90, width=0.78, seed=103)

    # 5) Park furniture & planting off asphalt
    bench_pts = [(6196.0, -6315.0, 0.0), (6224.0, -6315.2, 180.0), (6184.0, -6383.0, 90.0), (6136.5, -6382.0, 0.0)]
    for bx, bz, yaw in bench_pts:
        if not _asphalt_near(scene, bx, bz, pad=1.2):
            try:
                furniture_de.add_german_park_bench(scene, (bx, bz), yaw=float(yaw), add_collider=False)
            except Exception:
                pass
    planter_pts = [(6202.0, -6318.5), (6218.0, -6318.5), (6136.0, -6395.5), (6140.0, -6300.0)]
    for pi, (px, pz) in enumerate(planter_pts):
        if not _asphalt_near(scene, px, pz, pad=1.1):
            try:
                furniture_de.add_hex_concrete_planter(scene, (px, pz), yaw=17.0 * pi, with_shrub=True, seed=30 + pi, add_collider=False)
            except Exception:
                pass
    for bi, (bx, bz) in enumerate([(6096.0, -6290.5), (6114.0, -6290.5), (6199.0, -6315.0), (6228.0, -6315.0)]):
        if not _asphalt_near(scene, bx, bz, pad=0.6):
            try:
                furniture_de.add_stvo_bollard(scene, (bx, bz), yaw=0.0, style="drop_post", add_collider=False)
            except Exception:
                pass

    # 6) Native trees (registered as native tree_*_lod1.glb, no masks) on Weinberg plateau & park
    tree_plan = [
        ("linden", 6174.0, -6302.0, 0.95), ("oak", 6192.0, -6318.0, 0.92), ("linden", 6214.0, -6296.0, 0.90),
        ("oak", 6168.0, -6346.0, 0.88), ("linden", 6194.0, -6358.0, 0.95), ("birch", 6218.0, -6380.0, 0.88),
        ("oak", 6242.0, -6370.0, 0.90), ("linden", 6178.0, -6392.0, 0.94), ("oak", 6210.0, -6402.0, 0.88),
        ("birch", 6236.0, -6400.0, 0.85), ("linden", 6154.0, -6368.0, 0.92), ("conifer", 6156.0, -6324.0, 0.88),
        ("linden", 6200.0, -6272.0, 0.90), ("oak", 6230.0, -6302.0, 0.92), ("linden", 6182.0, -6412.0, 0.90),
    ]
    for sp, tx, tz, sc_s in tree_plan:
        if _asphalt_near(scene, tx, tz, pad=1.6):
            continue
        if not (6052.0 < tx < 6348.0 and -6518.0 < tz < -6102.0):
            continue
        te = scene.add_tree((tx, tz), species=sp, scale=sc_s)
        te["species"] = sp
    # Extra park trees near Sepulkral / Weinbergstrasse in strip 4 (handled in strip 4 builder)
    return True


def build_hospital_wings(scene, hosp_rec):
    """Build clinic/hospital complex Building_DEHE06180001dCJk as stepped wings with a smooth
    14-segment curved east drum tower, crisp ribbon glazing bands, parapet coping, and
    louvered rooftop HVAC chillers."""
    # 14-segment smooth east semicircular drum (16-gon tower was octagonal/chordal in Cycle 3)
    drum_arc = [
        (6300.0 + 8.0 * math.cos(-0.5 * math.pi + math.pi * k / 14.0),
         -6404.0 + 22.3 * math.sin(-0.5 * math.pi + math.pi * k / 14.0))
        for k in range(15)
    ]
    wings = [
        # (name, polygon_world, floors, floor_h, wall_mat, is_tower)
        ("ks008_klinik_south", [
            (6262.0, -6446.0), (6310.0, -6446.0), (6310.0, -6426.0),
            (6284.0, -6426.0), (6284.0, -6422.0), (6262.0, -6422.0),
        ], 5, 3.55, "KS008HospitalCreamDE", False),
        ("ks008_klinik_west_link", [
            (6262.0, -6420.0), (6279.0, -6420.0), (6279.0, -6392.0), (6262.0, -6392.0),
        ], 5, 3.60, "KS008HospitalCreamDE", False),
        ("ks008_klinik_curved_tower",
         [(6280.0, -6426.3)] + drum_arc + [(6280.0, -6381.7)],
         6, 3.50, "KS008HospitalTrimDE", True),
        ("ks008_klinik_north", [
            (6279.4, -6360.1), (6294.6, -6360.1), (6294.6, -6381.9), (6279.4, -6381.9),
        ], 5, 3.55, "KS008HospitalCreamDE", False),
    ]
    for wi, (nm, poly, fl, fh, wall_m, is_tower) in enumerate(wings):
        try:
            fp = ensure_ccw(poly)
            bld = scene.add_building(
                footprint_xz=fp, floors=fl, floor_h=fh,
                roof="flat", roof_mat="concrete_conc", wall_mat=wall_m,
                plinth_h=0.85, mask=False, collider=True, name=nm,
            )
            eave = bld.eave_y
            # Crisp horizontal ribbon glazing bands across every floor & every face
            for ei in range(len(fp)):
                fr = bld.faces[str(ei)]
                L = fr["L"]
                if is_tower and L < 20.0:
                    # Continuous curved ribbon bands wrapping all 14 drum segments (margin=0 joins seamlessly)
                    yaw_t = math.atan2(fr["uz"], fr["ux"])
                    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                    for i_f in range(fl):
                        wy0 = bld.plinth_top_y + i_f * fh + 0.98
                        emit_ribbon_band(scene, fr, wy0, band_h=min(1.65, fh - 1.45),
                                         margin=0.0, mullion_step=1.45,
                                         frame_mat="DarkMetalFrameDE")
                        # Cycle 6: curved drum slab-line dark spandrel belts + projecting sunshade lips
                        # on upper/alternate storeys wrapping all 14 drum segments continuously.
                        if i_f % 2 == 1:
                            mxt = fr["p0"][0] + ux * L * 0.5 + nx * 0.07
                            mzt = fr["p0"][1] + uz * L * 0.5 + nz * 0.07
                            add_oriented_bar(scene, mxt, wy0 - 0.20, mzt, yaw_t,
                                             L + 0.10, 0.10, 0.20, "KS008DarkBasaltDE")
                            add_oriented_bar(scene, mxt, wy0 + 1.73, mzt, yaw_t,
                                             L + 0.08, 0.36, 0.13, "KS008HospitalTrimDE")
                    # pale concrete curved corner pilasters at the drum's north/south tangent ends
                    if ei in (0, len(fp) - 1):
                        p_mx = fr["p0"][0] + nx * 0.24
                        p_mz = fr["p0"][1] + nz * 0.24
                        add_oriented_bar(scene, p_mx, 0.5 * (bld.plinth_top_y + eave), p_mz, yaw_t,
                                         0.44, 0.42, eave - bld.plinth_top_y + 0.35, "KS008HospitalTrimDE")
                    continue
                if L < 4.2:
                    continue
                for i_f in range(fl):
                    wy0 = bld.plinth_top_y + i_f * fh + 0.98
                    emit_ribbon_band(scene, fr, wy0, band_h=min(1.65, fh - 1.45),
                                     margin=0.85, mullion_step=1.45,
                                     frame_mat="DarkMetalFrameDE" if is_tower else "WhiteFrameDE")
                # Vertical architectural stair-core / recess groove accent strip on longer faces
                if L >= 12.0 and (ei % 2 == 0):
                    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                    p0x, p0z = fr["p0"]
                    uc = L * 0.5
                    mx = p0x + ux * uc + nx * 0.08
                    mz = p0z + uz * uc + nz * 0.08
                    add_oriented_bar(scene, mx, 0.5 * (bld.plinth_top_y + eave), mz,
                                     math.atan2(uz, ux), 1.55, 0.16, eave - bld.plinth_top_y, "KS008DarkBasaltDE")
            # Roof parapet coping + raised plant penthouse / HVAC chillers + stair core
            cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in fp])
            xs = [p[0] for p in fp]; zs = [p[1] for p in fp]
            pw, pd = max(xs) - min(xs), max(zs) - min(zs)
            # Cycle 5: enriched south & west hospital wings:
            # - vertical pale concrete stair-lift piers / green-tinted glazed stair towers
            # - horizontal dark spandrel belt bands at each slab line
            # - crisp entrance canopy + recessed glazed doors on west link & south wing
            if not is_tower:
                for ei in range(len(fp)):
                    fr = bld.faces[str(ei)]
                    L_f = fr["L"]
                    if L_f < 4.0:
                        continue
                    yaw_f = math.atan2(fr["uz"], fr["ux"])
                    # Prominent pale limestone pilaster vertical fins (2-3 per long face)
                    n_p = max(2, min(4, int(round(L_f / 7.5))))
                    for pk in range(n_p):
                        uc = 0.55 + (L_f - 1.1) * pk / float(n_p - 1)
                        wx = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.20
                        wz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.20
                        add_oriented_bar(scene, wx, 0.5 * (bld.plinth_top_y + eave), wz, yaw_f,
                                         0.62, 0.40, eave - bld.plinth_top_y, "KS008HospitalTrimDE")
                    # Horizontal dark-blue spandrel accent band under each ribbon glazing row (street readability)
                    for i_f in range(fl):
                        wy0 = bld.plinth_top_y + i_f * fh + 0.96
                        mx = fr["p0"][0] + fr["ux"] * L_f * 0.5 + fr["nx"] * 0.085
                        mz = fr["p0"][1] + fr["uz"] * L_f * 0.5 + fr["nz"] * 0.085
                        add_oriented_bar(scene, mx, wy0 - 0.25, mz, yaw_f,
                                         L_f - 0.5, 0.11, 0.24, "KS008DarkBasaltDE")
                        # Crisp projecting white concrete sunshade eyebrow above every ribbon
                        add_oriented_bar(scene, mx, wy0 + 1.72, mz, yaw_f,
                                         L_f - 0.65, 0.42, 0.14, "KS008HospitalTrimDE")
                    # Add a glazed teal-green stair tower bay accent strip on long wing faces (alternating)
                    if L_f >= 13.0 and ei in (0, 1, 2):
                        uc_t = L_f * (0.28 if ei == 0 else (0.62 if ei == 1 else 0.72))
                        wx = fr["p0"][0] + fr["ux"] * uc_t + fr["nx"] * 0.14
                        wz = fr["p0"][1] + fr["uz"] * uc_t + fr["nz"] * 0.14
                        add_oriented_bar(scene, wx, 0.5 * (bld.plinth_top_y + eave), wz, yaw_f,
                                         2.15, 0.22, eave - bld.plinth_top_y - 0.45, "THA7WindowAtlasDE")
                        # flanking white concrete stair tower reveal jambs
                        for d_u in (-1.22, 1.22):
                            wxj = fr["p0"][0] + fr["ux"] * (uc_t + d_u) + fr["nx"] * 0.23
                            wzj = fr["p0"][1] + fr["uz"] * (uc_t + d_u) + fr["nz"] * 0.23
                            add_oriented_bar(scene, wxj, 0.5 * (bld.plinth_top_y + eave), wzj, yaw_f,
                                             0.28, 0.48, eave - bld.plinth_top_y + 0.25, "KS008HospitalTrimDE")
            # Cycle 7: North wing & rear/plain hospital spans enrichment:
            # - north wing: projecting cream concrete vertical stair-lift tower at north face (z=-6360.1),
            #   paired glazed stair bays, dark basalt spandrel belts/sunshades & plinth water-table band,
            #   plus an east-side ambulance/service canopy bay on the long east face.
            if nm == "ks008_klinik_north":
                g_n = scene.ground_y(6287.0, -6356.0)
                # vertical pale concrete stair-lift tower projecting from the centre of the north face
                add_world_box(scene, 6284.1, bld.plinth_top_y - 0.35, -6360.35, 6290.1, eave + 1.65, -6356.85, "KS008HospitalTrimDE")
                # Cycle 9: lighter pale limestone cap + projecting coping & crown for crisp far-east contrast
                add_world_box(scene, 6283.78, eave + 1.60, -6360.66, 6290.42, eave + 1.76, -6356.54, "KS008MuschelkalkCapDE")
                add_world_box(scene, 6283.92, eave + 1.76, -6360.50, 6290.28, eave + 2.04, -6356.70, "KS008LimestoneTrimDE")
                add_world_box(scene, 6284.55, eave + 2.04, -6360.00, 6289.65, eave + 2.18, -6357.20, "KS008MuschelkalkCapDE")
                add_world_box(scene, 6284.35, bld.plinth_top_y - 0.35, -6360.42, 6289.85, bld.plinth_top_y + 0.42, -6356.78, "KS008DarkBasaltDE")
                # vertical recessed glazing slot in the stair tower face with dark frame
                add_world_box(scene, 6286.65, bld.plinth_top_y + 0.60, -6360.44, 6287.55, eave + 1.18, -6356.80, "THA7WindowAtlasDE")
                for side_j in (6286.48, 6287.72):
                    add_world_box(scene, side_j - 0.07, bld.plinth_top_y + 0.35, -6360.50, side_j + 0.07, eave + 1.45, -6356.82, "KS008HospitalCreamDE")
                # glaze slot on west & east faces of the tower projection (side lights)
                add_world_box(scene, 6283.78, bld.plinth_top_y + 0.60, -6359.45, 6284.22, eave + 1.10, -6357.55, "THA7WindowAtlasDE")
                add_world_box(scene, 6289.98, bld.plinth_top_y + 0.60, -6359.45, 6290.42, eave + 1.10, -6357.55, "THA7WindowAtlasDE")
                # dark basalt spandrel belts + pale sunshade eyebrows wrapping the north face
                for i_f in range(fl):
                    wy0 = bld.plinth_top_y + i_f * fh + 0.98
                    add_world_box(scene, 6280.0, wy0 - 0.30, -6360.26, 6294.0, wy0 - 0.08, -6360.02, "KS008DarkBasaltDE")
                    add_world_box(scene, 6280.0, wy0 + 1.72, -6360.64, 6294.0, wy0 + 1.86, -6360.02, "KS008HospitalTrimDE")
                # ground-floor plinth water-table course + north service door
                add_world_box(scene, 6279.4, bld.plinth_top_y - 0.32, -6360.24, 6294.6, bld.plinth_top_y + 0.08, -6360.02, "KS008DarkBasaltDE")
                add_world_box(scene, 6291.2, bld.plinth_top_y + 0.08, -6360.20, 6293.2, bld.plinth_top_y + 2.35, -6360.02, "DarkMetalFrameDE")
                add_world_box(scene, 6291.4, bld.plinth_top_y + 0.12, -6360.22, 6293.0, bld.plinth_top_y + 2.25, -6360.03, "THA7WindowAtlasDE")
            # Cycle 7: South wing secondary entrance + rear west-face portal + east face louver/service bay
            if nm == "ks008_klinik_south":
                g_s = scene.ground_y(6286.0, -6446.0)
                # secondary courtyard entrance canopy on south face near x=6286
                add_world_box(scene, 6282.6, g_s + 2.95, -6450.4, 6290.2, g_s + 3.20, -6446.2, "KS008HospitalTrimDE")
                add_world_box(scene, 6282.5, g_s + 2.84, -6450.5, 6290.2, g_s + 2.95, -6446.1, "KS008DarkBasaltDE")
                for pxc in (6282.9, 6289.9):
                    add_world_box(scene, pxc - 0.09, g_s - 0.35, -6450.20, pxc + 0.09, g_s + 2.95, -6449.95, "GalvSteelDE")
                add_world_box(scene, 6283.6, g_s + 0.02, -6446.22, 6289.2, g_s + 2.70, -6446.02, "THA7WindowAtlasDE")
                for pxc in (6283.55, 6285.2, 6286.4, 6287.6, 6289.25):
                    add_world_box(scene, pxc - 0.06, g_s, -6446.32, pxc + 0.06, g_s + 2.78, -6446.00, "DarkMetalFrameDE")
                add_world_box(scene, 6282.3, g_s - 0.20, -6450.3, 6290.4, g_s + 0.08, -6446.1, "KS008DarkBasaltDE")
                # rooftop louver plant screen box on south wing east edge for silhouette balance
                add_world_box(scene, 6304.5, eave, -6440.2, 6309.2, eave + 1.45, -6433.4, "KS008HospitalTrimDE")
                for li in range(4):
                    add_world_box(scene, 6304.35, eave + 0.20 + li * 0.27, -6440.0, 6309.35, eave + 0.32 + li * 0.27, -6433.6, "KS008DarkBasaltDE")
            # Cycle 5: modern entrance canopy & glazed clinic doors on west link wing (west face at x=6262)
            if nm == "ks008_klinik_west_link":
                g_ent = scene.ground_y(6256.0, -6406.0)
                # projecting pale concrete entrance canopy slab on twin steel posts
                add_world_box(scene, 6255.6, g_ent + 3.05, -6411.6, 6262.2, g_ent + 3.32, -6400.4, "KS008HospitalTrimDE")
                add_world_box(scene, 6255.5, g_ent + 2.94, -6411.7, 6262.2, g_ent + 3.05, -6400.3, "KS008DarkBasaltDE")
                for pzc in (-6410.8, -6406.0, -6401.2):
                    add_world_box(scene, 6255.8, g_ent - 0.35, pzc - 0.09, 6256.05, g_ent + 3.05, pzc + 0.09, "GalvSteelDE")
                # dark-framed glazed clinic entrance doors + side lights under canopy
                add_world_box(scene, 6261.82, g_ent + 0.02, -6410.4, 6262.05, g_ent + 2.82, -6401.6, "THA7WindowAtlasDE")
                for pzc in (-6410.45, -6408.4, -6406.0, -6403.6, -6401.55):
                    add_world_box(scene, 6261.72, g_ent, pzc - 0.06, 6262.12, g_ent + 2.88, pzc + 0.06, "DarkMetalFrameDE")
                # slim recessed anthracite entrance step apron
                add_world_box(scene, 6256.6, g_ent - 0.20, -6411.0, 6262.1, g_ent + 0.08, -6401.0, "KS008DarkBasaltDE")
                # Cycle 10: small paved pad patches under the clinic forecourt furniture on the lawn edge
                # (terrain-conformed pale concrete-block pads slightly proud of grass, buried edges, 0 asphalt).
                # Cycle 11 QA: measured FSB height range under all 5 pads is only 0.011-0.044 m; top at max+0.035
                # and buried bottom at min-0.18 keeps every perimeter edge 13-21 cm below local terrain (no seams).
                for (px0, pz0, px1, pz1) in (
                    (6249.9, -6401.45, 6251.2, -6398.55),   # bench pad
                    (6250.0, -6414.35, 6251.25, -6412.95),  # bin pad
                    (6251.15, -6411.75, 6252.45, -6409.45), # rack 1 pad (pre-exists concrete; add flush apron)
                    (6251.15, -6402.55, 6252.45, -6400.25), # rack 2 pad apron
                    (6249.0, -6407.35, 6249.95, -6404.65),  # monolith pad
                ):
                    pvals = [scene.ground_y(x, z) for x in (px0, 0.5 * (px0 + px1), px1)
                             for z in (pz0, 0.5 * (pz0 + pz1), pz1)]
                    ytop_p = max(pvals) + 0.035
                    ybot_p = min(pvals) - 0.18
                    add_world_box(scene, px0, ybot_p, pz0, px1, ytop_p, pz1, "concrete_block_de")
                    # slim dark basalt perimeter edging strip on outer lawn sides
                    add_world_box(scene, px0 - 0.04, ybot_p, pz0 - 0.04, px1 + 0.04, ytop_p + 0.015, pz1 + 0.04, "KS008DarkBasaltDE")
                    add_world_box(scene, px0, ybot_p - 0.01, pz0, px1, ytop_p + 0.025, pz1, "concrete_block_de")
                # Cycle 9: clinic forecourt street furniture (grounded, asphalt-clear)
                # 1) galvanized hoop bike rack stands on pale concrete pads flanking entrance
                for rk_x, rk_z in ((6251.8, -6410.6), (6251.8, -6401.4)):
                    g_rk = scene.ground_y(rk_x, rk_z)
                    add_world_box(scene, rk_x - 0.32, g_rk - 0.22, rk_z - 0.95, rk_x + 0.32, g_rk + 0.035, rk_z + 0.95, "KS008HospitalTrimDE")
                    for z_off_r in (-0.88, 0.88):
                        add_world_box(scene, rk_x - 0.04, g_rk - 0.08, rk_z + z_off_r - 0.04, rk_x + 0.04, g_rk + 0.84, rk_z + z_off_r + 0.04, "GalvSteelDE")
                    add_oriented_bar(scene, rk_x, g_rk + 0.83, rk_z, 0.0, 0.075, 1.78, 0.075, "GalvSteelDE")
                    add_oriented_bar(scene, rk_x, g_rk + 0.44, rk_z, 0.0, 0.055, 1.72, 0.055, "GalvSteelDE")
                # 2) dark basalt entrance guide bollards with pale limestone caps
                for bx_c, bz_c in ((6252.6, -6413.2), (6252.6, -6398.8)):
                    g_bc = scene.ground_y(bx_c, bz_c)
                    add_world_box(scene, bx_c - 0.11, g_bc - 0.25, bz_c - 0.11, bx_c + 0.11, g_bc + 0.88, bz_c + 0.11, "KS008DarkBasaltDE")
                    add_world_box(scene, bx_c - 0.14, g_bc + 0.88, bz_c - 0.14, bx_c + 0.14, g_bc + 0.96, bz_c + 0.14, "KS008LimestoneTrimDE")
                # 3) anthracite litter bin + timber steel park bench near entrance court
                g_bin = scene.ground_y(6250.6, -6413.6)
                add_world_box(scene, 6250.4, g_bin - 0.15, -6413.8, 6250.82, g_bin + 0.82, -6413.38, "KS008BinAnthraciteDE")
                add_world_box(scene, 6250.37, g_bin + 0.82, -6413.83, 6250.85, g_bin + 0.90, -6413.35, "GalvSteelDE")
                g_bn = scene.ground_y(6250.5, -6400.0)
                for lx_b in (-0.70, 0.70):
                    for lz_b in (-0.20, 0.20):
                        add_world_box(scene, 6250.5 + lx_b - 0.055, g_bn - 0.05, -6400.0 + lz_b - 0.055,
                                      6250.5 + lx_b + 0.055, g_bn + 0.43, -6400.0 + lz_b + 0.055, "KS008BinAnthraciteDE")
                add_oriented_bar(scene, 6250.5, g_bn + 0.47, -6400.0, 0.0, 1.86, 0.50, 0.085, "block_warm_de")
                add_oriented_bar(scene, 6250.28, g_bn + 0.77, -6400.0, 0.0, 1.86, 0.08, 0.34, "block_warm_de")
                # 4) clinic info monolith sign near entrance (blue header + white "KLINIKUM KASSEL" panel)
                k_tex = scene.mat_bank.make_shop_sign_tex("KLINIKUM KASSEL", bg_rgb=(26, 58, 112), fg_rgb=(250, 250, 246))
                g_ks = scene.ground_y(6249.4, -6406.0)
                add_world_box(scene, 6249.15, g_ks - 0.22, -6406.95, 6249.67, g_ks + 0.45, -6405.05, "KS008DarkBasaltDE")
                add_world_box(scene, 6249.10, g_ks + 0.45, -6407.00, 6249.72, g_ks + 2.15, -6405.00, "KS008HospitalTrimDE")
                add_world_box(scene, 6249.16, g_ks + 2.15, -6406.95, 6249.66, g_ks + 2.28, -6405.05, "KS008DarkBasaltDE")
                # sign panel on west & east faces of the monolith (facing both approaches)
                for x_face, flip in ((6249.08, False), (6249.74, True)):
                    p0 = (x_face, g_ks + 1.15, -6406.85 if not flip else -6405.15)
                    p1 = (x_face, g_ks + 1.15, -6405.15 if not flip else -6406.85)
                    p2 = (x_face, g_ks + 1.88, -6405.15 if not flip else -6406.85)
                    p3 = (x_face, g_ks + 1.88, -6406.85 if not flip else -6405.15)
                    q = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
                    ids = [scene.mesh.add_vert(*p) for p in q]
                    scene.mesh.add_face(ids, k_tex, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            # Continuous pale concrete roof parapet coping around roof edge
            for ei in range(len(fp)):
                fr = bld.faces[str(ei)]
                L = fr["L"]
                if L < 2.0:
                    continue
                ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                mx = fr["p0"][0] + ux * 0.5 * L - nx * 0.10
                mz = fr["p0"][1] + uz * 0.5 * L - nz * 0.10
                add_oriented_bar(scene, mx, eave + 0.22, mz, math.atan2(uz, ux), L + 0.12, 0.28, 0.52, "KS008HospitalTrimDE")
            # Rooftop stair & lift core + plant screen + twin HVAC units
            add_world_box(scene, cx - 2.3, eave, cz - 2.0, cx + 2.3, eave + 2.55 if is_tower else eave + 2.05, cz + 2.0, "KS008HospitalTrimDE")
            add_world_box(scene, cx - 2.55, eave + (2.55 if is_tower else 2.05), cz - 2.25,
                          cx + 2.55, eave + (2.75 if is_tower else 2.22), cz + 2.25, "concrete_conc")
            if pw >= 12.0 and pd >= 10.0:
                # Cycle 8: HVAC chiller offsets moved outside rooftop stair/lift core envelope
                # (core + cap x +-2.55, z +-2.25; chiller half-extents 1.42 x 1.02) so no box clipping
                # and clean silhouette separation between north-wing tower and rooftop chillers from far east.
                hvac_specs = ((-4.1, 3.3, 1.35), (4.2, -3.4, 1.15))
                if nm == "ks008_klinik_north":
                    hvac_specs = ((-4.0, 3.2, 1.15), (4.1, -3.3, 1.10))
                for ox_, oz_, h_u in hvac_specs:
                    ux0, uz0 = cx + ox_, cz + oz_
                    # Twin condenser HVAC chiller casing with galvanized cap & louvered intake slats
                    add_world_box(scene, ux0 - 1.35, eave, uz0 - 0.95, ux0 + 1.35, eave + h_u, uz0 + 0.95, "plaster_grey_de")
                    add_world_box(scene, ux0 - 1.42, eave, uz0 - 1.02, ux0 + 1.42, eave + 0.16, uz0 + 1.02, "KS008DarkBasaltDE")
                    add_world_box(scene, ux0 - 1.12, eave + h_u, uz0 - 0.72, ux0 + 1.12, eave + h_u + 0.16, uz0 + 0.72, "GalvSteelDE")
                    # Condenser louver slats on both long faces + top fan guard grille bars
                    n_sl = 5
                    for si in range(n_sl):
                        sy = eave + 0.24 + (h_u - 0.42) * si / float(n_sl - 1)
                        for sx_r in (ux0 - 1.30, ux0 + 1.30):
                            add_world_box(scene, sx_r - 0.06, sy - 0.045, uz0 - 0.86, sx_r + 0.06, sy + 0.045, uz0 + 0.86, "KS008PergolaSteelDE")
                    for kf in range(3):
                        fz = uz0 - 0.42 + kf * 0.42
                        add_world_box(scene, ux0 - 0.74, eave + h_u + 0.17, fz - 0.045, ux0 + 0.74, eave + h_u + 0.25, fz + 0.045, "KS008BinAnthraciteDE")
                    add_world_box(scene, ux0 - 0.74, eave + h_u + 0.17, uz0 - 0.045, ux0 + 0.74, eave + h_u + 0.25, uz0 + 0.045, "KS008BinAnthraciteDE")
            # Roof safety railing posts along north & east roof edges for silhouette detail
            for k in range(4):
                px = min(xs) + (max(xs) - min(xs)) * (k + 0.5) / 4.0
                add_world_box(scene, px - 0.04, eave + 0.45, min(zs) + 0.25, px + 0.04, eave + 1.30, min(zs) + 0.33, "GalvSteelDE")
        except Exception as e:
            print(f"  [warn] hospital wing {nm} err: {e}")


# ==============================================================================
# Strip scene builders
# ==============================================================================

def select_buildings_for_strip(gt, strip, scene, special_ids, special_styles=None):
    """Filter matched buildings assigned to a strip (by center inside strip, off-asphalt, polygon-overlap deduped)."""
    x0, x1, z0, z1 = strip["x0"], strip["x1"], strip["z0"], strip["z1"]
    cands = []
    for b in gt["buildings"]:
        cx, cz = float(b["cx"]), float(b["cz"])
        if not (x0 <= cx < x1 and z0 <= cz < z1):
            continue
        if b["area_m2"] < 12.0:
            continue
        bid = str(b["id"])
        if bid in special_ids or bid in SKIP_BUILDING_IDS:
            continue
        bname = b.get("name") or ""
        if "Grimmwelt" in bname or "Sepulkral" in bname:
            continue
        if bid == "Building_DEHE06180001dCJk":  # hospital custom wings
            continue
        if bid == "Building_DEHE06180000xd8P":  # duplicate overlapping Sepulkral footprint
            continue
        cands.append(b)

    # Sort named/larger first so duplicates overlapping larger masses are skipped
    cands.sort(key=lambda b: (-(2 if b.get("name") else 1), -float(b["area_m2"])))
    placed = []
    kept = []
    for b in cands:
        st = _style_for(special_styles, b)
        fp = prep_building_fp(scene, b, st)
        if fp is None:
            continue
        # Match build_regular_building's >14-vertex canonical trim so selection and emission footprints agree
        if len(fp) > 14:
            step = max(1, len(fp) // 12)
            fp = ensure_ccw(fp[::step])
            if poly_area(fp) < 14.0:
                continue

        def _bb_of(p):
            xs = [q[0] for q in p]
            zs = [q[1] for q in p]
            return (min(xs), max(xs), min(zs), max(zs))

        def _max_pair_ov(p):
            bb = _bb_of(p)
            mx = 0.0
            for pbb, pfp in placed:
                oa = _poly_overlap_area(p, bb, pfp, pbb)
                if oa > mx:
                    mx = oa
            return mx

        if _max_pair_ov(fp) > 0.45:
            # Cycle 5: resolve small infill overlaps cleanly by centroid shrink cascade (no residual > 0.45 m2)
            bcx, bcz = poly_centroid(fp)
            resolved = False
            for fac in (0.985, 0.97, 0.955, 0.94, 0.92, 0.90, 0.88, 0.85, 0.82, 0.79, 0.76, 0.72):
                cand = [(bcx + (q[0] - bcx) * fac, bcz + (q[1] - bcz) * fac) for q in fp]
                sp = safe_poly(scene, cand, min_area=16.0)
                if sp is None:
                    continue
                if len(sp) > 14:
                    step = max(1, len(sp) // 12)
                    sp = ensure_ccw(sp[::step])
                if _max_pair_ov(sp) <= 0.45:
                    fp = sp
                    resolved = True
                    break
            if not resolved:
                continue
        placed.append((_bb_of(fp), fp))
        kept.append((b, fp))
    return kept


def build_strip_scene(strip, gt, special_ids, special_styles):
    x0, x1, z0, z1 = strip["x0"], strip["x1"], strip["z0"], strip["z1"]
    ax = 0.5 * (x0 + x1)
    az = 0.5 * (z0 + z1)
    radius = max(150.0, 0.62 * max(x1 - x0, z1 - z0))
    scene = MapScene(
        name=strip["id"],
        tiles=[tuple(t) for t in gt["sector"]["tiles"]],
        anchor_xz=(ax, az),
        radius=radius,
    )
    add_rook_plinth_mat(scene)
    bid = strip["id"]

    # Select and build regular buildings first
    kept = select_buildings_for_strip(gt, strip, scene, special_ids, special_styles)
    built = 0
    for idx, (b, fp) in enumerate(kept):
        style = special_styles.get(b.get("name") or "", None) or special_styles.get(str(b.get("id") or ""), None)
        bh = build_regular_building(scene, b, idx + (1000 if bid == "ks008_suedstadt_mitte_2" else 0), bid,
                                    forced_style=style, precomputed_fp=fp)
        if bh is not None:
            built += 1
    print(f"  [{bid}] regular buildings built: {built}/{len(kept)}", flush=True)

    # Hero & district bespoke features per strip
    if bid in ("ks008_grimmwelt_weinberg_hero", "ks008_ost_kultur_nord_5"):
        if bid == "ks008_grimmwelt_weinberg_hero":
            build_grimmwelt_hero(scene)
            build_weinberg_park(scene)
            hosp_rec = None
        else:
            hosp_rec = next((b for b in gt["buildings"] if b["id"] == "Building_DEHE06180001dCJk"), None)
            build_hospital_wings(scene, hosp_rec)
        # Street infrastructure (validated asphalt-safe sidewalks, lamps, RM zebra crossings)
        if bid == "ks008_grimmwelt_weinberg_hero":
            # Cycle 5: continuous NE & SE Frankfurter Strasse sidewalks crossing around Building_DEHE06180001iv47
            # via narrow asphalt-clear connector legs (all points validated clear of GM_ASPHALT).
            fw_ne_full = [
                (6299.0, -6276.0), (6306.0, -6292.0), (6310.2, -6298.9),
                (6312.6, -6303.1), (6315.0, -6307.5), (6319.5, -6316.0),
                (6325.5, -6328.0), (6331.0, -6340.0), (6337.0, -6352.0),
            ]
            fw_se_full = [
                (6272.0, -6266.0), (6291.0, -6292.0), (6297.6, -6304.5),
                (6300.1, -6308.9), (6302.6, -6313.4), (6305.0, -6318.0),
            ]
            add_street_package(
                scene,
                sidewalks=[(fw_ne_full, +1, 2.0), (fw_se_full, -1, 1.8)],
                lamps=[],
                crosswalks=[
                    ((6285.5, -6304.0), (6306.2, -6293.0), 3.0, 0),
                    ((6290.5, -6317.0), (6311.2, -6306.0), 3.0, 0),
                ],
                cycle_crossings=[
                    ((6286.3, -6305.6), (6307.0, -6294.6), 1.5),
                    ((6291.4, -6318.6), (6312.1, -6307.6), 1.5),
                ],
                lamp_spacing=22.0, lamp_h=8.2, segment_m2=True,
            )
            # Cycle 5: Frankfurter Strasse overhead tram catenary masts, arms & wires
            add_frankfurter_catenary(scene)
            add_safe_lamps(scene, [
                (6303.0, -6285.0), (6308.2, -6294.8), (6317.8, -6312.0),
                (6324.2, -6322.2), (6329.0, -6333.0), (6334.6, -6345.5),
                (6276.0, -6273.0), (6285.6, -6287.6), (6293.4, -6297.8),
            ], height=8.0)
            # Cycle 4+5: Street-edge native avenue trees in granite tree pits along Frankfurter Strasse
            # (NE & SE sidewalks incl. 3 additional trees in the newly closed iv47 gap; all >= 0.88m flush
            # pura tree pits, >= 3.0m from lamps, >= 6.6m spacing, >= 3.0m clear of Building_DEHE06180001iv47)
            fw_avenue_trees = [
                ("linden", 6301.32, -6278.44, 0.88), ("oak", 6304.02, -6284.60, 0.88),
                ("linden", 6307.83, -6292.85, 0.88), ("oak", 6311.77, -6299.39, 0.88),
                ("linden", 6316.17, -6307.45, 0.88), ("oak", 6319.70, -6314.05, 0.88),
                ("linden", 6321.94, -6318.30, 0.88), ("oak", 6324.94, -6324.32, 0.88),
                ("linden", 6327.85, -6330.37, 0.88), ("oak", 6330.64, -6336.46, 0.88),
                ("linden", 6333.53, -6342.50, 0.88), ("oak", 6336.53, -6348.49, 0.88),
                ("linden", 6275.01, -6271.90, 0.86), ("oak", 6282.39, -6281.99, 0.86),
                ("linden", 6286.37, -6287.44, 0.86), ("oak", 6291.53, -6295.19, 0.86),
                ("linden", 6294.74, -6301.15, 0.86), ("oak", 6298.09, -6307.42, 0.86),
                ("linden", 6300.58, -6311.87, 0.86),
            ]
            for sp_t, tx_t, tz_t, sc_t in fw_avenue_trees:
                if _asphalt_near(scene, tx_t, tz_t, pad=1.60):
                    continue
                if any(scene.is_asphalt(tx_t + dx, tz_t + dz) for dx in (-0.80, 0.0, 0.80) for dz in (-0.80, 0.0, 0.80)):
                    continue
                if any(math.hypot(tx_t - ot["x"], tz_t - ot["z"]) < 6.55 for ot in scene.tree_instances):
                    continue
                add_avenue_tree_pit(scene, tx_t, tz_t)
                te = scene.add_tree((tx_t, tz_t), species=sp_t, scale=sc_t)
                te["species"] = sp_t
        # Add native trees near Kulturmeile / park edges (off asphalt, separated)
        extra_trees = [
            ("linden", 6218.0, -6462.0, 0.92), ("oak", 6252.0, -6435.0, 0.90),
            ("linden", 6182.0, -6468.0, 0.88), ("oak", 6338.0, -6420.0, 0.90),
            ("linden", 6152.0, -6428.0, 0.92), ("birch", 6236.0, -6332.0, 0.86),
            ("linden", 6266.0, -6310.0, 0.90), ("oak", 6120.0, -6424.0, 0.88),
        ]
        for sp, tx, tz, sc_s in extra_trees:
            if _asphalt_near(scene, tx, tz, pad=1.6):
                continue
            if any(math.hypot(tx - ot["x"], tz - ot["z"]) < 6.5 for ot in scene.tree_instances):
                continue
            te = scene.add_tree((tx, tz), species=sp, scale=sc_s)
            te["species"] = sp
        if bid == "ks008_grimmwelt_weinberg_hero":
            # StVO signs & planters near Grimmwelt forecourt / Weinbergstrasse (off asphalt)
            for code, sx, sz, yaw in [("Z274-30", 6078.0, -6290.0, 90.0), ("Z350", 6126.0, -6288.0, 90.0),
                                       ("Z286", 6154.0, -6330.0, 180.0)]:
                add_simple_stvo_sign(scene, (sx, sz), yaw, code=code, height=2.2)
            for px, pz in [(6084.0, -6289.5), (6122.0, -6289.5)]:
                if not _asphalt_near(scene, px, pz, pad=1.0):
                    try:
                        furniture_de.add_hex_concrete_planter(scene, (px, pz), yaw=0.2, with_shrub=True, seed=77, add_collider=False)
                    except Exception:
                        pass

    elif bid == "ks008_suedstadt_west_1":
        wein_west = [(5799.0, -6324.0), (5811.0, -6320.0), (5823.0, -6317.0), (5835.0, -6314.0), (5847.0, -6312.0)]
        add_street_package(
            scene,
            sidewalks=[(wein_west, +1, 2.0)],
            lamps=[],
            crosswalks=[],
            lamp_spacing=22.0, lamp_h=7.6, segment_m2=True, joint_fillers=True,
        )
        add_safe_lamps(scene, [(5798.7, -6323.0), (5810.7, -6318.9), (5822.7, -6315.9)], height=7.6)
        # Additional StVO & post box detail (post box validated clear of road asphalt)
        add_simple_stvo_sign(scene, (5811.0, -6319.2), 60.0, code="Z274-30", height=2.2)
        pbx, pbz = 5844.0, -6312.4
        if not _asphalt_near(scene, pbx, pbz, pad=0.75):
            try:
                furniture_de.add_deutsche_post_box(scene, (pbx, pbz), yaw=30.0, add_collider=False)
            except Exception:
                pass

    elif bid == "ks008_suedstadt_mitte_2":
        wein_m2a = [(5859.0, -6309.0), (5871.0, -6307.0), (5883.0, -6304.0), (5895.0, -6302.0), (5907.0, -6300.0)]
        add_street_package(
            scene,
            sidewalks=[(wein_m2a, +1, 2.0)],
            lamps=[],
            crosswalks=[],
            lamp_spacing=22.0, lamp_h=7.6, segment_m2=True, joint_fillers=True,
        )
        add_safe_lamps(scene, [(5858.8, -6307.9), (5870.7, -6305.9), (5882.8, -6302.9), (5894.8, -6300.9)], height=7.6)

    elif bid == "ks008_suedstadt_mitte_3":
        wein_m3 = [(5919.0, -6299.0), (5931.0, -6296.0), (5943.0, -6293.0), (5952.0, -6290.8)]
        add_street_package(
            scene,
            sidewalks=[(wein_m3, +1, 2.0)],
            lamps=[],
            crosswalks=[
                ((5921.5, -6305.8), (5922.0, -6296.0), 3.0, 0),
                ((5947.8, -6300.5), (5947.5, -6290.5), 3.0, 0),
            ],
            cycle_crossings=[],
            lamp_spacing=22.0, lamp_h=7.6, segment_m2=True, joint_fillers=True,
        )
        add_safe_lamps(scene, [(5918.7, -6297.9), (5930.7, -6294.9), (5942.7, -6291.9)], height=7.6)
        # Side-street parking bays (asphalt-clear, flat terrain)
        for bay_pts, nbays in [
            ([(5919.0, -6244.0), (5929.0, -6244.0), (5929.0, -6241.4), (5919.0, -6241.4)], 4),
            ([(5935.0, -6240.0), (5945.0, -6240.0), (5945.0, -6237.4), (5935.0, -6237.4)], 4),
        ]:
            try:
                scene.add_parking_bay(bay_pts, bays=nbays, angle_deg=0, surface="cobble_cool_de", with_cars=False)
            except Exception as e:
                print(f"  [warn] parking bay err: {e}")

    elif bid == "ks008_sepulkral_nord_4":
        build_sepulkral_hero(scene)
        wein_n4 = [(5964.0, -6288.0), (5977.0, -6285.4), (5990.0, -6282.6), (6003.0, -6280.5), (6016.0, -6280.4)]
        aw_up = [(6008.0, -6122.0), (6020.0, -6130.0)]
        aw_mid = [(6020.0, -6130.0), (6030.0, -6140.0), (6040.0, -6150.0)]
        add_street_package(
            scene,
            sidewalks=[(wein_n4, +1, 2.0), (aw_up, +1, 1.8), (aw_mid, +1, 1.8)],
            lamps=[],
            crosswalks=[
                ((5996.8, -6131.2), (6007.3, -6120.7), 3.0, 0),
                ((5970.0, -6294.0), (5974.0, -6285.5), 3.0, 0),
                ((5992.5, -6289.8), (5993.0, -6280.0), 3.0, 0),
            ],
            cycle_crossings=[
                ((5998.1, -6132.5), (6008.6, -6122.0), 1.5),
            ],
            lamp_spacing=22.0, lamp_h=7.8, segment_m2=True, joint_fillers=True,
        )
        add_safe_lamps(scene, [
            (5976.8, -6284.3), (5989.8, -6281.5), (6003.0, -6279.4),
            (6008.5, -6121.2), (6020.7, -6129.3), (6030.7, -6139.3),
        ], height=7.8)
        # Am Weinberg bus shelters (both platform sides, validated 0 asphalt hits) + vitrine/rear ad/bin + NVV pylons
        for sh_xz, sh_yaw in [((6022.0, -6127.0), -45.0), ((6036.0, -6139.0), -45.0)]:
            try:
                scene.add_bus_shelter(sh_xz, yaw=math.radians(sh_yaw), bays=2, style="de_glass_dark")
                add_shelter_details(scene, sh_xz[0], sh_xz[1], sh_yaw)
            except Exception as e:
                print(f"  [warn] bus shelter err: {e}")
        for px, pz in [(6026.0, -6129.0), (6041.0, -6142.0)]:
            if not _asphalt_near(scene, px, pz, pad=0.8):
                try:
                    furniture_de.add_nvv_stop_pylon(scene, (px, pz), yaw=-45.0, add_collider=False)
                except Exception:
                    pass
        # Native trees around Sepulkral garden & Am Weinberg / Frankfurter (off asphalt)
        sep_trees = [
            ("linden", 5996.0, -6276.0, 0.88), ("birch", 6006.0, -6275.0, 0.85),
            ("oak", 6016.0, -6274.5, 0.90), ("linden", 6026.0, -6276.0, 0.88),
            ("linden", 5994.0, -6352.0, 0.90), ("oak", 6032.0, -6340.0, 0.88),
            ("linden", 6041.0, -6280.0, 0.86), ("oak", 6010.0, -6118.0, 0.86),
            ("birch", 5992.0, -6130.0, 0.84),
        ]
        for sp, tx, tz, sc_s in sep_trees:
            if _asphalt_near(scene, tx, tz, pad=1.6):
                continue
            if any(math.hypot(tx - ot["x"], tz - ot["z"]) < 6.5 for ot in scene.tree_instances):
                continue
            te = scene.add_tree((tx, tz), species=sp, scale=sc_s)
            te["species"] = sp
        for bx, bz, yaw in [(6022.0, -6284.0, 90.0), (6040.0, -6289.0, 180.0)]:
            if not _asphalt_near(scene, bx, bz, pad=1.0):
                try:
                    furniture_de.add_german_park_bench(scene, (bx, bz), yaw=float(yaw), add_collider=False)
                except Exception:
                    pass
        # Side-street parking bays (asphalt-clear, validated 0/66 padded hits, flat terrain)
        for bay_pts, nbays in [
            ([(5990.0, -6228.0), (6000.0, -6228.0), (6000.0, -6225.2), (5990.0, -6225.2)], 4),
            ([(6010.0, -6224.0), (6020.0, -6224.0), (6020.0, -6221.2), (6010.0, -6221.2)], 4),
        ]:
            try:
                scene.add_parking_bay(bay_pts, bays=nbays, angle_deg=0, surface="cobble_cool_de", with_cars=False)
            except Exception as e:
                print(f"  [warn] parking bay err: {e}")

    return scene


def main():
    print("=== KS-008 Cycle 12 Builder: loading ground truth ===", flush=True)
    _ensure_shop_atlas_patch()
    _ensure_compact_patch()
    gt = kbk.load_sector_gt(SECTOR_ID)
    sec = gt["sector"]
    supersedes = list(sec.get("existing_landmark_ids") or [])

    special_ids = {
        "Building_DEHE06180001jtc1",       # Grimmwelt hero
        "Building_DEHE06180000xdaJ",       # Sepulkral hero main
        "Building_DEHE06180001dCJk",       # hospital custom wings
        "Building_DEHE06180000xd8P",       # duplicate overlapping Sepulkral
        "Building_DEHE06180000xd8S",       # Sepulkral annex handled in hero
    }

    # Architectural differentiation for named civic / cultural buildings
    special_styles = {
        "way/1293637496": {
            "polygon": [(5809.0, -6308.0), (5851.0, -6308.0), (5851.0, -6273.0), (5809.0, -6273.0)],
            "wall_mat": "plaster_warm_de", "roof": "flat", "roof_mat": "concrete_conc", "win_style": "casement",
        },
        "way/399695674": {
            "shrink": 0.85, "wall_mat": "plaster_cream_de", "roof": "flat", "roof_mat": "concrete_conc", "win_style": "casement",
        },
        "Amtsgericht Kassel": {
            "wall_mat": "stone_wall_de", "roof": "hip", "roof_mat": "roof_slate_de", "win_style": "casement",
        },
        "Hoelkesches Haus": {
            "wall_mat": "plaster_warm_de", "roof": "hip", "roof_mat": "roof_slate_de", "win_style": "casement",
        },
        "Murhardsche Bibliothek": {
            "wall_mat": "stone_wall_de", "roof": "hip", "roof_mat": "roof_slate_de", "win_style": "casement",
        },
        "Hessisches Landesmuseum": {
            "wall_mat": "stone_wall_de", "roof": "hip", "roof_mat": "roof_slate_de", "win_style": "casement",
        },
        "Hermann-Schafft-Haus": {
            "wall_mat": "plaster_cream_de", "roof": "flat", "roof_mat": "concrete_conc", "win_style": "ribbon",
        },
        "Kreishaus Nebengebaeude": {
            "wall_mat": "plaster_grey_de", "roof": "flat", "roof_mat": "concrete_conc", "win_style": "ribbon",
        },
        "SPD-Bezirk Hessen-Nord": {
            "wall_mat": "plaster_cream_de", "roof": "hip", "roof_mat": "roof_slate_de", "win_style": "casement",
        },
        "Friedrichstempel": {
            "wall_mat": "plaster_warm_de", "roof": "gable", "roof_mat": "roof_clay_de", "win_style": "casement",
        },
    }

    scene_specs = []
    for strip in STRIPS:
        print(f"\n=== Building sub-block {strip['id']} x[{strip['x0']},{strip['x1']}] ===", flush=True)
        sc = build_strip_scene(strip, gt, special_ids, special_styles)
        out_glb = os.path.join(LANDMARKS_DIR, f"{strip['id']}.glb")
        out_man = os.path.join(EXPORTS_DIR, f"{strip['id']}_manifest.json")
        ok, rep = sc.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
        print(f"  [{strip['id']}] ok={ok} size={rep.get('size_mib')}MiB tris={rep.get('tris')} "
              f"verts={rep.get('verts')} imgs={rep.get('image_count')} road_hits={rep.get('road_hits')} "
              f"lev={rep.get('max_levitation_m')} masks={len(rep.get('masks', []))} trees={len(rep.get('tree_instances', []))} "
              f"errors={rep.get('errors', [])[:5]}", flush=True)
        mx0, mx1, mz0, mz1 = strip["mask"]
        scene_specs.append({
            "scene": sc,
            "id": strip["id"],
            "name": strip["name"],
            "glb": out_glb,
            "report": rep,
            "extra_masks": [{"minX": mx0, "maxX": mx1, "minZ": mz0, "maxZ": mz1}],
        })

    reg = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=supersedes)
    print("\n=== KS-008 Cycle 12 BUILT & REGISTERED ===", flush=True)
    print(f"  supersedes: {supersedes}")
    print(f"  registered GLBs: {[s['id'] for s in scene_specs]}")
    print(f"  reg keys: {list(reg.keys()) if isinstance(reg, dict) else type(reg)}")
    # Save local manifest summary
    summary = {
        "sector_id": SECTOR_ID,
        "cycle": 12,
        "supersedes": supersedes,
        "blocks": [
            {
                "id": s["id"],
                "name": s["name"],
                "glb": f"landmarks/{s['id']}.glb",
                "ok": bool(s["report"].get("ok")),
                "size_mib": s["report"].get("size_mib"),
                "tris": s["report"].get("tris"),
                "verts": s["report"].get("verts"),
                "road_hits": s["report"].get("road_hits"),
                "max_levitation_m": s["report"].get("max_levitation_m"),
                "masks": s["extra_masks"],
                "trees": len(s["report"].get("tree_instances") or []),
                "errors": s["report"].get("errors", []),
            }
            for s in scene_specs
        ],
    }
    with open(os.path.join(EXPORTS_DIR, "ks008_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=True)


if __name__ == "__main__":
    main()
