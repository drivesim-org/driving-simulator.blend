"""
KS-022 -- Schloss Wilhelmshoehe / Bergpark Core (Cycle 6 Builder)
Tier 1 Hero UNESCO World Heritage Sector.

Cycle 6 enhancements (targeting >= 9.3/10 museum-grade UNESCO perfection):
  - Hero GLB geometry diet (~5,200 mesh verts / >150 KiB reclaimed): shared-ring cone/ring
    emitters, wall-plane glass quads (4 verts vs 16-vert boxes), leaner boulder rings and a
    reworked low-poly two-tone pediment figure helper, so hero comfortably fits <= 3.30 MiB
    with room for new detail.
  - Pediment sculpture rebuilt for street framing: bold chisel planes (brow bar, dark eye
    visor, projecting nose wedge, curled conical beard, swept hair mass, laurel leaves),
    mitten hands, ivory `wih_statue_stone` vs `wih_statue_shade` crease and gold accents
    against a deep `wih_tympanum_deep` recessed field with an ochre horizon glow band.
  - Weathering v6 (`ks022_weather_streak_v6.png`, 160px wide, per-span U decorrelation and
    2.65 m repeat): balustrade-joint soot bands sliced from the top 30% V band on podium,
    parvis, roof parapet and entrance balustrades, plus terrain-following plinth splash-
    darkening strips (flipped V) around every palace wing, the East parvis wall, podium
    retaining wall, Schlosshotel and Ballhaus bases.
  - Schlossteich overlook: flagstone landing pad at the head of a new 5-riser sandstone
    descent flight with dark nosings and three-post cast-iron handrails; spur gravel path
    now starts cleanly off the landing pad. Continuous low sedge belt hugs the dry slope
    outside the west parapet (x 1224.2..1226.8) with taller 1.3-1.5 m reed stands on the
    lower-left slope framing the palace vista; extra pebbles along the west notch.
  - Ballhaus east steps: yew cones raised to 2.42 m / radius 0.56, handrail posts/rails
    thickened, baluster ball collars added.
  - Preserved from Cycle 5: 3-card alpha-MASK reeds (91 dry-validated clumps), 23 boulders,
    Schlosshotel & Ballhaus quoins/rustication, 2.0 m forecourt strip beds, vista corridor
    clearances and 0 opaque water quads.
"""

import math
import os
import sys

TOOLS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools"
for _p in (
    TOOLS_DIR,
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Import mapkit BEFORE kassel_sector_helpers so Blender's built-in PIL loads first
from mapkit import MapScene, furniture_de
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh

SECTOR_ID = "KS-022"
ASSETS_DIR = ksh.ASSETS_DIR
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-022"

gt_bbox_cache = None


# ---------------------------------------------------------------------------
# Material registration (warm golden-ochre sandstone ashlar PBR + solid accents)
# ---------------------------------------------------------------------------
def register_unesco_materials(scene: MapScene):
    mb = scene.mat_bank

    # Warm golden-ochre sandstone ashlar PBR (Poly Haven sandstone_blocks_05, tinted warm)
    mb._tex_specs["wih_sandstone_pale"] = {
        "diff": "sandstone_blocks_05_diff.jpg",
        "nor": "sandstone_blocks_05_nor.jpg",
        "rough": "sandstone_blocks_05_rough.jpg",
        "tint": (1.18, 1.02, 0.76),
        "roughness": 0.82,
        "metallic": 0.0,
        "nor_strength": 0.88,
        "max_dim": 512,
    }
    mb._tex_specs["wih_sandstone_rustic"] = {
        "diff": "sandstone_blocks_05_diff.jpg",
        "nor": "sandstone_blocks_05_nor.jpg",
        "rough": "sandstone_blocks_05_rough.jpg",
        "tint": (0.90, 0.76, 0.56),
        "roughness": 0.88,
        "metallic": 0.0,
        "nor_strength": 0.96,
        "max_dim": 512,
    }
    mb.register_solid_mat("wih_sandstone_trim", (0.84, 0.77, 0.62), roughness=0.72, metallic=0.0, spec=0.30)
    mb.register_solid_mat("wih_sandstone_dark", (0.33, 0.26, 0.17), roughness=0.88, metallic=0.0, spec=0.18)
    mb.register_solid_mat("wih_relief_gold", (0.76, 0.63, 0.34), roughness=0.50, metallic=0.30, spec=0.44)
    mb.register_solid_mat("wih_ochre_deep", (0.58, 0.43, 0.24), roughness=0.86, metallic=0.0, spec=0.20)
    # Cycle 6: pediment sculpture material contrast (warm ivory carved stone, deep crease shadow, dark recessed tympanum)
    mb.register_solid_mat("wih_statue_stone", (0.88, 0.84, 0.74), roughness=0.68, metallic=0.0, spec=0.26)
    mb.register_solid_mat("wih_statue_shade", (0.44, 0.37, 0.26), roughness=0.85, metallic=0.0, spec=0.16)
    # Cycle 8: bright ivory rim-light stone for pediment drapery hem planes & volute edges
    mb.register_solid_mat("wih_statue_rim", (0.97, 0.93, 0.83), roughness=0.60, metallic=0.0, spec=0.30)
    mb.register_solid_mat("wih_tympanum_deep", (0.15, 0.135, 0.115), roughness=0.90, metallic=0.0, spec=0.12)

    # Verdigris copper dome + darker standing-seam ribs
    mb.register_solid_mat("cupola_verdigris_mat", (0.13, 0.34, 0.29), roughness=0.50, metallic=0.38, spec=0.44)
    mb.register_solid_mat("cupola_rib_mat", (0.08, 0.21, 0.18), roughness=0.38, metallic=0.58, spec=0.52)

    # Glazing
    mb.register_solid_mat("glass_palace_mat", (0.06, 0.09, 0.13), roughness=0.10, metallic=0.30, spec=0.82)
    mb.register_solid_mat("glass_conservatory_mat", (0.10, 0.23, 0.19), roughness=0.09, metallic=0.22, spec=0.86)

    # Slate roof PBR
    mb._tex_specs["palace_roof_slate_mat"] = {
        "diff": "roof_slates_02_diff.jpg",
        "nor": "roof_slates_02_nor.jpg",
        "rough": None,
        "tint": (0.78, 0.81, 0.87),
        "roughness": 0.68,
        "metallic": 0.05,
        "nor_strength": 0.84,
        "max_dim": 512,
    }

    # Patterned warm sandstone flagstone paving (Cour d'Honneur & forecourt axis)
    mb._tex_specs["courtyard_flagstone_mat"] = {
        "diff": "granite_tile_02_diff.jpg",
        "nor": "granite_tile_02_nor.jpg",
        "tint": (1.56, 1.34, 1.08),
        "roughness": 0.80,
        "metallic": 0.0,
        "nor_strength": 0.72,
        "max_dim": 512,
    }

    # Warm gravel paths & parterre surfaces PBR
    mb._tex_specs["park_gravel_mat"] = {
        "diff": "precast_stone_paving_diff.jpg",
        "nor": "precast_stone_paving_nor.jpg",
        "tint": (1.44, 1.30, 1.06),
        "roughness": 0.90,
        "metallic": 0.0,
        "nor_strength": 0.62,
        "max_dim": 512,
    }

    mb.register_solid_mat("water_basin_mat", (0.05, 0.15, 0.20), roughness=0.04, metallic=0.22, spec=0.90)
    mb.register_solid_mat("iron_frame_mat", (0.12, 0.14, 0.13), roughness=0.42, metallic=0.58, spec=0.46)
    mb.register_solid_mat("iron_filigree_mat", (0.09, 0.16, 0.14), roughness=0.36, metallic=0.62, spec=0.52)
    mb.register_solid_mat("boxwood_hedge_mat", (0.075, 0.175, 0.055), roughness=0.88, metallic=0.0, spec=0.14)
    # Cycle 3: pride corner quoins, clipped yew topiary, seasonal flower carpets, botanical terracotta tubs
    mb.register_solid_mat("wih_quoin_mat", (0.67, 0.55, 0.36), roughness=0.80, metallic=0.0, spec=0.22)
    mb.register_solid_mat("wih_quoin_light_mat", (0.78, 0.67, 0.48), roughness=0.78, metallic=0.0, spec=0.24)
    mb.register_solid_mat("yew_cone_mat", (0.045, 0.125, 0.038), roughness=0.86, metallic=0.0, spec=0.14)
    mb.register_solid_mat("flower_bed_red_mat", (0.58, 0.085, 0.095), roughness=0.84, metallic=0.0, spec=0.12)
    mb.register_solid_mat("flower_bed_gold_mat", (0.74, 0.56, 0.07), roughness=0.82, metallic=0.0, spec=0.14)
    mb.register_solid_mat("flower_bed_lav_mat", (0.34, 0.19, 0.54), roughness=0.84, metallic=0.0, spec=0.12)
    mb.register_solid_mat("terracotta_tub_mat", (0.50, 0.24, 0.13), roughness=0.78, metallic=0.0, spec=0.18)
    mb.register_solid_mat("info_board_mat", (0.045, 0.13, 0.09), roughness=0.52, metallic=0.18, spec=0.34)
    # Cycle 9: louvered timber shutters (Mulang) & dark wet cascade bank stones
    mb.register_solid_mat("wih_shutter_mat", (0.16, 0.19, 0.15), roughness=0.78, metallic=0.0, spec=0.20)
    mb.register_solid_mat("wih_wetstone_mat", (0.11, 0.12, 0.12), roughness=0.44, metallic=0.0, spec=0.46)
    # Cycle 10: Mulang shutter paint variants (muted sage green, oxblood-brown timber)
    mb.register_solid_mat("wih_shutter_sage_mat", (0.22, 0.26, 0.19), roughness=0.80, metallic=0.0, spec=0.18)
    mb.register_solid_mat("wih_shutter_brown_mat", (0.25, 0.14, 0.10), roughness=0.80, metallic=0.0, spec=0.18)
    # Cycle 16: bespoke Mulang chinoiserie village palette (vermilion crimson, imperial jade-green lacquer, gilded ochre, dark glazed veranda)
    mb.register_solid_mat("wih_vermilion_lacquer", (0.56, 0.11, 0.06), roughness=0.46, metallic=0.05, spec=0.46)
    mb.register_solid_mat("wih_jade_lacquer", (0.08, 0.30, 0.21), roughness=0.44, metallic=0.06, spec=0.48)
    mb.register_solid_mat("wih_ochre_roof", (0.62, 0.42, 0.14), roughness=0.52, metallic=0.10, spec=0.42)
    mb.register_solid_mat("wih_chino_paper", (0.86, 0.78, 0.60), roughness=0.62, metallic=0.0, spec=0.22)
    mb.register_solid_mat("wih_dragon_gold", (0.82, 0.66, 0.24), roughness=0.36, metallic=0.50, spec=0.56)

    install_custom_texture_materials(scene)


# ---------------------------------------------------------------------------
# Cycle 4: Custom procedural RGBA PNG textures + BLEND / MASK materials
# ---------------------------------------------------------------------------
_CUSTOM_TEX_PATHS = {}


def _ensure_ks022_custom_textures():
    """Generate baseline RGBA PNGs for weathering curtains (BLEND) and dry-bank sedges (MASK)."""
    if _CUSTOM_TEX_PATHS:
        return _CUSTOM_TEX_PATHS
    from PIL import Image, ImageDraw
    import numpy as np
    import random as _rnd
    tex_dir = os.path.join(SDIR, "build", "tex")
    os.makedirs(tex_dir, exist_ok=True)
    # Cycle 5/6: versioned filenames so older cached textures are never reused.
    streak_path = os.path.join(tex_dir, "ks022_weather_streak_v6.png")
    moss_path = os.path.join(tex_dir, "ks022_weather_moss_v6.png")
    sedge_path = os.path.join(tex_dir, "ks022_sedge_mask_v5.png")
    if not os.path.exists(streak_path):
        rng = _rnd.Random(6022)
        W, H = 160, 128
        # Cycle 6: wider non-repeating 160px weathering sheet: 34 fine + 11 broad darker umber streaks,
        # stronger upper soot bleed + hard cornice shadow lip. UV slicing on the same sheet supplies
        # balustrade-joint soot (top 30% V band) and flipped plinth splash-darkening (bottom half).
        cols = [(rng.uniform(0.0, W), rng.uniform(1.6, 5.0), rng.uniform(0.46, 0.90), rng.uniform(0.50, 1.0)) for _ in range(34)]
        cols += [(rng.uniform(0.0, W), rng.uniform(4.5, 11.0), rng.uniform(0.16, 0.34), 1.0) for _ in range(11)]
        yy = np.arange(H, dtype=np.float32)[:, None] / float(H - 1)   # 0=top (under cornice) -> 1=bottom
        xx = np.arange(W, dtype=np.float32)[None, :]
        alpha = np.zeros((H, W), dtype=np.float32)
        for cx, sw, amp, ln in cols:
            dx = np.abs(xx - cx)
            dx = np.minimum(dx, W - dx)
            col = amp * np.exp(-0.5 * (dx / sw) ** 2)
            fade = np.clip(1.0 - yy * (0.76 + 0.42 * (1.0 - ln)) / max(0.42, 0.34 + 0.66 * ln), 0.0, 1.0)
            alpha = np.maximum(alpha, col * (fade ** 1.55))
        # broad low-frequency damp/humidity blotch so long spans never look like a repeating stripe sheet
        blotch = 0.11 * np.sin(xx * 0.071 + 0.8) * np.cos(xx * 0.033 + yy * 1.7) + 0.07 * np.sin(xx * 0.13 + 2.1)
        # Wide upper soot bleed band right under cornice/coping plus narrow persistent top lip
        alpha = np.clip(alpha * 0.94 + 0.34 * np.exp(-yy * 4.2) + 0.30 * np.exp(-yy * 16.0) + blotch * (0.35 + 0.65 * np.exp(-yy * 3.2)), 0.0, 0.94)
        # per-column vertical break-up so streaks look like authentic water run-off
        mod = 0.86 + 0.14 * np.sin(xx * 0.23 + yy * 2.1) * np.cos(xx * 0.08 - yy * 4.3)
        alpha = np.clip(alpha * mod, 0.0, 0.94)
        # top two rows are the hard cornice shadow/soot line (darker & nearly opaque)
        alpha[0, :] = np.maximum(alpha[0, :], 0.90)
        alpha[1, :] = np.maximum(alpha[1, :], 0.76)
        rgba = np.zeros((H, W, 4), dtype=np.uint8)
        shade = (0.88 + 0.20 * np.exp(-yy * 2.2))[:, :]
        rgba[..., 0] = np.clip(36.0 * shade, 0, 255).astype(np.uint8)
        rgba[..., 1] = np.clip(27.0 * shade, 0, 255).astype(np.uint8)
        rgba[..., 2] = np.clip(18.0 * shade, 0, 255).astype(np.uint8)
        rgba[..., 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
        Image.fromarray(rgba, mode="RGBA").save(streak_path, format="PNG", optimize=True)
        # Cycle 7: cooler moss/lichen green-grey variant for north-facing facades (same alpha map)
        moss = rgba.copy()
        moss[..., 0] = np.clip(rgba[..., 0].astype(np.float32) * 0.78, 0, 255).astype(np.uint8)
        moss[..., 1] = np.clip(rgba[..., 1].astype(np.float32) * 1.32 + 6, 0, 255).astype(np.uint8)
        moss[..., 2] = np.clip(rgba[..., 2].astype(np.float32) * 0.86 + 4, 0, 255).astype(np.uint8)
        Image.fromarray(moss, mode="RGBA").save(moss_path, format="PNG", optimize=True)
    if not os.path.exists(sedge_path):
        rng = _rnd.Random(9922)
        S = 112
        S2 = S * 2
        im = Image.new("RGBA", (S2, S2), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        blades = 56
        for k in range(blades):
            bx = S2 * 0.5 + rng.uniform(-S2 * 0.20, S2 * 0.20)
            by = S2 - 2.0
            ang = rng.uniform(-0.76, 0.76)
            ln = rng.uniform(S2 * 0.44, S2 * 0.95)
            tx = bx + math.sin(ang) * ln
            ty = by - math.cos(ang) * ln
            mx = (bx + tx) * 0.5 + math.sin(ang) * ln * 0.12 + rng.uniform(-3.0, 3.0)
            my = (by + ty) * 0.5 - ln * 0.05
            col = rng.choice([(52, 84, 36, 255), (68, 98, 42, 255), (98, 108, 54, 255),
                              (54, 74, 36, 255), (128, 110, 58, 255), (40, 66, 30, 255)])
            w1 = rng.randint(4, 8)
            dr.line([(bx, by), (mx, my)], fill=col, width=w1)
            dr.line([(mx, my), (tx, ty)], fill=col, width=max(2, w1 - 1))
        # prominent feathered Phragmites reed seed-head plumes on tall stems
        for k in range(11):
            bx = S2 * 0.5 + rng.uniform(-S2 * 0.14, S2 * 0.14)
            by = S2 - 2.0
            ang = rng.uniform(-0.38, 0.38)
            ln = rng.uniform(S2 * 0.68, S2 * 0.96)
            tx = bx + math.sin(ang) * ln
            ty = by - math.cos(ang) * ln
            dr.line([(bx, by), (tx, ty)], fill=(94, 98, 54, 255), width=5)
            dr.ellipse([tx - 8, ty - 5, tx + 8, ty + 26], fill=(140, 112, 60, 255))
            dr.ellipse([tx - 4, ty + 2, tx + 4, ty + 22], fill=(164, 136, 78, 255))
        im = im.resize((S, S), Image.Resampling.LANCZOS)
        im.save(sedge_path, format="PNG", optimize=True)
    if os.path.exists(streak_path) and not os.path.exists(moss_path):
        # regenerate only the moss variant from the cached v6 streak sheet
        from PIL import Image as _Img
        import numpy as _np
        rgba = _np.array(_Img.open(streak_path).convert("RGBA"))
        moss = rgba.copy()
        moss[..., 0] = _np.clip(rgba[..., 0].astype(_np.float32) * 0.78, 0, 255).astype(_np.uint8)
        moss[..., 1] = _np.clip(rgba[..., 1].astype(_np.float32) * 1.32 + 6, 0, 255).astype(_np.uint8)
        moss[..., 2] = _np.clip(rgba[..., 2].astype(_np.float32) * 0.86 + 4, 0, 255).astype(_np.uint8)
        _Img.fromarray(moss, mode="RGBA").save(moss_path, format="PNG", optimize=True)
    _CUSTOM_TEX_PATHS.update({"streak": streak_path, "sedge": sedge_path, "moss": moss_path})
    return _CUSTOM_TEX_PATHS


def install_custom_texture_materials(scene: MapScene):
    """Attach WIH_WeatherStreakDE (BLEND) and WIH_SedgeLeafMaskDE (MASK) to the scene material bank."""
    mb = scene.mat_bank
    if getattr(mb, "_wih_custom_installed", False):
        return
    mb._wih_custom_installed = True
    paths = _ensure_ks022_custom_textures()
    orig_get = mb.get
    made = {}

    def get(name):
        if name in ("WIH_WeatherStreakDE", "WIH_WeatherMossDE"):
            if name in made:
                return made[name]
            import bpy
            mat = bpy.data.materials.new(name=name)
            mat.use_nodes = True
            mat.use_backface_culling = False
            if hasattr(mat, "blend_method"):
                mat.blend_method = "BLEND"
            if hasattr(mat, "surface_render_method"):
                mat.surface_render_method = "BLENDED"
            if hasattr(mat, "show_transparent_back"):
                mat.show_transparent_back = True
            nt = mat.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            bsdf.inputs["Roughness"].default_value = 0.93
            bsdf.inputs["Metallic"].default_value = 0.0
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.08
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 0.0
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(paths["moss" if name == "WIH_WeatherMossDE" else "streak"], check_existing=True)
            tex.image.colorspace_settings.name = "sRGB"
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
            made[name] = mat
            return mat
        if name == "WIH_SedgeLeafMaskDE":
            if name in made:
                return made[name]
            import bpy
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
            bsdf.inputs["Roughness"].default_value = 0.84
            bsdf.inputs["Metallic"].default_value = 0.0
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 0.0
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(paths["sedge"], check_existing=True)
            tex.image.colorspace_settings.name = "sRGB"
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            gt = nt.nodes.new("ShaderNodeMath")
            gt.operation = "GREATER_THAN"
            gt.inputs[1].default_value = 0.42
            nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
            nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
            made[name] = mat
            return mat
        if name == "WIH_LampGlowDE":
            # Cycle 7: bounded warm lamp-glow emissive sleeve for Pilzleuchte diffusers (not blown out)
            if name in made:
                return made[name]
            import bpy
            mat = bpy.data.materials.new(name=name)
            mat.use_nodes = True
            nt = mat.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            bsdf.inputs["Base Color"].default_value = (0.96, 0.86, 0.62, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.35
            bsdf.inputs["Metallic"].default_value = 0.0
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (1.0, 0.84, 0.58, 1.0)
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 1.45
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
            made[name] = mat
            return mat
        return orig_get(name)

    mb.get = get


# ---------------------------------------------------------------------------
# Cycle 3: Live FSB COVER_WATER (cover == 17) query (prevents trees/paths in lakes)
# ---------------------------------------------------------------------------
WATER_CELLS = set()


def load_cover_water_cells():
    """Load 2m COVER_WATER (17) cell keys from cached FSB tiles for KS-022."""
    import json as _json
    import struct as _struct
    WATER_CELLS.clear()
    cache_dir = "/home/user/.cache/drivesim-map/tiles"
    for ix, iz in ((401, 385), (401, 386), (401, 387), (402, 385), (402, 386), (402, 387)):
        p = os.path.join(cache_dir, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        raw = open(p, "rb").read()
        hl = _struct.unpack("<I", raw[4:8])[0]
        hdr = _json.loads(raw[8:8 + hl])
        base = 8 + hl
        sec = hdr.get("sections", {}).get("cov")
        if not sec:
            continue
        cov = raw[base + sec["off"]:base + sec["off"] + sec["n"]]
        cn = hdr["coverN"]
        size = hdr["size"]
        x0 = hdr["cx"] - size * 0.5
        z0 = hdr["cz"] - size * 0.5
        cw = size / float(cn)
        for cz in range(cn):
            wz = z0 + (cz + 0.5) * cw
            if wz < -7120.0 or wz > -6380.0:
                continue
            row = cov[cz * cn:(cz + 1) * cn]
            for cx, v in enumerate(row):
                if v == 17:
                    wx = x0 + (cx + 0.5) * cw
                    if 580.0 <= wx <= 1370.0:
                        WATER_CELLS.add((int(math.floor(wx / 2.0)), int(math.floor(wz / 2.0))))


def is_water_near(wx, wz, pad_m=2.4):
    """True if (wx, wz) lies in / near a COVER_WATER cell (prevents trees & props in lakes)."""
    if not WATER_CELLS:
        return False
    rad = max(0, int(math.ceil((pad_m - 1.0) / 2.0)))
    ix0 = int(math.floor(wx / 2.0))
    iz0 = int(math.floor(wz / 2.0))
    for dx in range(-rad, rad + 1):
        for dz in range(-rad, rad + 1):
            if (ix0 + dx, iz0 + dz) in WATER_CELLS:
                return True
    return False


# ---------------------------------------------------------------------------
# Low-level geometry helpers (world coords: wx East, wy Up, wz South)
# ---------------------------------------------------------------------------
def box_w(scene: MapScene, mesh, wx0, wx1, wz0, wz1, y0, y1, mat, skip_bottom=True):
    if wx1 <= wx0 or wz1 <= wz0 or y1 <= y0:
        return
    p0 = scene.to_local(wx0, y0, wz1)
    p1 = scene.to_local(wx1, y1, wz0)
    pmin = (min(p0[0], p1[0]), min(p0[1], p1[1]), min(p0[2], p1[2]))
    pmax = (max(p0[0], p1[0]), max(p0[1], p1[1]), max(p0[2], p1[2]))
    mesh.add_box_world(pmin, pmax, mat, skip_bottom=skip_bottom)


def cyl_w(scene: MapScene, mesh, wx, wz, y0, y1, radius, mat, segs=12, cap_top=True):
    lx, ly, lz0 = scene.to_local(wx, y0, wz)
    _, _, lz1 = scene.to_local(wx, y1, wz)
    mesh.add_cylinder_world(lx, ly, lz0, lz1, radius, mat, segs=segs, cap_top=cap_top, cap_bottom=False)


def cone_w(scene: MapScene, mesh, wx, wz, y0, y1, r0, r1, mat, segs=12, cap_top=True):
    # Cycle 6: shared ring vertices (2*segs side verts + cap centre) instead of 4 fresh verts per quad,
    # cutting GLB vertex count by ~55% on every cone while giving true smooth-shaded facets.
    lx, ly, lz0 = scene.to_local(wx, y0, wz)
    _, _, lz1 = scene.to_local(wx, y1, wz)
    um = max(0.5, mesh.uv_meters)
    rb = []
    rt = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        rb.append(mesh.add_vert(lx + r0 * ca, ly + r0 * sa, lz0))
        rt.append(mesh.add_vert(lx + r1 * ca, ly + r1 * sa, lz1))
    dh = (y1 - y0) / um
    for i in range(segs):
        j = (i + 1) % segs
        chord = 2.0 * r0 * math.sin(math.pi / segs) / um
        u0v, u1v = chord * i, chord * (i + 1)
        mesh.add_face((rb[i], rb[j], rt[j], rt[i]), mat,
                      uvs=[(u0v, 0.0), (u1v, 0.0), (u1v, dh), (u0v, dh)], smooth=True)
    if cap_top and r1 > 0.01:
        c_top = mesh.add_vert(lx, ly, lz1)
        cap_u = (2.0 * r1 * math.sin(math.pi / segs)) / um
        for i in range(segs):
            j = (i + 1) % segs
            mesh.add_face((c_top, rt[i], rt[j]), mat,
                          uvs=[(0.5, 0.5), (cap_u * i, 0.0), (cap_u * (i + 1), 0.0)], smooth=False)


def cyl_ring_w(scene: MapScene, mesh, wx, wz, y0, y1, radius, mat, segs=8, cap_top=True):
    # Cycle 6: shared ring vertices for smooth-shaded rings (saves ~55% verts vs per-quad verts).
    lx, ly, lz0 = scene.to_local(wx, y0, wz)
    _, _, lz1 = scene.to_local(wx, y1, wz)
    um = max(0.5, mesh.uv_meters)
    rb = []
    rt = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        rb.append(mesh.add_vert(lx + radius * ca, ly + radius * sa, lz0))
        rt.append(mesh.add_vert(lx + radius * ca, ly + radius * sa, lz1))
    dh = (y1 - y0) / um
    chord = 2.0 * radius * math.sin(math.pi / segs) / um
    for i in range(segs):
        j = (i + 1) % segs
        u0v, u1v = chord * i, chord * (i + 1)
        mesh.add_face((rb[i], rb[j], rt[j], rt[i]), mat,
                      uvs=[(u0v, 0.0), (u1v, 0.0), (u1v, dh), (u0v, dh)], smooth=True)
    if cap_top:
        c_top = mesh.add_vert(lx, ly, lz1)
        for i in range(segs):
            j = (i + 1) % segs
            mesh.add_face((c_top, rt[i], rt[j]), mat,
                          uvs=[(0.5, 0.5), (chord * i, 0.0), (chord * (i + 1), 0.0)], smooth=False)


def fluted_shaft_w(scene: MapScene, mesh, wx, wz, y0, y1, r_base, r_top, mat, segs=16, flute_depth=0.08):
    """Classical fluted column shaft with alternating flute ribs running vertically."""
    lx, ly, lz0 = scene.to_local(wx, y0, wz)
    _, _, lz1 = scene.to_local(wx, y1, wz)
    rb_idx, rt_idx = [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        r_mul = 1.0 if (i % 2 == 0) else (1.0 - flute_depth)
        rb_idx.append(mesh.add_vert(lx + math.cos(ang) * r_base * r_mul, ly + math.sin(ang) * r_base * r_mul, lz0))
        rt_idx.append(mesh.add_vert(lx + math.cos(ang) * r_top * r_mul, ly + math.sin(ang) * r_top * r_mul, lz1))
    circ = 2.0 * math.pi * r_base / max(0.5, mesh.uv_meters)
    dh = (y1 - y0) / max(0.5, mesh.uv_meters)
    for i in range(segs):
        j = (i + 1) % segs
        u0 = circ * i / segs
        u1 = circ * (i + 1) / segs
        mesh.add_face((rb_idx[i], rb_idx[j], rt_idx[j], rt_idx[i]), mat,
                      uvs=[(u0, 0.0), (u1, 0.0), (u1, dh), (u0, dh)], smooth=True)


def lathe_smooth_w(scene: MapScene, mesh, wx, wz, rings, mat, segs=16, cap_top=True):
    """Revolved dome/spire profile: rings = [(y, radius), ...] bottom to top."""
    lx, ly, _ = scene.to_local(wx, rings[0][0], wz)
    idx_rings = []
    for (yr, rad) in rings:
        _, _, lz = scene.to_local(wx, yr, wz)
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ring.append(mesh.add_vert(lx + math.cos(a) * rad, ly + math.sin(a) * rad, lz))
        idx_rings.append((ring, lz))
    for k in range(len(rings) - 1):
        r0, z0 = idx_rings[k]
        r1, z1 = idx_rings[k + 1]
        dh = (rings[k + 1][0] - rings[k][0]) / max(0.5, mesh.uv_meters)
        for i in range(segs):
            j = (i + 1) % segs
            u0 = (i / segs) * 2.0
            u1 = ((i + 1) / segs) * 2.0
            mesh.add_face((r0[i], r0[j], r1[j], r1[i]), mat,
                          uvs=[(u0, 0.0), (u1, 0.0), (u1, dh), (u0, dh)], smooth=True)
    if cap_top:
        top_ring, top_z = idx_rings[-1]
        _, _, lz_c = scene.to_local(wx, rings[-1][0], wz)
        c_idx = mesh.add_vert(lx, ly, lz_c)
        for i in range(segs):
            j = (i + 1) % segs
            mesh.add_face((c_idx, top_ring[i], top_ring[j]), mat, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])


def prism_roof_w(scene: MapScene, mesh, wx0, wx1, wz0, wz1, eave_y, ridge_y, mat, ridge_axis="z", overhang=0.45):
    x0, x1 = wx0 - overhang, wx1 + overhang
    z0, z1 = wz0 - overhang, wz1 + overhang
    A = scene.to_local(x0, eave_y, z0)
    B = scene.to_local(x1, eave_y, z0)
    C = scene.to_local(x1, eave_y, z1)
    D = scene.to_local(x0, eave_y, z1)
    if ridge_axis == "z":
        xm = 0.5 * (x0 + x1)
        R0 = scene.to_local(xm, ridge_y, z0)
        R1 = scene.to_local(xm, ridge_y, z1)
        mesh.add_quad_auto_uv(A, D, R1, R0, mat)
        mesh.add_quad_auto_uv(B, R0, R1, C, mat)
        mesh.add_tri_world(A, R0, B, mat)
        mesh.add_tri_world(D, C, R1, mat)
    else:
        zm = 0.5 * (z0 + z1)
        R0 = scene.to_local(x0, ridge_y, zm)
        R1 = scene.to_local(x1, ridge_y, zm)
        mesh.add_quad_auto_uv(A, B, R1, R0, mat)
        mesh.add_quad_auto_uv(D, R0, R1, C, mat)
        mesh.add_tri_world(A, R0, D, mat)
        mesh.add_tri_world(B, C, R1, mat)


def hip_roof_w(scene: MapScene, mesh, wx0, wx1, wz0, wz1, eave_y, ridge_y, mat, ridge_axis="z", overhang=0.35):
    x0, x1 = wx0 - overhang, wx1 + overhang
    z0, z1 = wz0 - overhang, wz1 + overhang
    A = scene.to_local(x0, eave_y, z0)
    B = scene.to_local(x1, eave_y, z0)
    C = scene.to_local(x1, eave_y, z1)
    D = scene.to_local(x0, eave_y, z1)
    if ridge_axis == "z":
        inset = min((z1 - z0) * 0.25, (x1 - x0) * 0.45)
        xm = 0.5 * (x0 + x1)
        R0 = scene.to_local(xm, ridge_y, z0 + inset)
        R1 = scene.to_local(xm, ridge_y, z1 - inset)
        mesh.add_quad_auto_uv(A, D, R1, R0, mat)
        mesh.add_quad_auto_uv(B, R0, R1, C, mat)
        mesh.add_tri_world(A, R0, B, mat)
        mesh.add_tri_world(D, C, R1, mat)
    else:
        inset = min((x1 - x0) * 0.25, (z1 - z0) * 0.45)
        zm = 0.5 * (z0 + z1)
        R0 = scene.to_local(x0 + inset, ridge_y, zm)
        R1 = scene.to_local(x1 - inset, ridge_y, zm)
        mesh.add_quad_auto_uv(A, B, R1, R0, mat)
        mesh.add_quad_auto_uv(D, R0, R1, C, mat)
        mesh.add_tri_world(A, R0, D, mat)
        mesh.add_tri_world(B, C, R1, mat)


# ---------------------------------------------------------------------------
# Oriented triangle/quad helpers + classical window & pediment builders
# ---------------------------------------------------------------------------
def _dot3(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _norm3_local(a, b, c):
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    return (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)


def tri_out_l(mesh, p0, p1, p2, mat, nrm=None, smooth=False):
    if nrm is not None and _dot3(_norm3_local(p0, p1, p2), nrm) < 0.0:
        p1, p2 = p2, p1
    mesh.add_tri_world(p0, p1, p2, mat, smooth=smooth)


def quad_out_l(mesh, p0, p1, p2, p3, mat, nrm=None):
    if nrm is not None and _dot3(_norm3_local(p0, p1, p2), nrm) < 0.0:
        p1, p3 = p3, p1
    mesh.add_quad_auto_uv(p0, p1, p2, p3, mat)


def _nrm_local_axis(face_axis, outward, tilt_up=0.0):
    """Outward normal in Blender local coords (X=East, Y=North, Z=Up)."""
    if face_axis == "X":
        return (float(outward) * (1.0 - 0.3 * abs(tilt_up)), 0.0, tilt_up)
    return (0.0, -float(outward) * (1.0 - 0.3 * abs(tilt_up)), tilt_up)


def _wall_pt(wall_coord, outward, face_axis, d, y, u):
    if face_axis == "X":
        return (wall_coord + outward * d, y, u)
    return (u, y, wall_coord + outward * d)


def add_window_pediment(scene, mesh, face_axis, wall_coord, outward, center, y0, half_w, height, depth_out, mat="wih_sandstone_trim"):
    """3D triangular classical window pediment projecting from wall."""
    def lp(d, y, u):
        return scene.to_local(*_wall_pt(wall_coord, outward, face_axis, d, y, u))
    d_out = float(depth_out)
    pL = lp(d_out, y0, center - half_w)
    pR = lp(d_out, y0, center + half_w)
    pA = lp(d_out, y0 + height, center)
    bL = lp(0.0, y0, center - half_w)
    bA = lp(0.0, y0 + height, center)
    bR = lp(0.0, y0, center + half_w)
    n_front = _nrm_local_axis(face_axis, outward, 0.0)
    n_up = _nrm_local_axis(face_axis, outward, 0.7)
    tri_out_l(mesh, pL, pR, pA, mat, n_front)
    quad_out_l(mesh, pL, pA, bA, bL, mat, n_up)
    quad_out_l(mesh, pA, pR, bR, bA, mat, n_up)
    quad_out_l(mesh, pL, bL, bR, pR, mat, (0.0, 0.0, -1.0))


def add_structural_pediment(scene, mesh, face_axis, wall_coord, outward, u0, u1, eave_y, height, depth_out,
                            mat_face="wih_sandstone_pale", mat_roof="palace_roof_slate_mat",
                            mat_raking="wih_sandstone_trim"):
    """Large classical portico/frontispiece pediment with inset tympanum and raking cornice."""
    center = 0.5 * (u0 + u1)
    half_w = 0.5 * (u1 - u0)

    def lp(d, y, u):
        return scene.to_local(*_wall_pt(wall_coord, outward, face_axis, d, y, u))

    d_out = float(depth_out)
    n_front = _nrm_local_axis(face_axis, outward, 0.0)
    n_up = _nrm_local_axis(face_axis, outward, 0.7)
    # Outer front tympanum triangle
    pL = lp(d_out, eave_y, u0); pR = lp(d_out, eave_y, u1); pA = lp(d_out, eave_y + height, center)
    tri_out_l(mesh, pL, pR, pA, mat_face, n_front)
    # Slate roof slopes (two quads from front edge to back wall)
    bL = lp(0.0, eave_y, u0); bR = lp(0.0, eave_y, u1); bA = lp(0.0, eave_y + height, center)
    quad_out_l(mesh, pL, pA, bA, bL, mat_roof, n_up)
    quad_out_l(mesh, pA, pR, bR, bA, mat_roof, n_up)
    # Back triangle hidden against building (emit for completeness)
    tri_out_l(mesh, bL, bR, bA, mat_face, _nrm_local_axis(face_axis, -outward, 0.0))
    # Inset ornate tympanum field
    ins = 0.55
    i0, i1 = u0 + ins, u1 - ins
    iy0 = eave_y + 0.16
    ih = max(0.45, height - 0.62)
    ic = 0.5 * (i0 + i1)
    ipL = lp(d_out + 0.06, iy0, i0); ipR = lp(d_out + 0.06, iy0, i1); ipA = lp(d_out + 0.06, iy0 + ih, ic)
    tri_out_l(mesh, ipL, ipR, ipA, mat_raking, n_front)
    # Raking cornice bars along both roof slopes (proud stone edge strips)
    for (ua, ub) in ((u0, center), (center, u1)):
        # Lower edge points along slope
        a0 = lp(d_out + 0.04, eave_y - 0.10 if ua == u0 else eave_y + height - 0.10, ua)
        a1 = lp(d_out + 0.04, eave_y + height - 0.10 if ua == u0 else eave_y - 0.10, ub)
        a2 = lp(d_out + 0.04, eave_y + height + 0.16 if ua == u0 else eave_y + 0.16, ub)
        a3 = lp(d_out + 0.04, eave_y + 0.16 if ua == u0 else eave_y + height + 0.16, ua)
        # Expand slightly outward along slope normal
        quad_out_l(mesh, a0, a1, a2, a3, mat_raking, n_front)
    # Horizontal base cornice bar
    _box_proj(scene, mesh, face_axis, wall_coord, outward, u0 - 0.18, u1 + 0.18, eave_y - 0.18, eave_y + 0.08, -0.04, d_out + 0.10, mat_raking, skip_bottom=False)


def _wall_quad_w(scene, mesh, face_axis, wall_coord, outward, u0, u1, y0, y1, d, mat):
    """Single meter-UV wall-plane quad (used for flush window glass: 4 verts instead of a 16-vert box)."""
    p_bl = scene.to_local(*_wall_pt(wall_coord, outward, face_axis, d, y0, u0))
    p_br = scene.to_local(*_wall_pt(wall_coord, outward, face_axis, d, y0, u1))
    p_tr = scene.to_local(*_wall_pt(wall_coord, outward, face_axis, d, y1, u1))
    p_tl = scene.to_local(*_wall_pt(wall_coord, outward, face_axis, d, y1, u0))
    nrm = _nrm_local_axis(face_axis, outward, 0.0)
    if _dot3(_norm3_local(p_bl, p_br, p_tr), nrm) < 0.0:
        pts = (p_bl, p_tl, p_tr, p_br)
    else:
        pts = (p_bl, p_br, p_tr, p_tl)
    um = max(0.5, mesh.uv_meters)
    uu = abs(u1 - u0) / um
    vv = (y1 - y0) / um
    idxs = [mesh.add_vert(*p) for p in pts]
    mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (uu, 0.0), (uu, vv), (0.0, vv)], smooth=False)


def _box_proj(scene, mesh, face_axis, wall_coord, outward, u0, u1, y0, y1, d0, d1, mat, skip_bottom=True, skip_top=False):
    ca = wall_coord + outward * d0
    cb = wall_coord + outward * d1
    if d0 > 0.055:
        # Freestanding projection: emit full box
        da, db = (ca, cb) if ca <= cb else (cb, ca)
        if face_axis == "X":
            box_w(scene, mesh, da, db, u0, u1, y0, y1, mat, skip_bottom=skip_bottom)
        else:
            box_w(scene, mesh, u0, u1, da, db, y0, y1, mat, skip_bottom=skip_bottom)
        return
    # Wall-attached projection: back face (at d0) is buried inside wall -> emit only visible faces
    c_in, c_out = ca, cb

    def q(pts_w, nrm_l):
        lpts = [scene.to_local(*pp) for pp in pts_w]
        quad_out_l(mesh, lpts[0], lpts[1], lpts[2], lpts[3], mat, nrm_l)

    if face_axis == "X":
        xin, xout = c_in, c_out
        q([(xout, y0, u0), (xout, y0, u1), (xout, y1, u1), (xout, y1, u0)], (float(outward), 0.0, 0.0))
        q([(xin, y0, u0), (xout, y0, u0), (xout, y1, u0), (xin, y1, u0)], (0.0, 1.0, 0.0))
        q([(xin, y0, u1), (xout, y0, u1), (xout, y1, u1), (xin, y1, u1)], (0.0, -1.0, 0.0))
        if not skip_top:
            q([(xin, y1, u0), (xout, y1, u0), (xout, y1, u1), (xin, y1, u1)], (0.0, 0.0, 1.0))
        if not skip_bottom:
            q([(xin, y0, u0), (xout, y0, u0), (xout, y0, u1), (xin, y0, u1)], (0.0, 0.0, -1.0))
    else:
        zin, zout = c_in, c_out
        q([(u0, y0, zout), (u1, y0, zout), (u1, y1, zout), (u0, y1, zout)], (0.0, -float(outward), 0.0))
        q([(u0, y0, zin), (u0, y0, zout), (u0, y1, zout), (u0, y1, zin)], (-1.0, 0.0, 0.0))
        q([(u1, y0, zin), (u1, y0, zout), (u1, y1, zout), (u1, y1, zin)], (1.0, 0.0, 0.0))
        if not skip_top:
            q([(u0, y1, zin), (u0, y1, zout), (u1, y1, zout), (u1, y1, zin)], (0.0, 0.0, 1.0))
        if not skip_bottom:
            q([(u0, y0, zin), (u0, y0, zout), (u1, y0, zout), (u1, y0, zin)], (0.0, 0.0, -1.0))


def add_classical_windows(scene, mesh, face_axis, wall_coord, outward, start, end, n_bays, y_levels,
                          win_w=2.15, win_h=3.25, pediment_levels=None, arch_top=False,
                          glass_mat="glass_palace_mat", frame_mat="wih_sandstone_trim",
                          surround_mat="wih_sandstone_pale", pilasters=False, transom=True):
    """Tall neoclassical sandstone-surrounded windows with optional triangular pediments & pilasters.

    face_axis: 'X' -> wall at x=wall_coord extending along z (start..end); 'Z' -> wall at z=wall_coord along x.
    outward: +1 or -1 along face_axis.
    """
    if n_bays <= 0 or end <= start:
        return
    ped_levels = list(pediment_levels or [])
    span = (end - start) / float(n_bays)
    # Optional engaged pilasters at bay divisions
    if pilasters and n_bays >= 2:
        py0 = min(y_levels) - 0.35
        py1 = max(y_levels) + win_h + 0.45
        for i in range(1, n_bays):
            up = start + span * i
            _box_proj(scene, mesh, face_axis, wall_coord, outward, up - 0.24, up + 0.24, py0, py1, -0.05, 0.16, frame_mat, skip_bottom=True)
    for y in y_levels:
        want_ped = any(abs(y - pl) < 0.15 for pl in ped_levels)
        for i in range(n_bays):
            c = start + span * (i + 0.5)
            u0, u1 = c - win_w * 0.5, c + win_w * 0.5
            # Glass pane (Cycle 6: single wall-plane quad at the old box front face -> 4 verts instead of 16)
            _wall_quad_w(scene, mesh, face_axis, wall_coord, outward, u0, u1, y, y + win_h, 0.085, glass_mat)
            # Stone jambs (Cycle 6: top faces hidden beneath lintel -> skip_top saves 8 verts/window)
            _box_proj(scene, mesh, face_axis, wall_coord, outward, u0 - 0.24, u0, y, y + win_h, 0.0, 0.20, surround_mat, skip_bottom=True, skip_top=True)
            _box_proj(scene, mesh, face_axis, wall_coord, outward, u1, u1 + 0.24, y, y + win_h, 0.0, 0.20, surround_mat, skip_bottom=True, skip_top=True)
            # Sill & lintel
            _box_proj(scene, mesh, face_axis, wall_coord, outward, u0 - 0.30, u1 + 0.30, y - 0.20, y + 0.02, 0.0, 0.30, frame_mat, skip_bottom=False)
            _box_proj(scene, mesh, face_axis, wall_coord, outward, u0 - 0.28, u1 + 0.28, y + win_h, y + win_h + 0.24, 0.0, 0.27, frame_mat, skip_bottom=True)
            # Mullion & transom (mullion top hidden under lintel)
            _box_proj(scene, mesh, face_axis, wall_coord, outward, c - 0.07, c + 0.07, y, y + win_h, 0.03, 0.13, frame_mat, skip_bottom=True, skip_top=True)
            if transom:
                yt = y + win_h * 0.58
                _box_proj(scene, mesh, face_axis, wall_coord, outward, u0, u1, yt - 0.06, yt + 0.06, 0.03, 0.12, frame_mat, skip_bottom=True)
            if arch_top:
                # Cycle 6: keystone retained; redundant header strip (duplicated the lintel) removed
                _box_proj(scene, mesh, face_axis, wall_coord, outward, c - 0.34, c + 0.34, y + win_h + 0.24, y + win_h + 0.62, 0.0, 0.24, frame_mat, skip_bottom=True, skip_top=True)
            if want_ped:
                add_window_pediment(scene, mesh, face_axis, wall_coord, outward, c,
                                    y + win_h + 0.24, win_w * 0.5 + 0.30, 0.68, 0.32, mat=frame_mat)


def add_balustrade(scene: MapScene, mesh, wx0, wx1, wz0, wz1, base_y, height=1.15, mat="wih_sandstone_trim", spacing=3.6):
    """Lightweight architectural stone balustrade (bottom/top rails + spaced piers)."""
    bw = 0.28
    box_w(scene, mesh, wx0, wx1, wz0, wz0 + bw, base_y + height - 0.22, base_y + height, mat, skip_bottom=False)
    box_w(scene, mesh, wx0, wx1, wz1 - bw, wz1, base_y + height - 0.22, base_y + height, mat, skip_bottom=False)
    box_w(scene, mesh, wx0, wx0 + bw, wz0 + bw, wz1 - bw, base_y + height - 0.22, base_y + height, mat, skip_bottom=False)
    box_w(scene, mesh, wx1 - bw, wx1, wz0 + bw, wz1 - bw, base_y + height - 0.22, base_y + height, mat, skip_bottom=False)
    box_w(scene, mesh, wx0, wx1, wz0, wz0 + bw, base_y, base_y + 0.20, mat, skip_bottom=False)
    box_w(scene, mesh, wx0, wx1, wz1 - bw, wz1, base_y, base_y + 0.20, mat, skip_bottom=False)
    box_w(scene, mesh, wx0, wx0 + bw, wz0 + bw, wz1 - bw, base_y, base_y + 0.20, mat, skip_bottom=False)
    box_w(scene, mesh, wx1 - bw, wx1, wz0 + bw, wz1 - bw, base_y, base_y + 0.20, mat, skip_bottom=False)
    nz = max(2, int(round((wz1 - wz0) / spacing)))
    for i in range(nz + 1):
        z = wz0 + (wz1 - wz0) * i / nz
        box_w(scene, mesh, wx0, wx0 + bw, z - 0.14, z + 0.14, base_y + 0.20, base_y + height - 0.22, mat, skip_bottom=True)
        box_w(scene, mesh, wx1 - bw, wx1, z - 0.14, z + 0.14, base_y + 0.20, base_y + height - 0.22, mat, skip_bottom=True)
    nx = max(2, int(round((wx1 - wx0) / spacing)))
    for i in range(nx + 1):
        x = wx0 + (wx1 - wx0) * i / nx
        box_w(scene, mesh, x - 0.14, x + 0.14, wz0, wz0 + bw, base_y + 0.20, base_y + height - 0.22, mat, skip_bottom=True)
        box_w(scene, mesh, x - 0.14, x + 0.14, wz1 - bw, wz1, base_y + 0.20, base_y + height - 0.22, mat, skip_bottom=True)


def add_urn_pedestal(scene: MapScene, mesh, wx, wz, base_y, mat="wih_sandstone_trim", scale=1.0):
    """Classical stone pedestal + carved urn finial, grounded with buried plinth."""
    s = float(scale)
    box_w(scene, mesh, wx - 0.62 * s, wx + 0.62 * s, wz - 0.62 * s, wz + 0.62 * s, base_y - 0.40, base_y + 0.28 * s, mat, skip_bottom=False)
    box_w(scene, mesh, wx - 0.46 * s, wx + 0.46 * s, wz - 0.46 * s, wz + 0.46 * s, base_y + 0.28 * s, base_y + 1.25 * s, mat, skip_bottom=False)
    box_w(scene, mesh, wx - 0.58 * s, wx + 0.58 * s, wz - 0.58 * s, wz + 0.58 * s, base_y + 1.25 * s, base_y + 1.48 * s, mat, skip_bottom=False)
    cone_w(scene, mesh, wx, wz, base_y + 1.48 * s, base_y + 1.88 * s, 0.28 * s, 0.44 * s, mat, segs=10)
    cone_w(scene, mesh, wx, wz, base_y + 1.88 * s, base_y + 2.38 * s, 0.44 * s, 0.16 * s, mat, segs=10)
    cyl_w(scene, mesh, wx, wz, base_y + 2.38 * s, base_y + 2.62 * s, 0.12 * s, mat, segs=8)


def add_gravel_path(scene: MapScene, pts_xz, width=4.2, mat="park_gravel_mat", skirt=0.22):
    """Terrain-conforming path ribbon strictly clear of asphalt."""
    mesh = scene.mesh
    if len(pts_xz) < 2:
        return
    half = width * 0.5
    left_pts, right_pts = [], []
    for i, (wx, wz) in enumerate(pts_xz):
        if i == 0:
            dx, dz = pts_xz[1][0] - wx, pts_xz[1][1] - wz
        elif i == len(pts_xz) - 1:
            dx, dz = wx - pts_xz[i - 1][0], wz - pts_xz[i - 1][1]
        else:
            dx, dz = pts_xz[i + 1][0] - pts_xz[i - 1][0], pts_xz[i + 1][1] - pts_xz[i - 1][1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        left_pts.append((wx + nx * half, wz + nz * half))
        right_pts.append((wx - nx * half, wz - nz * half))
    for i in range(len(pts_xz) - 1):
        l0, l1 = left_pts[i], left_pts[i + 1]
        r0, r1 = right_pts[i], right_pts[i + 1]
        if scene.is_asphalt(pts_xz[i][0], pts_xz[i][1]) or scene.is_asphalt(pts_xz[i + 1][0], pts_xz[i + 1][1]):
            continue
        yl0 = scene.ground_y(l0[0], l0[1]) + 0.04
        yl1 = scene.ground_y(l1[0], l1[1]) + 0.04
        yr0 = scene.ground_y(r0[0], r0[1]) + 0.04
        yr1 = scene.ground_y(r1[0], r1[1]) + 0.04
        p_l0 = scene.to_local(l0[0], yl0, l0[1])
        p_l1 = scene.to_local(l1[0], yl1, l1[1])
        p_r1 = scene.to_local(r1[0], yr1, r1[1])
        p_r0 = scene.to_local(r0[0], yr0, r0[1])
        mesh.add_quad_auto_uv(p_l0, p_r0, p_r1, p_l1, mat, force_up=True)


def add_stone_wall_ribbon(scene: MapScene, pts_xz, height=1.4, thickness=0.75, mat="stone_wall_de", bury=1.2):
    """Terrain-conforming stone retaining wall / low edging curb along world polyline."""
    mesh = scene.mesh
    half = thickness * 0.5
    left_pts, right_pts = [], []
    for i, (wx, wz) in enumerate(pts_xz):
        if i == 0:
            dx, dz = pts_xz[1][0] - wx, pts_xz[1][1] - wz
        elif i == len(pts_xz) - 1:
            dx, dz = wx - pts_xz[i - 1][0], wz - pts_xz[i - 1][1]
        else:
            dx, dz = pts_xz[i + 1][0] - pts_xz[i - 1][0], pts_xz[i + 1][1] - pts_xz[i - 1][1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        left_pts.append((wx + nx * half, wz + nz * half))
        right_pts.append((wx - nx * half, wz - nz * half))
    for i in range(len(pts_xz) - 1):
        if scene.is_asphalt(pts_xz[i][0], pts_xz[i][1]) or scene.is_asphalt(pts_xz[i + 1][0], pts_xz[i + 1][1]):
            continue
        l0, l1 = left_pts[i], left_pts[i + 1]
        r0, r1 = right_pts[i], right_pts[i + 1]
        ya0 = scene.ground_y(pts_xz[i][0], pts_xz[i][1]) - bury
        ya1 = scene.ground_y(pts_xz[i + 1][0], pts_xz[i + 1][1]) - bury
        yb0 = ya0 + bury + height
        yb1 = ya1 + bury + height
        p_l0a = scene.to_local(l0[0], ya0, l0[1]); p_l1a = scene.to_local(l1[0], ya1, l1[1])
        p_l0b = scene.to_local(l0[0], yb0, l0[1]); p_l1b = scene.to_local(l1[0], yb1, l1[1])
        p_r0a = scene.to_local(r0[0], ya0, r0[1]); p_r1a = scene.to_local(r1[0], ya1, r1[1])
        p_r0b = scene.to_local(r0[0], yb0, r0[1]); p_r1b = scene.to_local(r1[0], yb1, r1[1])
        mesh.add_quad_auto_uv(p_l0b, p_l1b, p_r1b, p_r0b, mat, force_up=True)
        mesh.add_quad_auto_uv(p_l0a, p_l1a, p_l1b, p_l0b, mat)
        mesh.add_quad_auto_uv(p_r0b, p_r1b, p_r1a, p_r0a, mat)


def add_boxwood_hedge_poly(scene: MapScene, pts_xz, height=0.78, width=0.56, seed=1, segment_len=8.0, card_step=2.2):
    """Compact clipped Baroque boxwood hedge: terrain-conforming beveled solid core + sparse botanical leaf cards.

    ~30x fewer vertices than dense add_hedge while preserving crisp formal garden parterre look and
    alphaMode=MASK organic leaf silhouette accents.
    """
    mesh = scene.mesh
    pts = list(pts_xz)
    if len(pts) < 2:
        return
    if math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) > 1e-3:
        pts.append(pts[0])
    half = float(width) * 0.5
    hr = float(height)
    card_dist = 0.0
    rng_seed = int(seed)

    def station_pts(px, pz, nx, nz):
        gy = scene.ground_y(px, pz)
        b = gy - 0.30
        t = gy + hr
        th = t - 0.11
        cw = half - 0.14
        return [
            scene.to_local(px + nx * half, b, pz + nz * half),
            scene.to_local(px - nx * half, b, pz - nz * half),
            scene.to_local(px - nx * half, th, pz - nz * half),
            scene.to_local(px - nx * cw, t, pz - nz * cw),
            scene.to_local(px + nx * cw, t, pz + nz * cw),
            scene.to_local(px + nx * half, th, pz + nz * half),
        ]

    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        seg_len = math.hypot(bx - ax, bz - az)
        if seg_len < 1e-3:
            continue
        n_sub = max(1, int(math.ceil(seg_len / segment_len)))
        ux, uz = (bx - ax) / seg_len, (bz - az) / seg_len
        nx, nz = -uz, ux
        # Local outward normal basis: (world_x, -world_z, up_z)
        n_p = (nx, -nz, 0.0)
        n_m = (-nx, nz, 0.0)
        n_pb = (nx, -nz, 0.75)
        n_mb = (-nx, nz, 0.75)
        n_top = (0.0, 0.0, 1.0)
        for k in range(n_sub):
            t0 = k / n_sub
            t1 = (k + 1) / n_sub
            ov = 0.035
            p0x, p0z = ax + (bx - ax) * t0 - ux * ov, az + (bz - az) * t0 - uz * ov
            p1x, p1z = ax + (bx - ax) * t1 + ux * ov, az + (bz - az) * t1 + uz * ov
            q0 = station_pts(p0x, p0z, nx, nz)
            q1 = station_pts(p1x, p1z, nx, nz)
            # Emit 5 exterior faces of beveled clipped hedge (side-, bevel-, top, bevel+, side+)
            quad_out_l(mesh, q0[1], q1[1], q1[2], q0[2], "boxwood_hedge_mat", n_m)
            quad_out_l(mesh, q0[2], q1[2], q1[3], q0[3], "boxwood_hedge_mat", n_mb)
            quad_out_l(mesh, q0[3], q1[3], q1[4], q0[4], "boxwood_hedge_mat", n_top)
            quad_out_l(mesh, q0[4], q1[4], q1[5], q0[5], "boxwood_hedge_mat", n_pb)
            quad_out_l(mesh, q0[5], q1[5], q1[0], q0[0], "boxwood_hedge_mat", n_p)
            # End caps for closed loop corners / starts
            if k == 0 or k == n_sub - 1:
                if k == 0:
                    tng = (-ux, uz, 0.0)
                    quad_out_l(mesh, q0[0], q0[1], q0[2], q0[5], "boxwood_hedge_mat", tng)
                if k == n_sub - 1:
                    tng = (ux, -uz, 0.0)
                    quad_out_l(mesh, q1[1], q1[0], q1[5], q1[2], "boxwood_hedge_mat", tng)
        # Sparse organic leaf cards along top crown every ~card_step meters
        n_cards = max(1, int(round(seg_len / card_step)))
        for k in range(n_cards):
            tc = (k + 0.5) / n_cards
            px = ax + (bx - ax) * tc
            pz = az + (bz - az) * tc
            gy = scene.ground_y(px, pz)
            c_loc = scene.to_local(px, gy + hr + 0.02, pz)
            ang = (rng_seed * 1.7 + i * 2.3 + k * 1.1) % math.tau
            ca, sa = math.cos(ang), math.sin(ang)
            u_vec = (ca * 0.93, sa * 0.93, 0.26)
            v_vec = (-sa * 0.90, ca * 0.90, 0.22)
            scene.add_foliage_card(c_loc, u_vec, v_vec, 0.44, 0.34, mat_name="BotanicalLeafMaskDE")


def add_terrain_paved_slab(scene: MapScene, x0, x1, z0, z1, mat, lift=0.06, base_y=None, cell=4.0):
    """Watertight terrain-conforming paved slab with buried perimeter skirt (0 levitation)."""
    mesh = scene.mesh
    nx = max(2, int(math.ceil((x1 - x0) / cell)) + 1)
    nz = max(2, int(math.ceil((z1 - z0) / cell)) + 1)
    xs = [x0 + (x1 - x0) * i / (nx - 1) for i in range(nx)]
    zs = [z0 + (z1 - z0) * j / (nz - 1) for j in range(nz)]
    grid_l = [[None] * nz for _ in range(nx)]
    min_gy = 1e9
    for i, wx in enumerate(xs):
        for j, wz in enumerate(zs):
            gy = scene.ground_y(wx, wz)
            if gy < min_gy:
                min_gy = gy
            grid_l[i][j] = (wx, gy + lift, wz)
    if base_y is None:
        base_y = min_gy - 1.4
    # Top grid quads
    for i in range(nx - 1):
        for j in range(nz - 1):
            a = scene.to_local(*grid_l[i][j])
            b = scene.to_local(*grid_l[i + 1][j])
            c = scene.to_local(*grid_l[i + 1][j + 1])
            d = scene.to_local(*grid_l[i][j + 1])
            quad_out_l(mesh, a, b, c, d, mat, (0.0, 0.0, 1.0))
    # Perimeter skirt quads down to base_y (shares top grid vertices -> single grounded component)
    cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)

    def emit_skirt(pa, pb):
        la = scene.to_local(*pa)
        lb = scene.to_local(*pb)
        ba = scene.to_local(pa[0], base_y, pa[2])
        bb = scene.to_local(pb[0], base_y, pb[2])
        mx, mz = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[2] + pb[2])
        dx, dz = mx - cx, mz - cz
        # local normal: X=East dx, Y=North = -dz, Z=0
        nrm_l = (dx, -dz, 0.0)
        quad_out_l(mesh, la, lb, bb, ba, mat, nrm_l)

    for j in range(nz - 1):
        emit_skirt(grid_l[0][j], grid_l[0][j + 1])
        emit_skirt(grid_l[nx - 1][j], grid_l[nx - 1][j + 1])
    for i in range(nx - 1):
        emit_skirt(grid_l[i][0], grid_l[i + 1][0])
        emit_skirt(grid_l[i][nz - 1], grid_l[i + 1][nz - 1])


def add_roof_dormer(scene, mesh, wx, wz, eave_y, face_axis="X", outward=1, mat_wall="wih_sandstone_pale", mat_roof="palace_roof_slate_mat", glass_mat="glass_palace_mat"):
    """Compact classical gabled roof dormer (3D protruding dormer with glass, pediment & slate hood)."""
    if face_axis == "X":
        # window faces +x (East) if outward=1 else -x (West)
        x0 = wx - outward * 1.15
        x1 = wx + outward * 0.35
        box_w(scene, mesh, min(x0, x1), max(x0, x1), wz - 1.15, wz + 1.15, eave_y, eave_y + 2.15, mat_wall, skip_bottom=False)
        # Dark glass pane
        gx0 = wx + outward * 0.28
        box_w(scene, mesh, min(gx0, gx0 + outward * 0.10), max(gx0, gx0 + outward * 0.10), wz - 0.68, wz + 0.68, eave_y + 0.55, eave_y + 1.85, glass_mat)
        # Slate gable roof hood
        rx0 = wx - outward * 1.45
        rx1 = wx + outward * 0.62
        rf_y0, rf_y1 = min(rx0, rx1), max(rx0, rx1)
        prism_roof_w(scene, mesh, rf_y0, rf_y1, wz - 1.35, wz + 1.35, eave_y + 2.10, eave_y + 3.15, mat_roof, ridge_axis="X", overhang=0.0)
        # Small pediment front cap
        if outward > 0:
            add_structural_pediment(scene, mesh, "X", max(x0, x1), 1, wz - 1.15, wz + 1.15, eave_y + 2.10, 0.62, 0.08, mat_wall, mat_roof, mat_wall)
        else:
            add_structural_pediment(scene, mesh, "X", min(x0, x1), -1, wz - 1.15, wz + 1.15, eave_y + 2.10, 0.62, 0.08, mat_wall, mat_roof, mat_wall)
    else:
        # window faces +z (South) if outward=1 else -z (North)
        z0 = wz - outward * 1.15
        z1 = wz + outward * 0.35
        box_w(scene, mesh, wx - 1.15, wx + 1.15, min(z0, z1), max(z0, z1), eave_y, eave_y + 2.15, mat_wall, skip_bottom=False)
        gz0 = wz + outward * 0.28
        box_w(scene, mesh, wx - 0.68, wx + 0.68, min(gz0, gz0 + outward * 0.10), max(gz0, gz0 + outward * 0.10), eave_y + 0.55, eave_y + 1.85, glass_mat)
        rz0 = wz - outward * 1.45
        rz1 = wz + outward * 0.62
        rf_z0, rf_z1 = min(rz0, rz1), max(rz0, rz1)
        prism_roof_w(scene, mesh, wx - 1.35, wx + 1.35, rf_z0, rf_z1, eave_y + 2.10, eave_y + 3.15, mat_roof, ridge_axis="Z", overhang=0.0)
        if outward > 0:
            add_structural_pediment(scene, mesh, "Z", max(z0, z1), 1, wx - 1.15, wx + 1.15, eave_y + 2.10, 0.62, 0.08, mat_wall, mat_roof, mat_wall)
        else:
            add_structural_pediment(scene, mesh, "Z", min(z0, z1), -1, wx - 1.15, wx + 1.15, eave_y + 2.10, 0.62, 0.08, mat_wall, mat_roof, mat_wall)


def add_roof_chimney(scene, mesh, wx, wz, base_y, top_y, mat="wih_sandstone_rustic", cap_mat="wih_sandstone_trim"):
    box_w(scene, mesh, wx - 0.55, wx + 0.55, wz - 0.55, wz + 0.55, base_y, top_y, mat, skip_bottom=False)
    box_w(scene, mesh, wx - 0.72, wx + 0.72, wz - 0.72, wz + 0.72, top_y, top_y + 0.24, cap_mat, skip_bottom=False)
    for dx in (-0.28, 0.28):
        cyl_w(scene, mesh, wx + dx, wz, top_y + 0.24, top_y + 0.62, 0.15, "wih_sandstone_dark", segs=8)


def add_mixed_native_tree(sc, tx, tz, species, scale, placed, min_sep=9.0):
    """Register native mixed-species tree (>= 11 m tall) with spacing, asphalt & live COVER_WATER check."""
    if sc.is_asphalt(tx, tz):
        return False
    if is_water_near(tx, tz, 3.2):
        return False
    if any(math.hypot(tx - px, tz - pz) < min_sep for px, pz in placed):
        return False
    entry = sc.add_tree((tx, tz), species=species, scale=scale, yaw_deg=(tx * 17 + tz * 7) % 360)
    entry["species"] = species
    placed.append((tx, tz))
    return True


# ---------------------------------------------------------------------------
# Cycle 3 classical architectural & Baroque garden ornament helpers
# ---------------------------------------------------------------------------
def add_quoin_corner(scene, mesh, cx, cz, y0, y1, dx_in, dz_in, n_stones=8, thick=0.24, proud=0.16,
                     long_arm=0.78, mat="wih_quoin_mat"):
    """Alternating long-short corner quoin stones wrapping a classical building corner.
    (dx_in, dz_in) point into the building interior along X and Z.
    """
    h_stone = (y1 - y0) / float(n_stones)
    for k in range(n_stones):
        sy0 = y0 + k * h_stone + 0.025
        sy1 = y0 + (k + 1) * h_stone - 0.025
        # X range across corner
        if dx_in < 0:
            xa, xb = cx - thick, cx + proud
        else:
            xa, xb = cx - proud, cx + thick
        # Z range across corner
        if dz_in < 0:
            za, zb = cz - thick, cz + proud
        else:
            za, zb = cz - proud, cz + thick
        if k % 2 == 0:
            # Long stone along Z axis
            if dz_in > 0:
                zb += long_arm
            else:
                za -= long_arm
        else:
            # Long stone along X axis
            if dx_in > 0:
                xb += long_arm
            else:
                xa -= long_arm
        # Compact corner stone: only the two outer faces + top face are visible from the street/courtyard
        sx = -1.0 if dx_in > 0 else 1.0
        sz = -1.0 if dz_in > 0 else 1.0
        xout = xb if sx > 0 else xa
        zout = zb if sz > 0 else za
        lpts = [scene.to_local(*pp) for pp in (
            (xout, sy0, za), (xout, sy0, zb), (xout, sy1, zb), (xout, sy1, za)
        )]
        quad_out_l(mesh, lpts[0], lpts[1], lpts[2], lpts[3], mat, (sx, 0.0, 0.0))
        lpts = [scene.to_local(*pp) for pp in (
            (xa, sy0, zout), (xb, sy0, zout), (xb, sy1, zout), (xa, sy1, zout)
        )]
        quad_out_l(mesh, lpts[0], lpts[1], lpts[2], lpts[3], mat, (0.0, -sz, 0.0))
        lpts = [scene.to_local(*pp) for pp in (
            (xa, sy1, za), (xb, sy1, za), (xb, sy1, zb), (xa, sy1, zb)
        )]
        quad_out_l(mesh, lpts[0], lpts[1], lpts[2], lpts[3], mat, (0.0, 0.0, 1.0))


def add_rustication_courses(scene, mesh, face_axis, wall_coord, outward, u0, u1, y_levels, band_h=0.17, proud=0.13,
                            mat="wih_quoin_mat"):
    """Horizontal proud sandstone rustication banding strips along a classical facade stretch."""
    for y in y_levels:
        _box_proj(scene, mesh, face_axis, wall_coord, outward, u0, u1, y, y + band_h, -0.02, proud, mat, skip_bottom=True)


def add_yew_cone(scene, mesh, wx, wz, base_y, height=2.25, radius=0.58, mat="yew_cone_mat", tub=True):
    """Sculpted tiered clipped yew cone topiary grounded in terrain (optional terracotta tub)."""
    gy = scene.ground_y(wx, wz)
    by = gy - 0.16
    hr = float(height)
    r = float(radius)
    if tub:
        cone_w(scene, mesh, wx, wz, by, gy + 0.52, r * 0.68, r * 0.84, "terracotta_tub_mat", segs=6, cap_top=True)
        by = gy + 0.46
    rings = [
        (by, r * 0.36),
        (by + 0.24 * hr, r * 0.62),
        (by + 0.46 * hr, r * 0.43),
        (by + 0.74 * hr, r * 0.38),
        (by + hr, 0.03),
    ]
    lathe_smooth_w(scene, mesh, wx, wz, rings, mat, segs=6, cap_top=True)


def add_flower_carpet(scene, mesh, wx, wz, half_x, half_z, mat, lift=0.17):
    """Lowraised seasonal flower-bed carpet patch strictly conforming to local terrain."""
    y_top = max(
        scene.ground_y(wx - half_x, wz - half_z),
        scene.ground_y(wx + half_x, wz - half_z),
        scene.ground_y(wx - half_x, wz + half_z),
        scene.ground_y(wx + half_x, wz + half_z),
    ) + lift
    y_base = min(scene.ground_y(wx, wz) - 0.25, y_top - 0.35)
    box_w(scene, mesh, wx - half_x, wx + half_x, wz - half_z, wz + half_z, y_base, y_top, mat, skip_bottom=True)


def quad_uv01_w(scene, mesh, p0, p1, p2, p3, mat, nrm_local=None):
    """World-space quad with explicit 0..1 texture UVs (for heritage sign faces)."""
    lpts = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
    if nrm_local is not None and _dot3(_norm3_local(lpts[0], lpts[1], lpts[2]), nrm_local) < 0.0:
        lpts[1], lpts[3] = lpts[3], lpts[1]
    idxs = [mesh.add_vert(*p) for p in lpts]
    mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def add_heritage_info_board(scene, mesh, wx, wz, face_dir="E", sign_mat="info_board_mat"):
    """UNESCO heritage lectern information board: dark-green iron posts, tilted display panel & crest."""
    gy = scene.ground_y(wx, wz)
    if face_dir == "E":
        # Board spans along Z (width 1.85m), faces East (+X)
        box_w(scene, mesh, wx - 0.34, wx - 0.18, wz - 0.72, wz - 0.58, gy - 0.35, gy + 1.48, "info_board_mat", skip_bottom=False)
        box_w(scene, mesh, wx - 0.34, wx - 0.18, wz + 0.58, wz + 0.72, gy - 0.35, gy + 1.48, "info_board_mat", skip_bottom=False)
        # Back frame & sloped lectern body
        box_w(scene, mesh, wx - 0.34, wx - 0.06, wz - 0.94, wz + 0.94, gy + 0.82, gy + 1.46, "info_board_mat", skip_bottom=True)
        # Tilted upper lip
        box_w(scene, mesh, wx - 0.34, wx + 0.04, wz - 0.98, wz + 0.98, gy + 1.41, gy + 1.52, "wih_quoin_mat", skip_bottom=False)
        # Crisp display face facing East (+X)
        quad_uv01_w(scene, mesh,
                    (wx - 0.055, gy + 0.86, wz + 0.90),
                    (wx - 0.055, gy + 0.86, wz - 0.90),
                    (wx - 0.04, gy + 1.40, wz - 0.90),
                    (wx - 0.04, gy + 1.40, wz + 0.90),
                    sign_mat, nrm_local=(1.0, 0.0, 0.0))
        # Small gilded header crest bar
        box_w(scene, mesh, wx - 0.30, wx + 0.02, wz - 0.35, wz + 0.35, gy + 1.52, gy + 1.66, "wih_relief_gold", skip_bottom=False)
    else:
        # Board spans along X (width 1.85m), faces South (+Z)
        box_w(scene, mesh, wx - 0.72, wx - 0.58, wz - 0.34, wz - 0.18, gy - 0.35, gy + 1.48, "info_board_mat", skip_bottom=False)
        box_w(scene, mesh, wx + 0.58, wx + 0.72, wz - 0.34, wz - 0.18, gy - 0.35, gy + 1.48, "info_board_mat", skip_bottom=False)
        box_w(scene, mesh, wx - 0.94, wx + 0.94, wz - 0.34, wz - 0.06, gy + 0.82, gy + 1.46, "info_board_mat", skip_bottom=True)
        box_w(scene, mesh, wx - 0.98, wx + 0.98, wz - 0.34, wz + 0.04, gy + 1.41, gy + 1.52, "wih_quoin_mat", skip_bottom=False)
        quad_uv01_w(scene, mesh,
                    (wx - 0.90, gy + 0.86, wz - 0.055),
                    (wx + 0.90, gy + 0.86, wz - 0.055),
                    (wx + 0.90, gy + 1.40, wz - 0.04),
                    (wx - 0.90, gy + 1.40, wz - 0.04),
                    sign_mat, nrm_local=(0.0, -1.0, 0.0))
        box_w(scene, mesh, wx - 0.35, wx + 0.35, wz - 0.30, wz + 0.02, gy + 1.52, gy + 1.66, "wih_relief_gold", skip_bottom=False)


def add_sloped_iron_bar_w(scene, mesh, wx, z_eave, y_eave, z_ridge, y_ridge, x_half=0.055, thick_z=0.07, thick_y=0.07,
                          mat="iron_filigree_mat"):
    """3D pitched-roof cast-iron glazing bar/rafter following the roof slope from eave to ridge."""
    dz = z_ridge - z_eave
    dy = y_ridge - y_eave
    L = math.hypot(dz, dy) or 1.0
    # Unit normal to slope in Y-Z plane (pointing outward/up)
    ny, nz = -dy / L, dz / L
    if ny < 0.0:
        ny, nz = -ny, -nz
    # Offset rafters slightly proud of glass roof surface along slope normal
    off_y, off_z = ny * 0.055, nz * 0.055

    def station(t):
        yc = y_eave + dy * t + off_y
        zc = z_eave + dz * t + off_z
        p_lo = (wx - x_half, yc - thick_y * 0.5, zc)
        p_hi = (wx + x_half, yc - thick_y * 0.5, zc)
        p_tp = (wx - x_half, yc + thick_y * 0.5, zc)
        p_th = (wx + x_half, yc + thick_y * 0.5, zc)
        return [scene.to_local(*q) for q in (p_lo, p_hi, p_th, p_tp)]

    s0 = station(0.0)
    s1 = station(1.0)
    # Outer faces (staying strictly proud of glass roof)
    quad_out_l(mesh, s0[1], s1[1], s1[2], s0[2], mat, (1.0, 0.0, 0.0))
    quad_out_l(mesh, s0[3], s1[3], s1[0], s0[0], mat, (-1.0, 0.0, 0.0))
    quad_out_l(mesh, s0[2], s1[2], s1[3], s0[3], mat, (0.0, ny, nz))


# ---------------------------------------------------------------------------
# Cycle 4 sculptural, architectural & landscape detail helpers
# ---------------------------------------------------------------------------
def add_disc_axis_w(scene, mesh, axis, c0, c1, uc, yc, radius, mat, segs=8, cap_outer=True, cap_inner=False):
    """Short faceted cylinder whose axis runs along world X (uc=z center) or Z (uc=x center)."""
    if c1 < c0:
        c0, c1 = c1, c0
    ring0 = []
    ring1 = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        if axis == "X":
            p0 = scene.to_local(c0, yc + sa * radius, uc + ca * radius)
            p1 = scene.to_local(c1, yc + sa * radius, uc + ca * radius)
        else:
            p0 = scene.to_local(uc + ca * radius, yc + sa * radius, c0)
            p1 = scene.to_local(uc + ca * radius, yc + sa * radius, c1)
        ring0.append(mesh.add_vert(*p0))
        ring1.append(mesh.add_vert(*p1))
    dh = (c1 - c0) / max(0.5, mesh.uv_meters)
    for i in range(segs):
        j = (i + 1) % segs
        if axis == "X":
            idxs = (ring0[i], ring0[j], ring1[j], ring1[i])
            uvs = [(i / segs, 0.0), ((i + 1) / segs, 0.0), ((i + 1) / segs, dh), (i / segs, dh)]
        else:
            idxs = (ring0[j], ring0[i], ring1[i], ring1[j])
            uvs = [((i + 1) / segs, 0.0), (i / segs, 0.0), (i / segs, dh), ((i + 1) / segs, dh)]
        mesh.add_face(idxs, mat, uvs=uvs, smooth=True)
    if cap_outer and radius > 0.01:
        cc = scene.to_local(c1, yc, uc) if axis == "X" else scene.to_local(uc, yc, c1)
        ci = mesh.add_vert(*cc)
        for i in range(segs):
            j = (i + 1) % segs
            mesh.add_face((ci, ring1[i], ring1[j]), mat, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])
    if cap_inner and radius > 0.01:
        cc = scene.to_local(c0, yc, uc) if axis == "X" else scene.to_local(uc, yc, c0)
        ci = mesh.add_vert(*cc)
        for i in range(segs):
            j = (i + 1) % segs
            mesh.add_face((ci, ring0[j], ring0[i]), mat, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])


def rod_between_w(scene, mesh, p0, p1, r0, r1, mat, segs=5, cap_end=True, cap_start=False):
    """Tapered faceted rod between two arbitrary world points p0=(wx,y,wz), p1=(wx,y,wz)."""
    l0 = scene.to_local(*p0)
    l1 = scene.to_local(*p1)
    ax = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
    L = math.sqrt(ax[0] * ax[0] + ax[1] * ax[1] + ax[2] * ax[2]) or 1e-6
    ux, uy, uz = ax[0] / L, ax[1] / L, ax[2] / L
    ref = (1.0, 0.0, 0.0) if abs(ux) < 0.9 else (0.0, 1.0, 0.0)
    n1 = (ref[1] * uz - ref[2] * uy, ref[2] * ux - ref[0] * uz, ref[0] * uy - ref[1] * ux)
    l1n = math.sqrt(n1[0] * n1[0] + n1[1] * n1[1] + n1[2] * n1[2]) or 1e-6
    n1 = (n1[0] / l1n, n1[1] / l1n, n1[2] / l1n)
    n2 = (uy * n1[2] - uz * n1[1], uz * n1[0] - ux * n1[2], ux * n1[1] - uy * n1[0])
    ring0 = []
    ring1 = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        dx = n1[0] * ca + n2[0] * sa
        dy = n1[1] * ca + n2[1] * sa
        dz = n1[2] * ca + n2[2] * sa
        ring0.append(mesh.add_vert(l0[0] + dx * r0, l0[1] + dy * r0, l0[2] + dz * r0))
        ring1.append(mesh.add_vert(l1[0] + dx * r1, l1[1] + dy * r1, l1[2] + dz * r1))
    u_sc = L / max(0.5, mesh.uv_meters)
    for i in range(segs):
        j = (i + 1) % segs
        mesh.add_face((ring0[i], ring0[j], ring1[j], ring1[i]), mat,
                      uvs=[(i / segs, 0.0), ((i + 1) / segs, 0.0), ((i + 1) / segs, u_sc), (i / segs, u_sc)],
                      smooth=True)
    if cap_end and r1 > 0.008:
        c = mesh.add_vert(*l1)
        for i in range(segs):
            j = (i + 1) % segs
            mesh.add_face((c, ring1[i], ring1[j]), mat, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])
    if cap_start and r0 > 0.008:
        c = mesh.add_vert(*l0)
        for i in range(segs):
            j = (i + 1) % segs
            mesh.add_face((c, ring0[j], ring0[i]), mat, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])


def soffit_beam_w(scene, mesh, x0, x1, z0, z1, y_bot, y_top, mat):
    """Dropped coffered-soffit beam without top face (avoids z-fight with soffit plane)."""
    def q(pts_w, nrm_l):
        lpts = [scene.to_local(*p) for p in pts_w]
        quad_out_l(mesh, lpts[0], lpts[1], lpts[2], lpts[3], mat, nrm_l)
    q([(x0, y_bot, z0), (x1, y_bot, z0), (x1, y_bot, z1), (x0, y_bot, z1)], (0.0, 0.0, -1.0))
    q([(x0, y_bot, z0), (x1, y_bot, z0), (x1, y_top, z0), (x0, y_top, z0)], (0.0, 1.0, 0.0))
    q([(x0, y_bot, z1), (x1, y_bot, z1), (x1, y_top, z1), (x0, y_top, z1)], (0.0, -1.0, 0.0))
    q([(x0, y_bot, z0), (x0, y_bot, z1), (x0, y_top, z1), (x0, y_top, z0)], (-1.0, 0.0, 0.0))
    q([(x1, y_bot, z0), (x1, y_bot, z1), (x1, y_top, z1), (x1, y_top, z0)], (1.0, 0.0, 0.0))


def add_weather_curtain_w(scene, mesh, face_axis, wall_coord, outward, u0, u1, y_top, height,
                          mat="WIH_WeatherStreakDE", width_m=None, v_span=(0.015, 0.985),
                          u_off=0.0, flip_v=False, d=0.012):
    """Alpha-BLEND vertical rain-streak/soot curtain quad 12mm proud of a facade plane.

    Cycle 6: v_span selects a V sub-band of the 160px sheet (e.g. top 28% for balustrade-joint
    soot), u_off decorrelates neighbouring spans so long cornices never visibly tile, and
    flip_v maps the dense soot edge to the bottom (plinth splash-darkening).
    """
    if u1 <= u0 or height <= 0.05:
        return

    def wp(u, y):
        return scene.to_local(*_wall_pt(wall_coord, outward, face_axis, d, y, u))

    p_bl = wp(u0, y_top - height)
    p_br = wp(u1, y_top - height)
    p_tr = wp(u1, y_top)
    p_tl = wp(u0, y_top)
    nrm = _nrm_local_axis(face_axis, outward, 0.0)
    u_units = max(1.0, (u1 - u0) / float(width_m or 2.65))
    if u_off == 0.0:
        # Cycle 6: deterministic span-dependent U offset so neighbouring cornice/sill curtains
        # sample different columns of the wide 160px v6 sheet (kills visible tiling repeat).
        u_off = (math.sin(wall_coord * 0.371 + u0 * 0.531 + u1 * 0.113) * 0.5 + 0.5) * 2.4
    vb, vt = float(v_span[0]), float(v_span[1])
    if flip_v:
        vb, vt = vt, vb
    u0v, u1v = float(u_off), float(u_off) + u_units
    if _dot3(_norm3_local(p_bl, p_br, p_tr), nrm) < 0.0:
        pts = (p_bl, p_tl, p_tr, p_br)
        uvs = [(u0v, vb), (u0v, vt), (u1v, vt), (u1v, vb)]
    else:
        pts = (p_bl, p_br, p_tr, p_tl)
        uvs = [(u0v, vb), (u1v, vb), (u1v, vt), (u0v, vt)]
    idxs = [mesh.add_vert(*p) for p in pts]
    mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def add_weather_sill_w(scene, mesh, face_axis, wall_coord, outward, center, width, y_sill_bottom, height=1.35, u_seed=0.0):
    add_weather_curtain_w(scene, mesh, face_axis, wall_coord, outward, center - width * 0.5, center + width * 0.5,
                          y_sill_bottom - 0.015, height, width_m=max(1.2, width),
                          u_off=abs(u_seed * 1.37) % 3.0)


def add_plinth_damp_strip(scene, mesh, face_axis, wall_coord, outward, u0, u1, height=0.66,
                          step=2.6, width_m=1.85, mat="WIH_WeatherStreakDE"):
    """Cycle 6/7: terrain-conforming splash-darkening strip along the base plinth of a wall.

    Mirrored top-soot band (dense at ground, fading upward) whose bottom edge follows live FSB ground.
    Cycle 7: accepts `mat` (WIH_WeatherMossDE for cooler north-facing walls).
    """
    if u1 <= u0:
        return
    n = max(1, int(math.ceil((u1 - u0) / step)))
    for i in range(n):
        ua = u0 + (u1 - u0) * i / n
        ub = u0 + (u1 - u0) * (i + 1) / n
        um = 0.5 * (ua + ub)
        # ground sample 0.35 m outside the wall face
        gx, gz = _wall_pt(wall_coord, outward, face_axis, 0.35, 0.0, um)[0::2]
        gy = scene.ground_y(gx, gz)
        add_weather_curtain_w(scene, mesh, face_axis, wall_coord, outward, ua, ub,
                              gy + height, height + 0.10, mat=mat, width_m=width_m,
                              v_span=(0.015, 0.985), u_off=(i * 0.73 + abs(u0) * 0.19) % 2.8,
                              flip_v=True, d=0.016)


def add_soot_band_w(scene, mesh, face_axis, wall_coord, outward, u0, u1, y_top, height,
                    width_m=1.50, u_off=0.0, mat="WIH_WeatherStreakDE"):
    """Concentrated soot/drip band sliced from the top 30% of the v6 weather sheet (balustrade joints)."""
    add_weather_curtain_w(scene, mesh, face_axis, wall_coord, outward, u0, u1, y_top, height,
                          mat=mat, width_m=width_m, v_span=(0.985 - 0.30 * 0.97, 0.985), u_off=u_off, d=0.014)


def add_plinth_damp_w(scene, mesh, face_axis, wall_coord, outward, u0, u1, y_ground, height=0.62,
                      width_m=1.90, u_off=0.0):
    """Mirrored V-band splash-darkening strip hugging the base plinth (dense at ground, fading upward)."""
    add_weather_curtain_w(scene, mesh, face_axis, wall_coord, outward, u0, u1, y_ground + height, height,
                          width_m=width_m, v_span=(0.015, 0.985), u_off=u_off, flip_v=True, d=0.014)



def add_wih_lamp_glow_sleeves(scene, start_idx, height, every=3):
    """Cycle 7: bounded warm emissive glow sleeve around a subset of Pilzleuchte diffusers."""
    mesh = scene.mesh
    idx = 0
    for (wx, wz) in list(scene.lamp_positions)[start_idx:]:
        if idx % every == 0:
            gmin = min(scene.ground_y(wx + ox, wz + oz) for ox, oz in
                       ((0.0, 0.0), (0.55, 0.0), (-0.55, 0.0), (0.0, 0.55), (0.0, -0.55)))
            z_head = gmin + float(height)
            lx, ly, z0 = scene.to_local(wx, z_head - 0.26, wz)
            _, _, z1 = scene.to_local(wx, z_head - 0.05, wz)
            mesh.add_cylinder_world(lx, ly, z0, z1, 0.252, "WIH_LampGlowDE", segs=12, cap_top=False, cap_bottom=False)
        idx += 1


def add_low_parterre_border(scene, mesh, pts_xz, height=0.34, width=0.26, mat="boxwood_hedge_mat", segment_len=2.8):
    """Crisp low clipped boxwood border (beveled solid frame, no leaf cards) following terrain."""
    pts = list(pts_xz)
    if len(pts) < 2:
        return
    if math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) > 1e-3:
        pts.append(pts[0])
    half = float(width) * 0.5
    hr = float(height)

    def station_pts(px, pz, nx, nz):
        gy = scene.ground_y(px, pz)
        b = gy - 0.24
        t = gy + hr
        th = t - 0.07
        cw = half - 0.08
        return [
            scene.to_local(px + nx * half, b, pz + nz * half),
            scene.to_local(px - nx * half, b, pz - nz * half),
            scene.to_local(px - nx * half, th, pz - nz * half),
            scene.to_local(px - nx * cw, t, pz - nz * cw),
            scene.to_local(px + nx * cw, t, pz + nz * cw),
            scene.to_local(px + nx * half, th, pz + nz * half),
        ]

    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        seg_len = math.hypot(bx - ax, bz - az)
        if seg_len < 1e-3:
            continue
        n_sub = max(1, int(math.ceil(seg_len / segment_len)))
        ux, uz = (bx - ax) / seg_len, (bz - az) / seg_len
        nx, nz = -uz, ux
        n_p = (nx, -nz, 0.0)
        n_m = (-nx, nz, 0.0)
        n_pb = (nx, -nz, 0.75)
        n_mb = (-nx, nz, 0.75)
        n_top = (0.0, 0.0, 1.0)
        for k in range(n_sub):
            t0 = k / n_sub
            t1 = (k + 1) / n_sub
            ov = 0.02
            p0x = ax + (bx - ax) * t0 - ux * ov
            p0z = az + (bz - az) * t0 - uz * ov
            p1x = ax + (bx - ax) * t1 + ux * ov
            p1z = az + (bz - az) * t1 + uz * ov
            q0 = station_pts(p0x, p0z, nx, nz)
            q1 = station_pts(p1x, p1z, nx, nz)
            quad_out_l(mesh, q0[1], q1[1], q1[2], q0[2], mat, n_m)
            quad_out_l(mesh, q0[2], q1[2], q1[3], q0[3], mat, n_mb)
            quad_out_l(mesh, q0[3], q1[3], q1[4], q0[4], mat, n_top)
            quad_out_l(mesh, q0[4], q1[4], q1[5], q0[5], mat, n_pb)
            quad_out_l(mesh, q0[5], q1[5], q1[0], q0[0], mat, n_p)


def add_flower_strip_bed(scene, mesh, cx, cz, half_x, half_z, palette=None, frame=True,
                         border_w=0.28, border_h=0.34, n_strips=None, lift=0.10,
                         frame_mat="boxwood_hedge_mat", soil_mat="wih_sandstone_dark"):
    """Crisp multi-row alternating flower strips in a terrain-conforming soil bed with low boxwood frame."""
    palette = list(palette or ("flower_bed_red_mat", "flower_bed_gold_mat", "flower_bed_lav_mat", "flower_bed_gold_mat"))
    x0, x1 = cx - half_x, cx + half_x
    z0, z1 = cz - half_z, cz + half_z
    inset = (border_w + 0.02) if frame else 0.05
    ix0, ix1 = x0 + inset, x1 - inset
    iz0, iz1 = z0 + inset, z1 - inset
    if ix1 - ix0 < 0.5 or iz1 - iz0 < 0.5:
        return
    if frame:
        add_low_parterre_border(scene, mesh, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)],
                                height=border_h, width=border_w, mat=frame_mat)
    if n_strips is None:
        n_strips = max(3, int(round((iz1 - iz0) / 0.62)))
        n_strips = min(n_strips, 9)
    nx = max(2, int(math.ceil((ix1 - ix0) / 1.5)))
    nz = n_strips
    xs = [ix0 + (ix1 - ix0) * i / nx for i in range(nx + 1)]
    zs = [iz0 + (iz1 - iz0) * j / nz for j in range(nz + 1)]
    ys = [[scene.ground_y(x, z) for z in zs] for x in xs]
    min_gy = min(min(col) for col in ys)
    # soil slab top (terrain-conforming grid) + grounded perimeter skirt
    for i in range(nx):
        for j in range(nz):
            p00 = scene.to_local(xs[i], ys[i][j] + lift, zs[j])
            p01 = scene.to_local(xs[i], ys[i][j + 1] + lift, zs[j + 1])
            p11 = scene.to_local(xs[i + 1], ys[i + 1][j + 1] + lift, zs[j + 1])
            p10 = scene.to_local(xs[i + 1], ys[i + 1][j] + lift, zs[j])
            quad_out_l(mesh, p00, p10, p11, p01, soil_mat, (0.0, 0.0, 1.0))
    base_y = min_gy - 0.50
    for j in range(nz):
        for i, nx0 in ((0, -1.0), (nx, 1.0)):
            pa = scene.to_local(xs[i], ys[i][j] + lift, zs[j])
            pb = scene.to_local(xs[i], ys[i][j + 1] + lift, zs[j + 1])
            ba = scene.to_local(xs[i], base_y, zs[j])
            bb = scene.to_local(xs[i], base_y, zs[j + 1])
            quad_out_l(mesh, pa, pb, bb, ba, soil_mat, (nx0, 0.0, 0.0))
    for i in range(nx):
        for j, nz0 in ((0, -1.0), (nz, 1.0)):
            pa = scene.to_local(xs[i], ys[i][j] + lift, zs[j])
            pb = scene.to_local(xs[i + 1], ys[i + 1][j] + lift, zs[j])
            ba = scene.to_local(xs[i], base_y, zs[j])
            bb = scene.to_local(xs[i + 1], base_y, zs[j])
            quad_out_l(mesh, pa, pb, bb, ba, soil_mat, (0.0, -nz0, 0.0))
    # crisp alternating raised flower strips
    gap = 0.05
    for j in range(nz):
        mat = palette[j % len(palette)]
        za = zs[j] + gap
        zb = zs[j + 1] - gap
        if zb - za < 0.08:
            continue
        span = max(1e-6, zs[j + 1] - zs[j])
        f0 = gap / span
        f1 = 1.0 - f0
        for i in range(nx):
            ya0 = ys[i][j] * (1.0 - f0) + ys[i][j + 1] * f0 + lift + 0.065
            ya1 = ys[i + 1][j] * (1.0 - f0) + ys[i + 1][j + 1] * f0 + lift + 0.065
            yb1 = ys[i + 1][j] * (1.0 - f1) + ys[i + 1][j + 1] * f1 + lift + 0.065
            yb0 = ys[i][j] * (1.0 - f1) + ys[i][j + 1] * f1 + lift + 0.065
            p0 = scene.to_local(xs[i], ya0, za)
            p1 = scene.to_local(xs[i + 1], ya1, za)
            p2 = scene.to_local(xs[i + 1], yb1, zb)
            p3 = scene.to_local(xs[i], yb0, zb)
            quad_out_l(mesh, p0, p1, p2, p3, mat, (0.0, 0.0, 1.0))


def add_sedge_tuft_w(scene, mesh, wx, wz, height=0.85, spread=0.62, seed=0, mat="WIH_SedgeLeafMaskDE", cards=3):
    """Dry-bank sedge/reed clump: 3 crossed vertical alpha-MASK cards (60 deg apart) grounded in FSB terrain."""
    gy = scene.ground_y(wx, wz)
    ang = (seed * 1.93 + wx * 0.07 + wz * 0.05) % math.tau
    for k in range(cards):
        a = ang + k * math.pi / float(cards)
        ca, sa = math.cos(a), math.sin(a)
        c = scene.to_local(wx, gy + height * 0.50 - 0.05, wz)
        u_vec = (ca, -sa, 0.0)
        v_vec = (0.0, 0.0, 1.0)
        scene.add_foliage_card(c, u_vec, v_vec, spread * 0.5, height * 0.50, mat_name=mat)


def add_bank_boulder_w(scene, mesh, wx, wz, radius=0.44, height=0.52, seed=0, mat="wih_sandstone_rustic"):
    """Low-poly weathered faceted shoreline boulder grounded in dry-bank terrain."""
    gy = scene.ground_y(wx, wz)
    n = 6 if radius < 0.32 else 7
    base_y = gy - 0.42
    ring = []
    for i in range(n):
        a = 2.0 * math.pi * i / n + (seed * 0.37) % 0.6
        rr = radius * (0.80 + 0.22 * math.sin(seed * 1.7 + i * 2.1))
        ring.append((wx + math.cos(a) * rr * 1.1, wz + math.sin(a) * rr * 0.85))
    pt_top = []
    pt_bot = []
    pt_mid = []
    for i in range(n):
        px, pz = ring[i]
        cx_t = wx + (px - wx) * 0.55
        cz_t = wz + (pz - wz) * 0.55
        y_t = gy + height * (0.72 + 0.15 * math.cos(seed * 2.1 + i * 1.7))
        pt_bot.append((px, base_y, pz))
        pt_mid.append((px, gy + height * 0.34, pz))
        pt_top.append((cx_t, y_t, cz_t))
    pt_apex = (wx, gy + height * 0.92, wz)
    # Cycle 6: shared ring vertices + explicit UVs -> 22 verts per boulder instead of ~77
    l_apex = scene.to_local(*pt_apex)
    l_bot = [scene.to_local(*p) for p in pt_bot]
    l_mid = [scene.to_local(*p) for p in pt_mid]
    l_top = [scene.to_local(*p) for p in pt_top]
    vb = [mesh.add_vert(*p) for p in l_bot]
    vm = [mesh.add_vert(*p) for p in l_mid]
    vt = [mesh.add_vert(*p) for p in l_top]
    v_ap = mesh.add_vert(*l_apex)
    um = max(0.5, mesh.uv_meters)
    for i in range(n):
        j = (i + 1) % n
        u0v = (2.0 * math.pi * radius * i / n) / um
        u1v = (2.0 * math.pi * radius * (i + 1) / n) / um
        h1 = (pt_mid[i][1] - pt_bot[i][1]) / um
        h2 = (pt_top[i][1] - pt_mid[i][1]) / um
        mesh.add_face((vb[i], vb[j], vm[j], vm[i]), mat, uvs=[(u0v, 0.0), (u1v, 0.0), (u1v, h1), (u0v, h1)], smooth=True)
        mesh.add_face((vm[i], vm[j], vt[j], vt[i]), mat, uvs=[(u0v, 0.0), (u1v, 0.0), (u1v, h2), (u0v, h2)], smooth=True)
        mesh.add_face((v_ap, vt[i], vt[j]), mat, uvs=[(0.5, 0.9), (u0v, 0.5), (u1v, 0.5)], smooth=True)


def is_water_exact(wx, wz):
    """Exact COVER_WATER bucket lookup for a world point (no padding)."""
    return (int(math.floor(wx / 2.0)), int(math.floor(wz / 2.0))) in WATER_CELLS


def add_flat_terrace_w(scene, mesh, x0, x1, z0, z1, y_top, base_y, mat="courtyard_flagstone_mat",
                       wall_mat="wih_sandstone_rustic", cell=2.0):
    """Flat elevated stone viewing terrace: paved top grid + grounded perimeter retaining wall to base_y."""
    nx = max(2, int(math.ceil((x1 - x0) / cell)))
    nz = max(2, int(math.ceil((z1 - z0) / cell)))
    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    zs = [z0 + (z1 - z0) * j / nz for j in range(nz + 1)]
    # Top grid quads
    for i in range(nx):
        for j in range(nz):
            p00 = scene.to_local(xs[i], y_top, zs[j])
            p10 = scene.to_local(xs[i + 1], y_top, zs[j])
            p11 = scene.to_local(xs[i + 1], y_top, zs[j + 1])
            p01 = scene.to_local(xs[i], y_top, zs[j + 1])
            quad_out_l(mesh, p00, p10, p11, p01, mat, (0.0, 0.0, 1.0))
    # Perimeter retaining walls (split into 1-cell wide faces so the top grid shares vertices)
    for j in range(nz):
        # west face at x=x0 (normal -X)
        a = scene.to_local(x0, y_top, zs[j]); b = scene.to_local(x0, y_top, zs[j + 1])
        ba = scene.to_local(x0, base_y, zs[j]); bb = scene.to_local(x0, base_y, zs[j + 1])
        quad_out_l(mesh, a, b, bb, ba, wall_mat, (-1.0, 0.0, 0.0))
        # east face at x=x1 (normal +X)
        a = scene.to_local(x1, y_top, zs[j]); b = scene.to_local(x1, y_top, zs[j + 1])
        ba = scene.to_local(x1, base_y, zs[j]); bb = scene.to_local(x1, base_y, zs[j + 1])
        quad_out_l(mesh, a, b, bb, ba, wall_mat, (1.0, 0.0, 0.0))
    for i in range(nx):
        # south face z=z1 (world +Z south -> local -Y normal)
        a = scene.to_local(xs[i], y_top, z1); b = scene.to_local(xs[i + 1], y_top, z1)
        ba = scene.to_local(xs[i], base_y, z1); bb = scene.to_local(xs[i + 1], base_y, z1)
        quad_out_l(mesh, a, b, bb, ba, wall_mat, (0.0, -1.0, 0.0))
        # north face z=z0 (normal +Y local)
        a = scene.to_local(xs[i], y_top, z0); b = scene.to_local(xs[i + 1], y_top, z0)
        ba = scene.to_local(xs[i], base_y, z0); bb = scene.to_local(xs[i + 1], base_y, z0)
        quad_out_l(mesh, a, b, bb, ba, wall_mat, (0.0, 1.0, 0.0))
    # Coping arrow band under deck edge for crisp shadow line
    lip = 0.14
    for j in range(nz):
        box_w(scene, mesh, x0 - lip, x0, zs[j] - 0.02, zs[j + 1] + 0.02, y_top - 0.34, y_top - 0.10, "wih_sandstone_trim", skip_bottom=False)
        box_w(scene, mesh, x1, x1 + lip, zs[j] - 0.02, zs[j + 1] + 0.02, y_top - 0.34, y_top - 0.10, "wih_sandstone_trim", skip_bottom=False)
    for i in range(nx):
        box_w(scene, mesh, xs[i] - 0.02, xs[i + 1] + 0.02, z0 - lip, z0, y_top - 0.34, y_top - 0.10, "wih_sandstone_trim", skip_bottom=False)
        box_w(scene, mesh, xs[i] - 0.02, xs[i + 1] + 0.02, z1, z1 + lip, y_top - 0.34, y_top - 0.10, "wih_sandstone_trim", skip_bottom=False)


def add_terrace_parapet_w(scene, mesh, x0, x1, z0, z1, y_top, base_y, height=0.92, thick=0.44,
                          mat="wih_sandstone_pale", cap_mat="wih_sandstone_trim"):
    """Low stone terrace parapet wall with coping slab and square pier caps (grounded into terrace)."""
    # Build along X (z fixed ends) or along Z? Caller passes exact thin strip box.
    box_w(scene, mesh, x0, x1, z0, z1, base_y, y_top + height, mat, skip_bottom=False)
    box_w(scene, mesh, x0 - 0.07, x1 + 0.07, z0 - 0.07, z1 + 0.07, y_top + height, y_top + height + 0.14, cap_mat, skip_bottom=False)
    # spacer relief blocks along outer/inner faces for articulated masonry
    if (x1 - x0) > (z1 - z0):
        n = max(2, int(round((x1 - x0) / 1.8)))
        for i in range(1, n):
            xx = x0 + (x1 - x0) * i / n
            box_w(scene, mesh, xx - 0.28, xx + 0.28, z0 - 0.075, z1 + 0.075, y_top + 0.02, y_top + height - 0.12, cap_mat, skip_bottom=False)
    else:
        n = max(2, int(round((z1 - z0) / 1.8)))
        for i in range(1, n):
            zz = z0 + (z1 - z0) * i / n
            box_w(scene, mesh, x0 - 0.075, x1 + 0.075, zz - 0.28, zz + 0.28, y_top + 0.02, y_top + height - 0.12, cap_mat, skip_bottom=False)


def add_pediment_figure_w(sc, mesh, x_wall, z_c, base_y, height, style="standing", side=1,
                          mat_body="wih_statue_stone", mat_drape="wih_statue_stone",
                          mat_gold="wih_relief_gold", mat_shadow="wih_statue_shade",
                          mat_rim="wih_statue_rim"):
    """High-relief classical allegorical figure in the pediment tympanum facing +X.

    Cycle 6: rebuilt for street-framing legibility and hero-GLB budget:
      - larger chisel planes instead of sub-pixel micro-rods (brow/visor shadow bar, wedge nose,
        dark eye band, conical beard, swept hair mass, gilded diadem),
      - two-tone ivory (`wih_statue_stone`) vs deep crease shadow (`wih_statue_shade`) and
        gilded (`wih_relief_gold`) accents for strong silhouette/contrast against the dark
        `wih_tympanum_deep` recessed field,
      - subdivided low-poly tubes (segs 3-4) and a mitten-style hand (palm + finger slab + thumb)
        so the whole group uses ~45% fewer vertices than the Cycle 5 build.
    """
    h = float(height)
    xc = x_wall + 0.34
    s_seg = 6 if h >= 2.4 else 4
    tube = 5 if h >= 2.4 else 3
    # rocky cloud relief base mound (shadowed)
    lathe_smooth_w(sc, mesh, xc, z_c, [(base_y - 0.02, 0.42), (base_y + 0.08, 0.46), (base_y + 0.20, 0.32)],
                   mat_shadow, segs=7, cap_top=True)

    def _carve_head(hx, hy, hz, hr, bearded=False):
        """Bold classical head relief: brow bar, dark eye visor band, wedge nose, mouth, beard/hair mass."""
        u = max(0.70, hr / 0.25)
        # heavy brow bar (ivory, proud) + deep shadow visor directly beneath it across both eyes
        rod_between_w(sc, mesh, (hx + hr * 0.78, hy + hr * 0.36, hz - hr * 0.60),
                      (hx + hr * 0.78, hy + hr * 0.36, hz + hr * 0.60), 0.055 * u, 0.055 * u,
                      mat_body, segs=tube, cap_end=True, cap_start=True)
        rod_between_w(sc, mesh, (hx + hr * 0.84, hy + hr * 0.08, hz - hr * 0.50),
                      (hx + hr * 0.84, hy + hr * 0.08, hz + hr * 0.50), 0.048 * u, 0.048 * u,
                      mat_shadow, segs=tube, cap_end=True, cap_start=True)
        # projecting nose wedge from brow line to tip
        rod_between_w(sc, mesh, (hx + hr * 0.80, hy + hr * 0.30, hz),
                      (hx + hr * 1.42, hy - hr * 0.22, hz), 0.062 * u, 0.034 * u,
                      mat_body, segs=tube, cap_end=True, cap_start=False)
        # mouth shadow slot
        rod_between_w(sc, mesh, (hx + hr * 0.88, hy - hr * 0.42, hz - hr * 0.30),
                      (hx + hr * 0.88, hy - hr * 0.42, hz + hr * 0.30), 0.034 * u, 0.034 * u,
                      mat_shadow, segs=tube, cap_end=False, cap_start=False)
        if bearded:
            # bold curling beard mass: one big shadowed cone + bright outer lock
            cone_w(sc, mesh, hx + hr * 0.56, hz, hy - hr * 0.46, hy - hr * 1.95, hr * 0.74, 0.05,
                   mat_shadow, segs=5, cap_top=True)
            rod_between_w(sc, mesh, (hx + hr * 0.76, hy - hr * 0.62, hz + hr * 0.24),
                          (hx + hr * 0.94, hy - hr * 1.72, hz + hr * 0.10), 0.050 * u, 0.022 * u,
                          mat_body, segs=tube, cap_end=True)
        else:
            # clean-shaven classical chin / jaw plane
            rod_between_w(sc, mesh, (hx + hr * 0.74, hy - hr * 0.72, hz - hr * 0.34),
                          (hx + hr * 0.74, hy - hr * 0.72, hz + hr * 0.34), 0.042 * u, 0.042 * u,
                          mat_shadow, segs=tube, cap_end=True, cap_start=True)
        # swept hair mass: twin side waves + rear bun
        for sgn_h in (-1.0, 1.0):
            rod_between_w(sc, mesh, (hx + hr * 0.44, hy + hr * 0.86, hz + sgn_h * hr * 0.34),
                          (hx + hr * 0.70, hy - hr * 0.10, hz + sgn_h * hr * 0.92),
                          0.090 * u, 0.060 * u, mat_body, segs=tube, cap_end=True, cap_start=False)
            rod_between_w(sc, mesh, (hx - hr * 0.30, hy + hr * 0.62, hz + sgn_h * hr * 0.76),
                          (hx - hr * 0.86, hy - hr * 0.58, hz + sgn_h * hr * 0.62),
                          0.085 * u, 0.050 * u, mat_shadow, segs=tube, cap_end=True, cap_start=False)
        lathe_smooth_w(sc, mesh, hx - hr * 0.52, hz, [(hy + hr * 0.05, 0.52 * hr), (hy + hr * 0.55, 0.64 * hr),
                                                      (hy + hr * 0.92, 0.30 * hr)], mat_body, segs=5, cap_top=True)
        # laurel diadem leaf pips (a single crown ring + three bold gilded leaves)
        for k_l, dz_l in enumerate((-0.58, 0.0, 0.58)):
            px_l = hx + hr * (0.10 - 0.08 * abs(dz_l))
            pz_l = hz + hr * dz_l
            py_l = hy + hr * (0.86 if dz_l == 0.0 else 0.76)
            rod_between_w(sc, mesh, (px_l, py_l - 0.03, pz_l),
                          (px_l + 0.02, py_l + 0.24 * u, pz_l + (pz_l - hz) * 0.35),
                          0.050 * u, 0.014 * u, mat_gold, segs=3, cap_end=True)

    def _carve_hand(hpos, forearm_from, palm_out, splay=1.0):
        """Mitten-style carved hand: palm boss + flat finger slab + opposed thumb (3 small parts)."""
        hx0, hy0, hz0 = hpos
        fx, fy, fz = forearm_from
        dx, dy, dz = hx0 - fx, hy0 - fy, hz0 - fz
        L = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
        dx, dy, dz = dx / L, dy / L, dz / L
        px, py, pz = hx0 + dx * 0.04, hy0 + dy * 0.04, hz0 + dz * 0.04
        # palm boss
        lathe_smooth_w(sc, mesh, px, pz, [(py - 0.10, 0.050), (py, 0.100), (py + 0.10, 0.058)],
                       mat_body, segs=5, cap_top=True)
        # finger slab (three fingers fused into one broad sculpted blade)
        fl = 0.24 * splay
        rod_between_w(sc, mesh, (px + dx * 0.03, py + dy * 0.03, pz + dz * 0.03),
                      (px + dx * fl + palm_out[0] * 0.07,
                       py + dy * fl + palm_out[1] * 0.07,
                       pz + dz * fl + palm_out[2] * 0.07),
                      0.030, 0.042, mat_body, segs=3, cap_end=True)
        # opposed thumb
        rod_between_w(sc, mesh, (px, py, pz - 0.06 * side),
                      (px + dx * 0.10 + palm_out[0] * 0.05,
                       py + dy * 0.10 + 0.11 + palm_out[1] * 0.05,
                       pz + dz * 0.10 - 0.085 * side + palm_out[2] * 0.05),
                      0.036, 0.022, mat_body, segs=3, cap_end=True)

    def _laurel_wreath(cx0, cx1, wy, wz, rad, n_pips=5):
        """Layered gilded laurel wreath: dark backing disc, gold ring, pale centre, radial leaf pips."""
        add_disc_axis_w(sc, mesh, "X", cx0 - 0.02, cx0 + 0.02, wz, wy, rad * 1.14, mat_shadow, segs=7, cap_outer=True)
        add_disc_axis_w(sc, mesh, "X", cx0, cx1, wz, wy, rad, mat_gold, segs=7)
        add_disc_axis_w(sc, mesh, "X", cx0 + 0.01, cx1 + 0.03, wz, wy, rad * 0.52, mat_body, segs=5)
        for kp in range(n_pips):
            ap = 2.0 * math.pi * (kp + 0.5) / n_pips
            ca, sa = math.cos(ap), math.sin(ap)
            r_in, r_out = rad * 0.78, rad * 1.14
            rod_between_w(sc, mesh, (cx1 - 0.01, wy + sa * r_in, wz + ca * r_in),
                          (cx1 + 0.07, wy + sa * r_out + 0.02, wz + ca * r_out),
                          0.062, 0.026, mat_gold if kp % 2 == 0 else mat_body, segs=3, cap_end=True)

    if style == "reclining":
        # seated / reclining allegory leaning up toward the centre of the pediment
        lean = -side
        hip_z = z_c + side * 0.08
        hip_y = base_y + h * 0.34
        lathe_smooth_w(sc, mesh, xc, hip_z, [(base_y + 0.16, 0.42), (hip_y, 0.44), (hip_y + h * 0.12, 0.34)],
                       mat_drape, segs=s_seg, cap_top=True)
        # bold diagonal chiton folds creasing the reclining lap
        for kf, dz_r in enumerate((-0.22, 0.02, 0.26)):
            rod_between_w(sc, mesh, (xc + 0.22, hip_y + h * 0.03, hip_z + dz_r * 0.8),
                          (xc + 0.34, base_y + h * 0.18, hip_z + dz_r * 1.40),
                          0.060, 0.088, mat_shadow if kf == 1 else mat_body, segs=tube, cap_end=True)
        # torso leaning toward centre
        sh_z = hip_z + lean * h * 0.16
        sh_y = hip_y + h * 0.30
        cone_w(sc, mesh, xc + 0.03, (hip_z + sh_z) * 0.5, hip_y + h * 0.05, sh_y, 0.32, 0.37, mat_body, segs=s_seg, cap_top=True)
        lathe_smooth_w(sc, mesh, xc + 0.05, sh_z, [(sh_y - 0.06, 0.26), (sh_y + 0.04, 0.34), (sh_y + 0.14, 0.26),
                                                    (sh_y + 0.18, 0.14)], mat_body, segs=s_seg, cap_top=True)
        # diagonal mantle sash across chest (bright over dark under-fold)
        rod_between_w(sc, mesh, (xc + 0.24, sh_y + 0.08, sh_z - lean * 0.24),
                      (xc + 0.32, hip_y + 0.02, sh_z + lean * 0.30), 0.080, 0.070, mat_shadow, segs=tube, cap_end=True)
        rod_between_w(sc, mesh, (xc + 0.29, sh_y + 0.08, sh_z - lean * 0.24),
                      (xc + 0.37, hip_y + 0.02, sh_z + lean * 0.30), 0.062, 0.054, mat_body, segs=tube, cap_end=True)
        head_y = sh_y + h * 0.20
        hr = max(0.17, 0.088 * h)
        hz_r = sh_z + lean * 0.03
        hx_r = xc + 0.08
        lathe_smooth_w(sc, mesh, hx_r, hz_r,
                       [(head_y - hr, 0.04), (head_y - hr * 0.55, hr * 0.80), (head_y, hr), (head_y + hr * 0.55, hr * 0.84),
                        (head_y + hr, 0.04)], mat_body, segs=s_seg, cap_top=True)
        cyl_ring_w(sc, mesh, hx_r, hz_r, head_y + hr * 0.24, head_y + hr * 0.58, hr * 1.00,
                   mat_gold, segs=s_seg, cap_top=False)
        _carve_head(hx_r, head_y, hz_r, hr, bearded=True)
        # extended leg & supporting arm toward outer side
        rod_between_w(sc, mesh, (xc + 0.04, hip_y - h * 0.08, hip_z + side * 0.18),
                      (xc + 0.12, base_y + h * 0.17, hip_z + side * 0.62), 0.17, 0.12, mat_drape, segs=tube, cap_end=True)
        rod_between_w(sc, mesh, (xc + 0.08, base_y + 0.20, z_c - lean * 0.32),
                      (xc + 0.18, base_y + 0.12, z_c - lean * 0.64), 0.070, 0.055, mat_shadow, segs=tube, cap_end=True)
        # Cycle 12: outer hip drapery rim-light edge for contrast at street framing
        rod_between_w(sc, mesh, (xc - 0.06, hip_y + h * 0.06, hip_z + side * 0.42),
                      (xc + 0.04, base_y + h * 0.14, hip_z + side * 0.66), 0.042, 0.066,
                      mat_rim, segs=tube, cap_end=True, cap_start=False)
        # raised arm toward centre holding small wreath with carved hand
        el_rec = (xc + 0.12, sh_y + h * 0.10, sh_z + lean * 0.34)
        ha_rec = (xc + 0.18, sh_y + h * 0.22, sh_z + lean * 0.50)
        rod_between_w(sc, mesh, (xc + 0.06, sh_y, sh_z + lean * 0.24), el_rec, 0.090, 0.074, mat_body, segs=tube)
        rod_between_w(sc, mesh, el_rec, ha_rec, 0.074, 0.055, mat_body, segs=tube)
        _carve_hand(ha_rec, el_rec, (0.4, 0.5, lean * 0.3), splay=0.8)
        _laurel_wreath(xc + 0.14, xc + 0.21, sh_y + h * 0.34, sh_z + lean * 0.60, 0.18, n_pips=5)
    else:
        # standing draped figure (winged_hero = raised inner arm with wreath + wings)
        # chiton skirt (dark shadow under-skirt behind bright drapery folds for rim depth)
        lathe_smooth_w(sc, mesh, xc - 0.02, z_c, [(base_y + 0.03, 0.46), (base_y + h * 0.18, 0.41),
                                                  (base_y + h * 0.36, 0.33), (base_y + h * 0.43, 0.26)],
                       mat_shadow, segs=s_seg, cap_top=True)
        lathe_smooth_w(sc, mesh, xc + 0.03, z_c, [(base_y + 0.05, 0.40), (base_y + h * 0.19, 0.36),
                                                  (base_y + h * 0.35, 0.28), (base_y + h * 0.42, 0.22)],
                       mat_drape, segs=s_seg, cap_top=True)
        # flowing vertical drapery folds: bold alternating shadow troughs & bright raised ridges
        # Cycle 7: 7 alternating shadow/bright folds with tapered tips for a finer chisel edge
        for k, dzf in enumerate((-0.36, -0.24, -0.12, 0.0, 0.12, 0.24, 0.36)):
            px_top = xc + 0.25 * math.cos(k * 0.92)
            rod_between_w(sc, mesh, (px_top, base_y + h * 0.405, z_c + dzf * 0.52),
                          (xc + 0.20 + (0.06 if k % 2 else -0.025), base_y + h * 0.035, z_c + dzf),
                          0.046 if k % 2 else 0.062, 0.088 if k % 2 else 0.112,
                          mat_body if k % 2 else mat_shadow, segs=tube, cap_end=True)
        # diagonal himation swag sweeping across the lower skirt (bright band over shadow band)
        rod_between_w(sc, mesh, (xc + 0.24, base_y + h * 0.265, z_c - 0.33),
                      (xc + 0.24, base_y + h * 0.125, z_c + 0.35), 0.100, 0.115, mat_shadow, segs=tube, cap_end=True)
        rod_between_w(sc, mesh, (xc + 0.30, base_y + h * 0.265, z_c - 0.33),
                      (xc + 0.30, base_y + h * 0.125, z_c + 0.35), 0.072, 0.090, mat_drape, segs=tube, cap_end=True)
        # Cycle 8: hem-plane rim light (outer skirt edge + outer shoulder) and bright outer fold highlight
        rod_between_w(sc, mesh, (xc + 0.02, base_y + h * 0.40, z_c + side * 0.335),
                      (xc + 0.06, base_y + h * 0.035, z_c + side * 0.405), 0.052, 0.084,
                      mat_rim, segs=tube, cap_end=True, cap_start=True)
        rod_between_w(sc, mesh, (xc - 0.10, base_y + h * 0.035, z_c + side * 0.39),
                      (xc + 0.16, base_y + h * 0.035, z_c + side * 0.405), 0.040, 0.060,
                      mat_rim, segs=tube, cap_end=True, cap_start=False)
        rod_between_w(sc, mesh, (xc + 0.18, base_y + h * 0.66, z_c + side * 0.43),
                      (xc + 0.16, base_y + h * 0.44, z_c + side * 0.46), 0.030, 0.046,
                      mat_rim, segs=tube, cap_end=True, cap_start=False)
        # torso
        lathe_smooth_w(sc, mesh, xc, z_c, [(base_y + h * 0.40, 0.25), (base_y + h * 0.50, 0.32),
                                           (base_y + h * 0.62, 0.39), (base_y + h * 0.70, 0.31),
                                           (base_y + h * 0.75, 0.15)], mat_body, segs=s_seg, cap_top=True)
        # diagonal sash / mantle across chest with dark under-fold
        rod_between_w(sc, mesh, (xc + 0.22, base_y + h * 0.69, z_c - 0.28),
                      (xc + 0.25, base_y + h * 0.44, z_c + 0.28), 0.090, 0.080, mat_shadow, segs=tube, cap_end=True)
        rod_between_w(sc, mesh, (xc + 0.28, base_y + h * 0.685, z_c - 0.27),
                      (xc + 0.31, base_y + h * 0.45, z_c + 0.27), 0.062, 0.055, mat_drape, segs=tube, cap_end=True)
        # head with gilded laurel diadem & bold facial planes
        head_y = base_y + h * 0.845
        hr = max(0.18, 0.094 * h)
        hz = z_c + side * 0.02
        hx = xc + 0.03
        lathe_smooth_w(sc, mesh, hx, hz, [(head_y - hr, 0.04), (head_y - hr * 0.55, hr * 0.80),
                                          (head_y, hr), (head_y + hr * 0.55, hr * 0.84),
                                          (head_y + hr, 0.04)], mat_body, segs=s_seg, cap_top=True)
        cyl_ring_w(sc, mesh, hx, hz, head_y + hr * 0.24, head_y + hr * 0.58, hr * 1.01, mat_gold, segs=s_seg, cap_top=False)
        _carve_head(hx, head_y, hz, hr, bearded=(style == "standing"))
        # shoulders & arms
        sh_y = base_y + h * 0.68
        inner = -side
        # inner arm reaching upward/inward holding laurel wreath
        sh_in = (xc + 0.04, sh_y, z_c + inner * 0.28)
        el_in = (xc + 0.17, sh_y + h * 0.15, z_c + inner * 0.56)
        ha_in = (xc + 0.12, sh_y + h * 0.43, z_c + inner * 0.41)
        rod_between_w(sc, mesh, sh_in, el_in, 0.115, 0.095, mat_body, segs=tube)
        rod_between_w(sc, mesh, el_in, ha_in, 0.092, 0.070, mat_body, segs=tube)
        if style == "winged_hero":
            _laurel_wreath(xc + 0.02, xc + 0.11, sh_y + h * 0.52, z_c + inner * 0.42, 0.25, n_pips=6)
            _carve_hand((ha_in[0] + 0.02, ha_in[1] - 0.02, ha_in[2]), el_in, (0.45, 0.55, inner * 0.25), splay=0.85)
        else:
            _carve_hand(ha_in, el_in, (0.45, 0.60, inner * 0.25), splay=0.85)
        # outer arm lowered holding drapery / tablet
        sh_out = (xc + 0.04, sh_y, z_c + side * 0.30)
        el_out = (xc + 0.17, sh_y - h * 0.13, z_c + side * 0.49)
        ha_out = (xc + 0.15, base_y + h * 0.43, z_c + side * 0.39)
        rod_between_w(sc, mesh, sh_out, el_out, 0.115, 0.095, mat_body, segs=tube)
        rod_between_w(sc, mesh, el_out, ha_out, 0.092, 0.070, mat_body, segs=tube)
        _carve_hand(ha_out, el_out, (0.35, -0.55, side * 0.25), splay=0.85)
        if style == "winged_hero":
            # outspread feathered wings filling tympanum corners: dark under-wing fan + bright/gold primaries
            for k in range(5):
                p_base = (xc - 0.10, sh_y + h * 0.00, z_c + side * 0.17)
                tip = (xc - 0.12, base_y + h * (0.72 + 0.06 * k), z_c + side * (0.42 + 0.30 * k))
                rod_between_w(sc, mesh, p_base, tip, 0.150 - 0.016 * k, 0.046 - 0.004 * k,
                              mat_shadow if k < 2 else mat_body, segs=tube, cap_end=True, cap_start=False)
            for k in range(4):
                p_base = (xc - 0.02, sh_y + h * 0.12, z_c + side * 0.21)
                tip = (xc - 0.04, base_y + h * (0.84 + 0.09 * k), z_c + side * (0.52 + 0.36 * k))
                rod_between_w(sc, mesh, p_base, tip, 0.074 - 0.010 * k, 0.026,
                              mat_gold if k >= 1 else mat_body, segs=tube, cap_end=True, cap_start=False)
            # Cycle 8: bright rim-light leading edge along the outermost wing primary
            rod_between_w(sc, mesh, (xc - 0.03, sh_y + h * 0.13, z_c + side * 0.225),
                          (xc - 0.05, base_y + h * 1.115, z_c + side * 1.615), 0.030, 0.020,
                          mat_rim, segs=tube, cap_end=True, cap_start=False)
        else:
            # scroll / tablet held against outer side
            box_w(sc, mesh, xc + 0.08, xc + 0.24, z_c + side * 0.28 - 0.22, z_c + side * 0.28 + 0.22,
                  base_y + h * 0.40, base_y + h * 0.55, mat_gold, skip_bottom=False)
            box_w(sc, mesh, xc + 0.24, xc + 0.27, z_c + side * 0.28 - 0.13, z_c + side * 0.28 + 0.13,
                  base_y + h * 0.435, base_y + h * 0.515, mat_shadow, skip_bottom=False)
            # resting wreath at inner hand
            _laurel_wreath(xc + 0.02, xc + 0.10, base_y + h * 0.46, z_c + inner * 0.36, 0.19, n_pips=5)


# ===========================================================================
# SUB-BLOCK 1: SCHLOSS WILHELMSHOEHE HERO PALACE
# ===========================================================================
def build_schloss_hero(gt, placed_trees, avoid_rects):
    anchor_xz = (1015.0, -6935.0)
    sc = MapScene(name="ks022_schloss_hero", tiles=gt["sector"]["tiles"], anchor_xz=anchor_xz, radius=325.0)
    register_unesco_materials(sc)
    mesh = sc.mesh
    y_base = 286.4

    # --- 1. CENTRAL CORPS DE LOGIS (East-facing main block, x=1001.5..1030, z=-6966..-6904) ---
    box_w(sc, mesh, 1001.5, 1030.0, -6966.0, -6904.0, y_base - 3.0, y_base + 0.9, "wih_sandstone_rustic")
    box_w(sc, mesh, 1002.0, 1029.4, -6965.4, -6904.6, y_base + 0.9, y_base + 19.2, "wih_sandstone_pale")
    # Strong horizontal classical string courses
    box_w(sc, mesh, 1001.85, 1029.6, -6965.6, -6904.4, y_base + 9.55, y_base + 9.95, "wih_sandstone_trim")
    box_w(sc, mesh, 1001.75, 1029.7, -6965.7, -6904.3, y_base + 14.15, y_base + 14.50, "wih_sandstone_trim")
    box_w(sc, mesh, 1001.3, 1030.2, -6966.2, -6903.8, y_base + 17.6, y_base + 18.5, "wih_sandstone_trim")
    box_w(sc, mesh, 1000.9, 1030.6, -6966.6, -6903.4, y_base + 18.5, y_base + 19.35, "wih_sandstone_trim")
    add_balustrade(sc, mesh, 1001.4, 1029.8, -6965.8, -6904.2, y_base + 19.35, height=1.35, spacing=4.0)
    box_w(sc, mesh, 1005.0, 1026.0, -6962.0, -6908.0, y_base + 19.35, y_base + 21.1, "palace_roof_slate_mat")
    # Rooftop skylights & vent cupolas on central roof
    for sx in (1007.5, 1018.0, 1023.5):
        for sz in (-6956.0, -6914.0):
            box_w(sc, mesh, sx - 1.1, sx + 1.1, sz - 1.4, sz + 1.4, y_base + 21.1, y_base + 21.65, "iron_frame_mat", skip_bottom=False)
            box_w(sc, mesh, sx - 0.85, sx + 0.85, sz - 1.15, sz + 1.15, y_base + 21.62, y_base + 21.70, "glass_palace_mat", skip_bottom=False)
    # Attic pediment cartouche on East & West center of central block
    for (wx_c, out_dir) in ((1029.6, 1), (1001.8, -1)):
        add_structural_pediment(sc, mesh, "X", wx_c, out_dir, -6939.5, -6926.5, y_base + 19.35, 4.2, 0.55, "wih_sandstone_pale", "palace_roof_slate_mat", "wih_sandstone_trim")
        # Clock/rosette medallion
        cyl_w(sc, mesh, wx_c + out_dir * 0.60, -6933.0, y_base + 19.85, y_base + 21.15, 0.85, "wih_relief_gold", segs=12)
        if out_dir > 0:
            cyl_w(sc, mesh, wx_c + out_dir * 0.70, -6933.0, y_base + 19.85, y_base + 21.15, 0.85, "wih_relief_gold", segs=12)
        else:
            cyl_w(sc, mesh, wx_c + out_dir * 0.70, -6933.0, y_base + 19.85, y_base + 21.15, 0.85, "wih_relief_gold", segs=12)

    # --- 2. NORTH WING (Weissensteinfluegel) ---
    box_w(sc, mesh, 957.0, 996.0, -7019.8, -7002.0, y_base - 3.0, y_base + 0.9, "wih_sandstone_rustic")
    box_w(sc, mesh, 957.4, 995.6, -7019.4, -7002.2, y_base + 0.9, y_base + 17.4, "wih_sandstone_pale")
    box_w(sc, mesh, 957.2, 995.8, -7019.6, -7002.0, y_base + 9.55, y_base + 9.90, "wih_sandstone_trim")
    box_w(sc, mesh, 956.6, 996.4, -7020.2, -7001.4, y_base + 16.6, y_base + 17.8, "wih_sandstone_trim")
    add_balustrade(sc, mesh, 957.2, 995.8, -7019.8, -7001.8, y_base + 17.8, height=1.15, spacing=4.2)
    prism_roof_w(sc, mesh, 958.2, 994.8, -7019.0, -7002.8, y_base + 17.8, y_base + 21.4, "palace_roof_slate_mat", ridge_axis="x", overhang=0.2)
    # North wing roof dormers & chimneys
    for dx in (967.0, 977.0, 987.0):
        add_roof_dormer(sc, mesh, dx, -7002.85, y_base + 18.0, face_axis="Z", outward=1, mat_wall="wih_sandstone_pale", mat_roof="palace_roof_slate_mat")
    for cx in (962.0, 982.0, 992.0):
        add_roof_chimney(sc, mesh, cx, -7011.0, y_base + 20.4, y_base + 23.2)

    # Stepped transition of North wing z=-7002.4..-6991.0
    box_w(sc, mesh, 966.0, 1014.0, -7002.4, -6991.0, y_base - 3.0, y_base + 0.9, "wih_sandstone_rustic")
    box_w(sc, mesh, 966.4, 1013.6, -7002.2, -6991.2, y_base + 0.9, y_base + 16.8, "wih_sandstone_pale")
    box_w(sc, mesh, 966.2, 1013.8, -7002.4, -6991.0, y_base + 9.55, y_base + 9.90, "wih_sandstone_trim")
    box_w(sc, mesh, 965.8, 1014.2, -7002.6, -6990.6, y_base + 16.0, y_base + 17.2, "wih_sandstone_trim")
    add_balustrade(sc, mesh, 966.2, 1013.8, -7002.0, -6991.4, y_base + 17.2, height=1.05, spacing=4.2)
    prism_roof_w(sc, mesh, 967.2, 1012.8, -7001.4, -6992.0, y_base + 17.2, y_base + 20.2, "palace_roof_slate_mat", ridge_axis="x", overhang=0.2)
    # Transition block roof dormers & chimneys
    for dx in (978.0, 992.0, 1004.0):
        add_roof_dormer(sc, mesh, dx, -6992.1, y_base + 17.4, face_axis="Z", outward=1, mat_wall="wih_sandstone_pale", mat_roof="palace_roof_slate_mat")
    for cx in (974.0, 1002.0):
        add_roof_chimney(sc, mesh, cx, -6996.5, y_base + 19.2, y_base + 21.8)

    # North gallery wing (x=1004..1016.2, z=-6991.5..-6965.0)
    box_w(sc, mesh, 1004.0, 1016.2, -6991.5, -6965.0, y_base - 3.0, y_base + 0.9, "wih_sandstone_rustic")
    box_w(sc, mesh, 1004.4, 1015.8, -6991.2, -6965.4, y_base + 0.9, y_base + 16.2, "wih_sandstone_pale")
    box_w(sc, mesh, 1004.2, 1016.0, -6991.4, -6965.2, y_base + 9.35, y_base + 9.70, "wih_sandstone_trim")
    box_w(sc, mesh, 1003.8, 1016.6, -6991.8, -6964.6, y_base + 15.4, y_base + 16.6, "wih_sandstone_trim")
    add_balustrade(sc, mesh, 1004.2, 1016.0, -6991.4, -6965.2, y_base + 16.6, height=1.05, spacing=4.0)
    prism_roof_w(sc, mesh, 1004.8, 1015.4, -6991.0, -6966.0, y_base + 16.6, y_base + 19.4, "palace_roof_slate_mat", ridge_axis="z", overhang=0.2)

    # --- 3. SOUTH WING (Kirchfluegel) ---
    box_w(sc, mesh, 1002.5, 1019.0, -6905.0, -6878.0, y_base - 3.0, y_base + 0.9, "wih_sandstone_rustic")
    box_w(sc, mesh, 1003.0, 1018.6, -6904.8, -6878.2, y_base + 0.9, y_base + 16.2, "wih_sandstone_pale")
    box_w(sc, mesh, 1002.8, 1018.8, -6905.0, -6878.0, y_base + 9.35, y_base + 9.70, "wih_sandstone_trim")
    box_w(sc, mesh, 1002.2, 1019.4, -6905.4, -6877.6, y_base + 15.4, y_base + 16.6, "wih_sandstone_trim")
    add_balustrade(sc, mesh, 1002.8, 1018.8, -6905.0, -6878.0, y_base + 16.6, height=1.05, spacing=4.0)
    prism_roof_w(sc, mesh, 1003.6, 1018.0, -6904.4, -6878.6, y_base + 16.6, y_base + 19.4, "palace_roof_slate_mat", ridge_axis="z", overhang=0.2)

    box_w(sc, mesh, 947.0, 999.0, -6878.5, -6851.0, y_base - 3.0, y_base + 0.9, "wih_sandstone_rustic")
    box_w(sc, mesh, 947.4, 998.6, -6878.2, -6851.4, y_base + 0.9, y_base + 17.2, "wih_sandstone_pale")
    box_w(sc, mesh, 947.2, 998.8, -6878.4, -6851.2, y_base + 9.55, y_base + 9.90, "wih_sandstone_trim")
    box_w(sc, mesh, 946.6, 999.4, -6879.0, -6850.6, y_base + 16.4, y_base + 17.6, "wih_sandstone_trim")
    add_balustrade(sc, mesh, 947.2, 998.8, -6878.6, -6851.0, y_base + 17.6, height=1.15, spacing=4.2)
    prism_roof_w(sc, mesh, 948.2, 997.8, -6877.6, -6852.0, y_base + 17.6, y_base + 21.0, "palace_roof_slate_mat", ridge_axis="x", overhang=0.2)
    # South wing roof dormers & chimneys
    for dx in (957.0, 968.0, 988.0):
        add_roof_dormer(sc, mesh, dx, -6877.65, y_base + 18.0, face_axis="Z", outward=-1, mat_wall="wih_sandstone_pale", mat_roof="palace_roof_slate_mat")
    for cx in (953.0, 978.0, 993.0):
        add_roof_chimney(sc, mesh, cx, -6865.0, y_base + 20.2, y_base + 23.0)

    # Corner end pavilions (NW & SW ends)
    for px, pz in ((968.0, -7011.5), (961.0, -6862.5)):
        box_w(sc, mesh, px - 9.0, px + 9.0, pz - 8.0, pz + 8.0, y_base + 0.9, y_base + 19.6, "wih_sandstone_pale")
        box_w(sc, mesh, px - 9.5, px + 9.5, pz - 8.5, pz + 8.5, y_base + 18.8, y_base + 19.8, "wih_sandstone_trim")
        add_balustrade(sc, mesh, px - 9.1, px + 9.1, pz - 8.1, pz + 8.1, y_base + 19.8, height=1.2, spacing=4.0)
        box_w(sc, mesh, px - 7.4, px + 7.4, pz - 6.5, pz + 6.5, y_base + 19.8, y_base + 22.2, "palace_roof_slate_mat")

    # --- 4. GRAND CORINTHIAN 6-COLUMN PORTICO (x=1026..1040, z=-6949..-6917) ---
    port_z0, port_z1 = -6949.0, -6917.0
    z_mid = 0.5 * (port_z0 + port_z1)
    box_w(sc, mesh, 1026.0, 1040.2, port_z0, port_z1, y_base - 3.0, y_base + 0.9, "wih_sandstone_rustic")
    box_w(sc, mesh, 1024.5, 1040.0, port_z0 + 0.3, port_z1 - 0.3, y_base + 0.9, y_base + 1.35, "wih_sandstone_trim")
    box_w(sc, mesh, 1028.2, 1030.6, port_z0 + 1.8, port_z1 - 1.8, y_base + 1.35, y_base + 17.4, "wih_sandstone_pale")
    # Grand portal doorway
    box_w(sc, mesh, 1030.2, 1031.2, -6938.2, -6927.8, y_base + 1.35, y_base + 10.5, "wih_sandstone_dark", skip_bottom=False)
    box_w(sc, mesh, 1030.9, 1031.35, -6936.6, -6929.4, y_base + 1.35, y_base + 9.6, "glass_palace_mat", skip_bottom=False)
    box_w(sc, mesh, 1030.8, 1031.5, -6938.5, -6927.5, y_base + 10.5, y_base + 11.1, "wih_sandstone_trim", skip_bottom=False)

    # 6 monumental FLUTED Corinthian columns at x=1038.1 (Cycle 4: sculpted corner volutes)
    col_zs = [-6946.0, -6940.7, -6935.4, -6930.1, -6924.8, -6919.5]
    for cz in col_zs:
        # Square pedestal + stepped base + torus
        box_w(sc, mesh, 1036.6, 1039.6, cz - 1.15, cz + 1.15, y_base + 1.35, y_base + 2.75, "wih_sandstone_trim")
        box_w(sc, mesh, 1036.8, 1039.4, cz - 1.02, cz + 1.02, y_base + 2.75, y_base + 3.05, "wih_sandstone_trim")
        cyl_w(sc, mesh, 1038.1, cz, y_base + 3.05, y_base + 3.45, 0.98, "wih_sandstone_trim", segs=16)
        # Fluted shaft
        fluted_shaft_w(sc, mesh, 1038.1, cz, y_base + 3.45, y_base + 15.15, 0.82, 0.70, "wih_sandstone_trim", segs=16, flute_depth=0.09)
        # Astragal necking ring
        cyl_w(sc, mesh, 1038.1, cz, y_base + 15.05, y_base + 15.30, 0.80, "wih_sandstone_trim", segs=16)
        # Corinthian bell capital + acanthus leaf flare + sculpted corner volute scrolls + abacus
        cone_w(sc, mesh, 1038.1, cz, y_base + 15.30, y_base + 16.45, 0.72, 1.12, "wih_sandstone_trim", segs=12)
        for k_leaf in range(4):
            ang_l = math.pi * 0.5 * k_leaf + math.pi * 0.25
            bx = 1038.1 + 0.62 * math.cos(ang_l)
            bz = cz + 0.62 * math.sin(ang_l)
            cone_w(sc, mesh, bx, bz, y_base + 15.42, y_base + 16.18, 0.30, 0.11, "wih_sandstone_pale", segs=6)
        for (dz_v, hemi) in ((-0.74, -1), (0.74, 1)):
            # Sculpted Ionic/Corinthian scroll volute spiral on east & west faces
            add_disc_axis_w(sc, mesh, "X", 1038.62, 1038.96, cz + dz_v, y_base + 16.04, 0.31, "wih_sandstone_trim", segs=8)
            add_disc_axis_w(sc, mesh, "X", 1038.92, 1039.03, cz + dz_v, y_base + 16.04, 0.12, "wih_relief_gold", segs=6)
            add_disc_axis_w(sc, mesh, "X", 1037.28, 1037.62, cz + dz_v, y_base + 16.04, 0.31, "wih_sandstone_trim", segs=8)
        box_w(sc, mesh, 1036.75, 1039.45, cz - 1.22, cz + 1.22, y_base + 16.45, y_base + 16.88, "wih_sandstone_trim", skip_bottom=False)

    # Inner wall pilasters framing doorway (with gold necking bands)
    for cz in (port_z0 + 1.2, port_z1 - 1.2, -6939.6, -6926.4):
        cyl_w(sc, mesh, 1033.5, cz, y_base + 1.35, y_base + 16.2, 0.72, "wih_sandstone_trim", segs=12)
        cyl_w(sc, mesh, 1033.5, cz, y_base + 15.85, y_base + 16.02, 0.76, "wih_quoin_mat", segs=12)

    # Entablature (three bands) + finer dentil cornice + frieze panels
    box_w(sc, mesh, 1031.4, 1040.0, port_z0 - 0.6, port_z1 + 0.6, y_base + 16.88, y_base + 17.55, "wih_sandstone_trim")
    box_w(sc, mesh, 1031.2, 1040.2, port_z0 - 0.8, port_z1 + 0.8, y_base + 17.55, y_base + 18.35, "wih_sandstone_pale")
    box_w(sc, mesh, 1031.0, 1040.5, port_z0 - 1.1, port_z1 + 1.1, y_base + 18.35, y_base + 19.2, "wih_sandstone_trim")
    # Cycle 4: fine 58-block dentil cornice along East eave + side returns wrapping N & S ends
    n_dent = 58
    for i in range(n_dent):
        dz = port_z0 - 0.6 + (port_z1 - port_z0 + 1.2) * (i + 0.5) / n_dent
        box_w(sc, mesh, 1040.50, 1040.86, dz - 0.135, dz + 0.135, y_base + 18.44, y_base + 18.93, "wih_sandstone_trim", skip_bottom=False)
    for z_end, sgn in ((port_z0 - 1.1, -1.0), (port_z1 + 1.1, 1.0)):
        n_side = 12
        for i in range(n_side):
            dx_s = 1031.2 + (1040.3 - 1031.2) * (i + 0.5) / n_side
            box_w(sc, mesh, dx_s - 0.15, dx_s + 0.15, z_end - (0.34 if sgn < 0 else 0.0), z_end + (0.34 if sgn > 0 else 0.0),
                  y_base + 18.44, y_base + 18.93, "wih_sandstone_trim", skip_bottom=False)
    # Stepped cornice bed-mould & corona fillet
    box_w(sc, mesh, 1039.8, 1040.66, port_z0 - 0.94, port_z1 + 0.94, y_base + 18.93, y_base + 19.12, "wih_sandstone_trim", skip_bottom=False)
    box_w(sc, mesh, 1030.8, 1040.72, port_z0 - 1.28, port_z1 + 1.28, y_base + 19.06, y_base + 19.24, "wih_sandstone_trim", skip_bottom=False)
    # Frieze relief medallions / triglyph panels on East face
    for i in range(9):
        fz = port_z0 + 1.8 + (port_z1 - port_z0 - 3.6) * i / 8.0
        box_w(sc, mesh, 1040.18, 1040.46, fz - 0.56, fz + 0.56, y_base + 17.68, y_base + 18.22, "wih_sandstone_trim", skip_bottom=False)
        add_disc_axis_w(sc, mesh, "X", 1040.44, 1040.56, fz, y_base + 17.95, 0.23, "wih_relief_gold", segs=8)

    # --- 4b. CYCLE 4: DEEP COFFERED PORTICO SOFFIT WITH ROSETTE BOSSES ---
    # Underside of entablature is at y_base + 16.88 = 303.28. Drop deep timber/stone coffer ribs below it.
    soff_y = y_base + 16.88
    cof_x0, cof_x1 = 1031.55, 1039.25
    cof_z0, cof_z1 = port_z0 + 0.65, port_z1 - 0.65
    rib_drop = 0.46
    rib_w = 0.13
    xs_div = [cof_x0 + (cof_x1 - cof_x0) * i / 3.0 for i in range(4)]
    n_zb = 10
    zs_div = [cof_z0 + (cof_z1 - cof_z0) * j / float(n_zb) for j in range(n_zb + 1)]
    for xd in xs_div:
        soffit_beam_w(sc, mesh, xd - rib_w, xd + rib_w, cof_z0 - rib_w, cof_z1 + rib_w, soff_y - rib_drop, soff_y, "wih_sandstone_trim")
    for zd in zs_div:
        soffit_beam_w(sc, mesh, cof_x0 - rib_w, cof_x1 + rib_w, zd - rib_w, zd + rib_w, soff_y - rib_drop, soff_y, "wih_sandstone_trim")
    # Secondary stepped inner coffer moulding frame & gilded rosette boss inside every coffer cell
    for ix in range(3):
        for jz in range(n_zb):
            cx_c = 0.5 * (xs_div[ix] + xs_div[ix + 1])
            cz_c = 0.5 * (zs_div[jz] + zs_div[jz + 1])
            cell_w = (xs_div[ix + 1] - xs_div[ix]) - 2.0 * rib_w
            cell_l = (zs_div[jz + 1] - zs_div[jz]) - 2.0 * rib_w
            # Recessed inner frame lip (hanging 0.14 m below soffit)
            soffit_beam_w(sc, mesh, xs_div[ix] + rib_w + 0.18, xs_div[ix] + rib_w + 0.27,
                          zs_div[jz] + rib_w + 0.18, zs_div[jz + 1] - rib_w - 0.18, soff_y - 0.14, soff_y, "wih_sandstone_pale")
            soffit_beam_w(sc, mesh, xs_div[ix + 1] - rib_w - 0.27, xs_div[ix + 1] - rib_w - 0.18,
                          zs_div[jz] + rib_w + 0.18, zs_div[jz + 1] - rib_w - 0.18, soff_y - 0.14, soff_y, "wih_sandstone_pale")
            soffit_beam_w(sc, mesh, xs_div[ix] + rib_w + 0.18, xs_div[ix + 1] - rib_w - 0.18,
                          zs_div[jz] + rib_w + 0.18, zs_div[jz] + rib_w + 0.27, soff_y - 0.14, soff_y, "wih_sandstone_pale")
            soffit_beam_w(sc, mesh, xs_div[ix] + rib_w + 0.18, xs_div[ix + 1] - rib_w - 0.18,
                          zs_div[jz + 1] - rib_w - 0.27, zs_div[jz + 1] - rib_w - 0.18, soff_y - 0.14, soff_y, "wih_sandstone_pale")
            if cell_w > 0.8 and cell_l > 1.0:
                # central stepped rosette boss
                cone_w(sc, mesh, cx_c, cz_c, soff_y - 0.60, soff_y - 0.30, 0.07, 0.24, "wih_relief_gold", segs=6)
                cyl_w(sc, mesh, cx_c, cz_c, soff_y - 0.30, soff_y - 0.12, 0.30, "wih_sandstone_pale", segs=6)

    # Main classical triangular pediment + slate roof + ornate tympanum relief
    eave_y = y_base + 19.2
    apex_y = y_base + 23.6
    add_structural_pediment(sc, mesh, "X", 1039.4, 1, port_z0 + 0.2, port_z1 - 0.2, eave_y, apex_y - eave_y, 0.75,
                            "wih_sandstone_pale", "palace_roof_slate_mat", "wih_sandstone_trim")
    # --- 4c. CYCLE 6: HIGH-RELIEF ALLEGORICAL SCULPTURE GROUP (bold two-tone ivory carving, dark recess) ---
    xr = 1040.10
    # Deep recessed tympanum wall field (dark bronze-umber shadow so bright ivory figures / gold accents pop).
    # The structural pediment's own inset face sits at x=1040.21; overlay 20 mm proud of it.
    x_tfield = 1040.232
    tri_field = [sc.to_local(x_tfield, y, z) for (y, z) in (
        (eave_y + 0.12, port_z0 + 0.72), (eave_y + 0.12, port_z1 - 0.72), (apex_y - 0.26, z_mid))]
    mesh.add_face([mesh.add_vert(*p) for p in tri_field], "wih_tympanum_deep",
                  uvs=[(0.0, 0.0), (3.0, 0.0), (1.5, 1.2)])
    # warm ochre horizon glow band along the base of the tympanum (classical chiaroscuro backdrop)
    tri_band = [sc.to_local(x_tfield + 0.010, y, z) for (y, z) in (
        (eave_y + 0.16, port_z0 + 1.35), (eave_y + 0.16, port_z1 - 1.35),
        (eave_y + 0.92, port_z1 - 2.75), (eave_y + 0.92, port_z0 + 2.75))]
    mesh.add_face([mesh.add_vert(*p) for p in tri_band], "wih_ochre_deep",
                  uvs=[(0.0, 0.0), (4.0, 0.0), (3.4, 0.5), (0.6, 0.5)])
    # Sculpted central heraldic cartouche: layered escutcheon, scroll volutes, drapery swags & crown crest
    box_w(sc, mesh, 1040.14, 1040.44, z_mid - 1.42, z_mid + 1.42, eave_y + 0.62, eave_y + 3.06, "wih_relief_gold", skip_bottom=False)
    box_w(sc, mesh, 1040.42, 1040.60, z_mid - 0.88, z_mid + 0.88, eave_y + 1.02, eave_y + 2.64, "wih_sandstone_trim", skip_bottom=False)
    add_disc_axis_w(sc, mesh, "X", 1040.56, 1040.72, z_mid, eave_y + 1.86, 0.62, "wih_relief_gold", segs=10)
    add_disc_axis_w(sc, mesh, "X", 1040.70, 1040.79, z_mid, eave_y + 1.86, 0.36, "wih_sandstone_pale", segs=8)
    add_disc_axis_w(sc, mesh, "X", 1040.77, 1040.86, z_mid, eave_y + 1.86, 0.16, "wih_relief_gold", segs=6)
    add_disc_axis_w(sc, mesh, "X", 1040.68, 1040.78, z_mid, eave_y + 1.86, 0.71, "wih_statue_rim", segs=10, cap_outer=False)
    # Cartouche scrolled shoulders & pendant (Cycle 8: bright volute rim-light edge rings)
    for side in (-1, 1):
        add_disc_axis_w(sc, mesh, "X", 1040.26, 1040.50, z_mid + side * 1.50, eave_y + 1.90, 0.40, "wih_relief_gold", segs=8)
        add_disc_axis_w(sc, mesh, "X", 1040.46, 1040.55, z_mid + side * 1.50, eave_y + 1.90, 0.17, "wih_sandstone_pale", segs=6)
        add_disc_axis_w(sc, mesh, "X", 1040.48, 1040.57, z_mid + side * 1.50, eave_y + 1.90, 0.50, "wih_statue_rim", segs=8, cap_outer=False)
        add_disc_axis_w(sc, mesh, "X", 1040.24, 1040.44, z_mid + side * 1.50, eave_y + 1.90, 0.47, "wih_statue_rim", segs=8, cap_outer=False)
        # vertical rim bead framing cartouche
        box_w(sc, mesh, 1040.40, 1040.54, z_mid + side * 1.12 - 0.09, z_mid + side * 1.12 + 0.09,
              eave_y + 0.78, eave_y + 2.98, "wih_sandstone_pale", skip_bottom=False)
        # draped swag garlands looping outward from cartouche to inner figure shoulders
        for k in range(3):
            zz_a = z_mid + side * (1.75 + 0.30 * k)
            yy_a = eave_y + 2.32 - 0.34 * k - 0.14 * (k == 1)
            zz_b = z_mid + side * (2.18 + 0.32 * k)
            yy_b = eave_y + 1.92 - 0.22 * k
            rod_between_w(sc, mesh, (1040.36, yy_a, zz_a), (1040.36, yy_b, zz_b), 0.095, 0.075,
                          "wih_sandstone_pale" if k != 1 else "wih_relief_gold", segs=5)
    add_disc_axis_w(sc, mesh, "X", 1040.24, 1040.48, z_mid, eave_y + 0.54, 0.34, "wih_relief_gold", segs=8)
    # Crown / crest above shield: diadem band, three orbs, central cross finial
    box_w(sc, mesh, 1040.20, 1040.54, z_mid - 0.92, z_mid + 0.92, eave_y + 3.04, eave_y + 3.28, "wih_relief_gold", skip_bottom=False)
    box_w(sc, mesh, 1040.28, 1040.50, z_mid - 0.64, z_mid + 0.64, eave_y + 3.28, eave_y + 3.42, "wih_sandstone_pale", skip_bottom=False)
    for k_or, (dz_or, r_or, y_or) in enumerate(((0.0, 0.19, eave_y + 3.62), (-0.62, 0.13, eave_y + 3.48), (0.62, 0.13, eave_y + 3.48))):
        lathe_smooth_w(sc, mesh, 1040.38, z_mid + dz_or,
                       [(y_or - r_or, 0.04), (y_or - r_or * 0.55, r_or * 0.78), (y_or, r_or),
                        (y_or + r_or * 0.55, r_or * 0.78), (y_or + r_or, 0.04)],
                       "wih_relief_gold", segs=7, cap_top=True)
    cone_w(sc, mesh, 1040.38, z_mid, eave_y + 3.74, eave_y + 4.16, 0.11, 0.045, "wih_relief_gold", segs=6)
    box_w(sc, mesh, 1040.30, 1040.46, z_mid - 0.26, z_mid + 0.26, eave_y + 3.86, eave_y + 3.97, "wih_relief_gold", skip_bottom=False)
    # Flanking sculpted allegorical figures: inner standing pairs, winged genius pairs, outer reclining pairs
    figure_specs = [
        # (offset, base_y, height, style)
        (2.95, eave_y + 0.48, 2.86, "standing"),
        (5.78, eave_y + 0.54, 2.04, "winged_hero"),
        (8.78, eave_y + 0.58, 1.36, "reclining"),
    ]
    for side in (-1, 1):
        for off, fy, fh, fstyle in figure_specs:
            fz = z_mid + side * off
            add_pediment_figure_w(sc, mesh, xr, fz, fy, fh, style=fstyle, side=side)
        # Recessed rosette/star medallions near outer pediment corners
        for off2, r_med in ((11.35, 0.32), (13.25, 0.21)):
            fz = z_mid + side * off2
            if abs(fz - z_mid) < (port_z1 - port_z0) * 0.5 - 0.8:
                add_disc_axis_w(sc, mesh, "X", 1040.20, 1040.42, fz, eave_y + 0.62, r_med, "wih_relief_gold", segs=8)
                add_disc_axis_w(sc, mesh, "X", 1040.40, 1040.50, fz, eave_y + 0.62, r_med * 0.45, "wih_sandstone_pale", segs=6)
    # Acroteria (classical pedestals + carved palms/urns) on pediment apex & corners
    add_urn_pedestal(sc, mesh, 1039.7, z_mid, apex_y + 0.02, scale=1.15)
    add_urn_pedestal(sc, mesh, 1039.6, port_z0 + 0.35, eave_y + 0.02, scale=0.95)
    add_urn_pedestal(sc, mesh, 1039.6, port_z1 - 0.35, eave_y + 0.02, scale=0.95)

    # --- 5. ENRICHED OCTAGONAL CUPOLA DOME (ctr (1003.2, -6930.6)) ---
    dome_x, dome_z = 1003.2, -6930.6
    # Drum base extends down into main roof/main block so cupola is structurally connected (zero levitation)
    box_w(sc, mesh, dome_x - 8.2, dome_x + 8.2, dome_z - 10.2, dome_z + 10.2, y_base + 18.8, y_base + 24.4, "wih_sandstone_pale")
    box_w(sc, mesh, dome_x - 8.7, dome_x + 8.7, dome_z - 10.7, dome_z + 10.7, y_base + 24.4, y_base + 25.2, "wih_sandstone_trim")
    # Octagonal drum with cornice rings, engaged pilasters & framed classical windows
    cyl_w(sc, mesh, dome_x, dome_z, y_base + 25.2, y_base + 25.85, 6.35, "wih_sandstone_trim", segs=8)
    cyl_w(sc, mesh, dome_x, dome_z, y_base + 25.85, y_base + 30.35, 6.0, "wih_sandstone_pale", segs=8)
    cyl_w(sc, mesh, dome_x, dome_z, y_base + 30.35, y_base + 31.5, 6.55, "wih_sandstone_trim", segs=8)
    # Welded upper cornice collar bridging into 16-seg dome base ring
    cyl_w(sc, mesh, dome_x, dome_z, y_base + 31.15, y_base + 31.5, 6.15, "wih_sandstone_trim", segs=16, cap_top=False)
    for i in range(8):
        ang_p = 2.0 * math.pi * i / 8
        px = dome_x + 6.05 * math.cos(ang_p)
        pz = dome_z + 6.05 * math.sin(ang_p)
        box_w(sc, mesh, px - 0.42, px + 0.42, pz - 0.42, pz + 0.42, y_base + 25.85, y_base + 30.35, "wih_sandstone_trim", skip_bottom=False)
        ang_w = 2.0 * math.pi * (i + 0.5) / 8
        wx_w = dome_x + 5.92 * math.cos(ang_w)
        wz_w = dome_z + 5.92 * math.sin(ang_w)
        # Framed window pane + sill + header
        box_w(sc, mesh, wx_w - 0.64, wx_w + 0.64, wz_w - 0.64, wz_w + 0.64, y_base + 26.75, y_base + 27.15, "wih_sandstone_trim", skip_bottom=False)
        box_w(sc, mesh, wx_w - 0.58, wx_w + 0.58, wz_w - 0.58, wz_w + 0.58, y_base + 27.15, y_base + 29.65, "glass_palace_mat", skip_bottom=False)
        box_w(sc, mesh, wx_w - 0.66, wx_w + 0.66, wz_w - 0.66, wz_w + 0.66, y_base + 29.65, y_base + 30.05, "wih_sandstone_trim", skip_bottom=False)

    # Smooth curved verdigris copper dome + 16 standing-seam ribs
    dome_rings = [
        (y_base + 31.5, 6.15),
        (y_base + 32.6, 6.05),
        (y_base + 33.9, 5.75),
        (y_base + 35.2, 5.20),
        (y_base + 36.6, 4.35),
        (y_base + 37.9, 3.20),
        (y_base + 38.8, 1.85),
    ]
    lathe_smooth_w(sc, mesh, dome_x, dome_z, dome_rings, "cupola_verdigris_mat", segs=16, cap_top=False)

    # Standing-seam copper ribs along 16 meridians (slightly proud of dome surface)
    n_ribs = 16
    for ri in range(n_ribs):
        ang = 2.0 * math.pi * ri / n_ribs
        a0, a1 = ang - 0.024, ang + 0.024
        for k in range(len(dome_rings) - 1):
            y0, r0 = dome_rings[k]
            y1, r1 = dome_rings[k + 1]
            r0p = r0 + 0.11
            r1p = r1 + 0.11
            q0 = sc.to_local(dome_x + math.cos(a0) * r0p, y0, dome_z + math.sin(a0) * r0p)
            q1 = sc.to_local(dome_x + math.cos(a1) * r0p, y0, dome_z + math.sin(a1) * r0p)
            q2 = sc.to_local(dome_x + math.cos(a1) * r1p, y1, dome_z + math.sin(a1) * r1p)
            q3 = sc.to_local(dome_x + math.cos(a0) * r1p, y1, dome_z + math.sin(a0) * r1p)
            nrm_rad = (math.cos(ang), -math.sin(ang), 0.35)  # local (X=East, Y=North=-world z)
            quad_out_l(mesh, q0, q1, q2, q3, "cupola_rib_mat", nrm_rad)
    # Horizontal copper banding rings on dome
    for (ry, rr) in ((y_base + 34.4, 5.55), (y_base + 36.9, 4.05)):
        cyl_ring_w(sc, mesh, dome_x, dome_z, ry, ry + 0.20, rr + 0.08, "cupola_rib_mat", segs=16, cap_top=False)

    # Lantern cupola: stone sill ring + recessed glass drum + stone frieze ring + collar + dome + finial
    # All rings share exact segs=12 and 2*pi*i/12 vertex angles so every junction welds (<0.04m) into one grounded component.
    lan_y0, lan_y1 = y_base + 38.8, y_base + 41.3
    cyl_w(sc, mesh, dome_x, dome_z, lan_y0, lan_y0 + 0.52, 1.78, "wih_sandstone_trim", segs=12, cap_top=False)
    cyl_ring_w(sc, mesh, dome_x, dome_z, lan_y0 + 0.52, lan_y1 - 0.52, 1.74, "glass_palace_mat", segs=12, cap_top=False)
    cyl_w(sc, mesh, dome_x, dome_z, lan_y1 - 0.52, lan_y1, 1.78, "wih_sandstone_trim", segs=12, cap_top=True)
    # Welded cap collar sharing exact vertex ring with lantern frieze top at y=lan_y1
    cyl_w(sc, mesh, dome_x, dome_z, lan_y1, lan_y1 + 0.25, 1.78, "wih_sandstone_trim", segs=12)
    # Lantern dome cap welded to cap collar top ring (radius 1.78 at lan_y1+0.25)
    cone_w(sc, mesh, dome_x, dome_z, lan_y1 + 0.25, lan_y1 + 2.45, 1.78, 0.25, "cupola_verdigris_mat", segs=12)
    # Welded golden orb & finial spire sharing cone tip vertex ring (radius 0.25 at lan_y1+2.45)
    finial_rings = [
        (lan_y1 + 2.45, 0.25),
        (lan_y1 + 2.75, 0.24),
        (lan_y1 + 3.05, 0.42),
        (lan_y1 + 3.38, 0.28),
        (lan_y1 + 3.70, 0.16),
        (lan_y1 + 4.65, 0.045),
    ]
    lathe_smooth_w(sc, mesh, dome_x, dome_z, finial_rings, "wih_relief_gold", segs=12, cap_top=True)

    # --- 6. ENRICHED CLASSICAL FACADE WINDOWS (ALL 4 SIDES, NO BLANK WALLS) ---
    # East main facade (Corps de Logis) north & south of portico
    add_classical_windows(sc, mesh, "X", 1029.4, 1, -6964.2, -6949.8, 3, [y_base + 2.9, y_base + 10.35, y_base + 14.65],
                          win_w=2.15, win_h=3.35, pediment_levels=[y_base + 10.35], arch_top=True, pilasters=True)
    add_classical_windows(sc, mesh, "X", 1029.4, 1, -6916.2, -6905.4, 2, [y_base + 2.9, y_base + 10.35, y_base + 14.65],
                          win_w=2.15, win_h=3.35, pediment_levels=[y_base + 10.35], arch_top=True, pilasters=True)
    # West main facade facing Cour d'Honneur
    add_classical_windows(sc, mesh, "X", 1002.0, -1, -6963.0, -6907.0, 6, [y_base + 2.6, y_base + 10.4, y_base + 14.7],
                          win_w=2.15, win_h=3.2, pediment_levels=[y_base + 10.4], arch_top=True, pilasters=True)
    # North wing outer block
    add_classical_windows(sc, mesh, "X", 995.6, 1, -7018.2, -7003.0, 4, [y_base + 2.7, y_base + 10.35, y_base + 14.7],
                          win_w=2.0, win_h=3.1, pediment_levels=[y_base + 10.35], arch_top=True, pilasters=True)
    add_classical_windows(sc, mesh, "X", 957.4, -1, -7018.2, -7003.0, 3, [y_base + 2.7, y_base + 10.35, y_base + 14.7],
                          win_w=2.0, win_h=3.1, pediment_levels=[y_base + 10.35], pilasters=True)
    add_classical_windows(sc, mesh, "Z", -7019.4, -1, 961.6, 991.4, 4, [y_base + 2.7, y_base + 10.35, y_base + 14.7],
                          win_w=2.0, win_h=3.1, pediment_levels=[y_base + 10.35], pilasters=True)
    # Exposed part of north wing south face (x 957.4..966.4) facing south
    add_classical_windows(sc, mesh, "Z", -7002.2, 1, 958.2, 965.8, 1, [y_base + 2.7, y_base + 10.35, y_base + 14.7],
                          win_w=1.9, win_h=3.1, pediment_levels=[y_base + 10.35])
    # Transition block: SOUTH FACE FACING COUR D'HONNEUR at z=-6991.2 (x 967..1003) -- tall classical pedimented!
    add_classical_windows(sc, mesh, "Z", -6991.2, 1, 967.2, 1003.0, 5, [y_base + 2.7, y_base + 10.35, y_base + 14.5],
                          win_w=2.2, win_h=3.15, pediment_levels=[y_base + 10.35], arch_top=True, pilasters=True,
                          surround_mat="wih_sandstone_pale")
    # Transition block west & east faces
    add_classical_windows(sc, mesh, "X", 966.4, -1, -7000.8, -6992.2, 2, [y_base + 2.7, y_base + 10.35, y_base + 14.5],
                          win_w=1.9, win_h=3.0, pediment_levels=[y_base + 10.35])
    add_classical_windows(sc, mesh, "X", 1013.6, 1, -7000.8, -6992.2, 2, [y_base + 2.7, y_base + 10.35, y_base + 14.5],
                          win_w=1.9, win_h=3.0, pediment_levels=[y_base + 10.35])
    # North gallery: WEST face facing Cour d'Honneur at x=1004.4 (z -6990..-6966) + East face
    add_classical_windows(sc, mesh, "X", 1004.4, -1, -6989.6, -6966.2, 4, [y_base + 2.7, y_base + 10.15, y_base + 14.0],
                          win_w=2.05, win_h=2.95, pediment_levels=[y_base + 10.15], arch_top=True, pilasters=True)
    add_classical_windows(sc, mesh, "X", 1015.8, 1, -6989.6, -6966.2, 4, [y_base + 2.7, y_base + 10.15, y_base + 14.0],
                          win_w=2.05, win_h=2.95, pediment_levels=[y_base + 10.15], pilasters=True)
    # South gallery: WEST face facing Cour d'Honneur at x=1003.0 (z -6904..-6879) + East face
    add_classical_windows(sc, mesh, "X", 1003.0, -1, -6903.4, -6879.2, 4, [y_base + 2.7, y_base + 10.15, y_base + 14.0],
                          win_w=2.05, win_h=2.95, pediment_levels=[y_base + 10.15], arch_top=True, pilasters=True)
    add_classical_windows(sc, mesh, "X", 1018.6, 1, -6903.4, -6879.2, 4, [y_base + 2.7, y_base + 10.15, y_base + 14.0],
                          win_w=2.05, win_h=2.95, pediment_levels=[y_base + 10.15], pilasters=True)
    # South wing outer block:
    # ** NORTH FACE FACING COUR D'HONNEUR at z=-6878.2 (x 951..995) -- tall classical pedimented windows! **
    add_classical_windows(sc, mesh, "Z", -6878.2, -1, 951.2, 995.2, 7, [y_base + 2.7, y_base + 10.35, y_base + 14.6],
                          win_w=2.15, win_h=3.20, pediment_levels=[y_base + 10.35], arch_top=True, pilasters=True,
                          surround_mat="wih_sandstone_pale")
    # East face of south wing (x=998.6)
    add_classical_windows(sc, mesh, "X", 998.6, 1, -6876.8, -6852.8, 4, [y_base + 2.7, y_base + 10.35, y_base + 14.6],
                          win_w=2.0, win_h=3.1, pediment_levels=[y_base + 10.35], arch_top=True, pilasters=True)
    # West face of south wing (x=947.4)
    add_classical_windows(sc, mesh, "X", 947.4, -1, -6876.8, -6852.8, 3, [y_base + 2.7, y_base + 10.35, y_base + 14.6],
                          win_w=2.0, win_h=3.1, pediment_levels=[y_base + 10.35], pilasters=True)
    # South face of south wing (z=-6851.4)
    add_classical_windows(sc, mesh, "Z", -6851.4, 1, 951.6, 994.8, 6, [y_base + 2.7, y_base + 10.35, y_base + 14.6],
                          win_w=2.0, win_h=3.1, pediment_levels=[y_base + 10.35], pilasters=True)
    # Corner pavilion outer faces (simple classical windows)
    add_classical_windows(sc, mesh, "X", 976.9, 1, -7016.5, -7006.5, 2, [y_base + 2.8, y_base + 10.6, y_base + 14.9],
                          win_w=2.0, win_h=3.1, pediment_levels=[y_base + 10.6])
    add_classical_windows(sc, mesh, "Z", -7019.3, -1, 960.0, 976.0, 3, [y_base + 2.8, y_base + 10.6, y_base + 14.9],
                          win_w=2.0, win_h=3.1, pediment_levels=[y_base + 10.6])
    add_classical_windows(sc, mesh, "X", 952.1, -1, -6867.2, -6857.8, 2, [y_base + 2.8, y_base + 10.6, y_base + 14.9],
                          win_w=2.0, win_h=3.1, pediment_levels=[y_base + 10.6])
    add_classical_windows(sc, mesh, "Z", -6854.6, 1, 953.0, 969.0, 3, [y_base + 2.8, y_base + 10.6, y_base + 14.9],
                          win_w=2.0, win_h=3.1, pediment_levels=[y_base + 10.6])

    # --- 6b. CYCLE 3: PROUD CORNER QUOINS & HORIZONTAL RUSTICATION BANDING ON PALACE WINGS ---
    # Shallow relief: proud 0.13-0.16m alternating quoin stones wrap all major wing corners
    quoin_specs = [
        # Corps de Logis corners (x=1029.4..1030 & 1001.8, z=-6965.4..-6966 & -6904.6..-6904)
        (1029.9, -6965.8, -1, 1, y_base + 1.0, y_base + 17.5),
        (1029.9, -6904.4, -1, -1, y_base + 1.0, y_base + 17.5),
        (1001.7, -6965.8, 1, 1, y_base + 1.0, y_base + 17.5),
        (1001.7, -6904.4, 1, -1, y_base + 1.0, y_base + 17.5),
        # North Wing outer corners
        (995.9, -7019.5, -1, 1, y_base + 1.0, y_base + 16.6),
        (957.1, -7019.5, 1, 1, y_base + 1.0, y_base + 16.6),
        (957.1, -7002.1, 1, -1, y_base + 1.0, y_base + 16.6),
        (995.9, -7002.1, -1, -1, y_base + 1.0, y_base + 16.6),
        # Transition block corners
        (966.1, -6991.1, 1, -1, y_base + 1.0, y_base + 16.0),
        (966.1, -7002.3, 1, 1, y_base + 1.0, y_base + 16.0),
        (1013.9, -6991.1, -1, -1, y_base + 1.0, y_base + 16.0),
        # North & South gallery corners
        (1004.2, -6991.3, 1, 1, y_base + 1.0, y_base + 15.5),
        (1004.2, -6965.3, 1, -1, y_base + 1.0, y_base + 15.5),
        (1016.0, -6991.3, -1, 1, y_base + 1.0, y_base + 15.5),
        (1016.0, -6965.3, -1, -1, y_base + 1.0, y_base + 15.5),
        (1002.8, -6904.9, 1, 1, y_base + 1.0, y_base + 15.5),
        (1002.8, -6878.1, 1, -1, y_base + 1.0, y_base + 15.5),
        (1018.8, -6904.9, -1, 1, y_base + 1.0, y_base + 15.5),
        (1018.8, -6878.1, -1, -1, y_base + 1.0, y_base + 15.5),
        # South Wing corners
        (998.9, -6878.3, -1, 1, y_base + 1.0, y_base + 16.4),
        (947.1, -6878.3, 1, 1, y_base + 1.0, y_base + 16.4),
        (947.1, -6851.3, 1, -1, y_base + 1.0, y_base + 16.4),
        (998.9, -6851.3, -1, -1, y_base + 1.0, y_base + 16.4),
        # End pavilions corners (NW & SW)
        (976.8, -7019.3, -1, 1, y_base + 1.0, y_base + 18.8),
        (959.2, -7019.3, 1, 1, y_base + 1.0, y_base + 18.8),
        (969.8, -6854.7, -1, -1, y_base + 1.0, y_base + 18.8),
        (952.2, -6854.7, 1, -1, y_base + 1.0, y_base + 18.8),
    ]
    for qcx, qcz, qdx, qdz, qy0, qy1 in quoin_specs:
        add_quoin_corner(sc, mesh, qcx, qcz, qy0, qy1, qdx, qdz, n_stones=8, thick=0.24, proud=0.15, long_arm=0.72, mat="wih_quoin_mat")

    # Horizontal proud rusticated base-course bands wrapping the wing facades (strictly sub-sill base bands)
    band_ys_main = [y_base + 1.18, y_base + 1.46, y_base + 1.74, y_base + 2.02]
    band_ys_wing = [y_base + 1.16, y_base + 1.44, y_base + 1.72, y_base + 2.00]
    # Corps de Logis East & West faces
    add_rustication_courses(sc, mesh, "X", 1029.4, 1, -6964.8, -6949.4, band_ys_main, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    add_rustication_courses(sc, mesh, "X", 1029.4, 1, -6916.4, -6905.2, band_ys_main, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    add_rustication_courses(sc, mesh, "X", 1002.0, -1, -6964.0, -6906.0, band_ys_main, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    # North wing, transition, south wing outer & courtyard faces
    add_rustication_courses(sc, mesh, "X", 995.6, 1, -7018.8, -7002.6, band_ys_wing, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    add_rustication_courses(sc, mesh, "X", 957.4, -1, -7018.8, -7002.6, band_ys_wing, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    add_rustication_courses(sc, mesh, "Z", -7019.4, -1, 957.6, 995.4, band_ys_wing, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    add_rustication_courses(sc, mesh, "Z", -6991.2, 1, 966.8, 1013.2, band_ys_wing, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    add_rustication_courses(sc, mesh, "X", 998.6, 1, -6877.6, -6852.0, band_ys_wing, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    add_rustication_courses(sc, mesh, "X", 947.4, -1, -6877.6, -6852.0, band_ys_wing, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    add_rustication_courses(sc, mesh, "Z", -6878.2, -1, 947.8, 998.2, band_ys_wing, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    add_rustication_courses(sc, mesh, "Z", -6851.4, 1, 947.8, 998.2, band_ys_wing, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    add_rustication_courses(sc, mesh, "X", 1004.4, -1, -6990.8, -6965.8, band_ys_wing, band_h=0.14, proud=0.11, mat="wih_quoin_mat")
    add_rustication_courses(sc, mesh, "X", 1003.0, -1, -6904.4, -6878.8, band_ys_wing, band_h=0.14, proud=0.11, mat="wih_quoin_mat")

    # --- 6c. CYCLE 6: SANDSTONE WEATHERING v6 — SOOT CURTAINS, BALUSTRADE-JOINT SOOT & PLINTH SPLASH BANDS ---
    # AlphaMode=BLEND quads hung 12-16 mm proud. v6 160px sheet with per-span U decorrelation
    # (kills tiling repeat), top-V slice for balustrade-joint soot and flipped V for base plinth damp.
    # 1) Long cornice curtains wrapping outer walls (auto U offset + 2.65 m repeat)
    add_weather_curtain_w(sc, mesh, "X", 1029.4, 1, -6964.9, -6949.3, y_base + 18.50, 4.15)
    add_weather_curtain_w(sc, mesh, "X", 1029.4, 1, -6916.5, -6905.1, y_base + 18.50, 4.15)
    add_weather_curtain_w(sc, mesh, "X", 1002.0, -1, -6964.5, -6905.5, y_base + 18.50, 4.25)
    add_weather_curtain_w(sc, mesh, "X", 995.6, 1, -7018.9, -7002.5, y_base + 16.60, 3.10)
    add_weather_curtain_w(sc, mesh, "X", 957.4, -1, -7018.9, -7002.5, y_base + 16.60, 3.10)
    add_weather_curtain_w(sc, mesh, "Z", -7019.4, -1, 957.5, 995.5, y_base + 16.60, 3.10)
    add_weather_curtain_w(sc, mesh, "Z", -6991.2, 1, 966.7, 1013.3, y_base + 16.00, 2.95)
    add_weather_curtain_w(sc, mesh, "X", 998.6, 1, -6878.3, -6851.9, y_base + 16.40, 3.05)
    add_weather_curtain_w(sc, mesh, "X", 947.4, -1, -6878.3, -6851.9, y_base + 16.40, 3.05)
    add_weather_curtain_w(sc, mesh, "Z", -6878.2, -1, 947.7, 998.3, y_base + 16.40, 3.05)
    add_weather_curtain_w(sc, mesh, "Z", -6851.4, 1, 947.7, 998.3, y_base + 16.40, 3.05)
    add_weather_curtain_w(sc, mesh, "X", 1004.4, -1, -6991.0, -6965.4, y_base + 15.40, 2.85)
    add_weather_curtain_w(sc, mesh, "X", 1003.0, -1, -6904.6, -6878.6, y_base + 15.40, 2.85)
    add_weather_curtain_w(sc, mesh, "X", 1015.8, 1, -6991.0, -6965.4, y_base + 15.40, 2.85)
    add_weather_curtain_w(sc, mesh, "X", 1018.6, 1, -6904.6, -6878.6, y_base + 15.40, 2.85)
    # 2) String-course / mid-wall soot streaks
    add_weather_curtain_w(sc, mesh, "X", 1029.4, 1, -6964.9, -6949.3, y_base + 9.55, 2.35)
    add_weather_curtain_w(sc, mesh, "X", 1029.4, 1, -6916.5, -6905.1, y_base + 9.55, 2.35)
    add_weather_curtain_w(sc, mesh, "X", 1002.0, -1, -6964.5, -6905.5, y_base + 9.55, 2.45)
    add_weather_curtain_w(sc, mesh, "Z", -6878.2, -1, 947.8, 998.2, y_base + 9.55, 2.45)
    add_weather_curtain_w(sc, mesh, "Z", -6991.2, 1, 966.8, 1013.2, y_base + 9.55, 2.35)
    # 3) Window-sill rain-streak curtains matching every window group
    def _sill_streaks(face_axis, wall_coord, outward, start, end, n_bays, y_levels, win_w, height=1.22):
        span = (end - start) / float(n_bays)
        for yl in y_levels:
            for ib in range(n_bays):
                c = start + span * (ib + 0.5)
                add_weather_sill_w(sc, mesh, face_axis, wall_coord, outward, c, win_w + 0.62, yl - 0.20, height=height)
    _sill_streaks("X", 1029.4, 1, -6964.2, -6949.8, 3, [y_base + 2.9, y_base + 10.35, y_base + 14.65], 2.15)
    _sill_streaks("X", 1029.4, 1, -6916.2, -6905.4, 2, [y_base + 2.9, y_base + 10.35, y_base + 14.65], 2.15)
    _sill_streaks("X", 1002.0, -1, -6963.0, -6907.0, 6, [y_base + 2.6, y_base + 10.4, y_base + 14.7], 2.15)
    _sill_streaks("X", 995.6, 1, -7018.2, -7003.0, 4, [y_base + 2.7, y_base + 10.35, y_base + 14.7], 2.0)
    _sill_streaks("X", 957.4, -1, -7018.2, -7003.0, 3, [y_base + 2.7, y_base + 10.35, y_base + 14.7], 2.0)
    _sill_streaks("Z", -7019.4, -1, 961.6, 991.4, 4, [y_base + 2.7, y_base + 10.35, y_base + 14.7], 2.0)
    _sill_streaks("Z", -6991.2, 1, 967.2, 1003.0, 5, [y_base + 2.7, y_base + 10.35, y_base + 14.5], 2.2)
    _sill_streaks("X", 1004.4, -1, -6989.6, -6966.2, 4, [y_base + 2.7, y_base + 10.15, y_base + 14.0], 2.05)
    _sill_streaks("X", 1015.8, 1, -6989.6, -6966.2, 4, [y_base + 2.7, y_base + 10.15, y_base + 14.0], 2.05)
    _sill_streaks("X", 1003.0, -1, -6903.4, -6879.2, 4, [y_base + 2.7, y_base + 10.15, y_base + 14.0], 2.05)
    _sill_streaks("X", 1018.6, 1, -6903.4, -6879.2, 4, [y_base + 2.7, y_base + 10.15, y_base + 14.0], 2.05)
    _sill_streaks("Z", -6878.2, -1, 951.2, 995.2, 7, [y_base + 2.7, y_base + 10.35, y_base + 14.6], 2.15)
    _sill_streaks("X", 998.6, 1, -6876.8, -6852.8, 4, [y_base + 2.7, y_base + 10.35, y_base + 14.6], 2.0)
    _sill_streaks("X", 947.4, -1, -6876.8, -6852.8, 3, [y_base + 2.7, y_base + 10.35, y_base + 14.6], 2.0)
    _sill_streaks("Z", -6851.4, 1, 951.6, 994.8, 6, [y_base + 2.7, y_base + 10.35, y_base + 14.6], 2.0)
    # 4) Portico entablature/cornice streaks & pediment base soot curtain
    add_weather_curtain_w(sc, mesh, "X", 1040.18, 1, port_z0 + 0.6, port_z1 - 0.6, y_base + 17.55, 0.70)
    add_weather_curtain_w(sc, mesh, "X", 1039.42, 1, port_z0 + 0.9, port_z1 - 0.9, eave_y + 0.16, 0.32)
    # 5) Courtyard podium retaining-wall joint streaks
    add_weather_curtain_w(sc, mesh, "X", 979.75, -1, -6955.6, -6946.2, 288.42, 1.45)
    add_weather_curtain_w(sc, mesh, "X", 979.75, -1, -6919.8, -6910.4, 288.42, 1.45)
    # 6) CYCLE 6: Balustrade-joint soot bands (top-30% V slice of the v6 weather sheet)
    #    -- Courtyard podium west balustrades (y_upper = 288.50 set in 7b)
    add_soot_band_w(sc, mesh, "X", 980.30, -1, -6955.6, -6946.2, 288.53, 0.52, width_m=1.55, u_off=0.35, mat="WIH_WeatherMossDE")
    add_soot_band_w(sc, mesh, "X", 980.30, -1, -6919.8, -6910.4, 288.53, 0.52, width_m=1.55, u_off=1.25)
    #    -- East parvis terrace balustrades (lake-facing upper rim)
    add_soot_band_w(sc, mesh, "X", 1032.25, 1, -6964.6, -6950.4, y_base + 0.36, 0.58, width_m=1.60, u_off=0.70)
    add_soot_band_w(sc, mesh, "X", 1032.25, 1, -6915.6, -6905.4, y_base + 0.36, 0.58, width_m=1.60, u_off=1.90)
    #    -- Roof balustrade joints on the Corps de Logis east / north-wing / south-wing cornice lines
    add_soot_band_w(sc, mesh, "X", 1029.45, 1, -6964.5, -6905.5, y_base + 19.42, 0.34, width_m=1.70, u_off=0.55)
    add_soot_band_w(sc, mesh, "X", 1002.05, -1, -6964.0, -6906.0, y_base + 19.42, 0.34, width_m=1.70, u_off=1.60)
    add_soot_band_w(sc, mesh, "Z", -6878.25, -1, 947.8, 998.2, y_base + 17.66, 0.32, width_m=1.70, u_off=0.95, mat="WIH_WeatherMossDE")
    add_soot_band_w(sc, mesh, "X", 947.45, -1, -6878.0, -6851.4, y_base + 17.66, 0.32, width_m=1.70, u_off=2.05, mat="WIH_WeatherMossDE")
    # Cycle 8: moss-tinted roof-parapet joint bands on north wing north face & north wing west edge
    add_soot_band_w(sc, mesh, "Z", -7019.45, -1, 957.6, 995.4, y_base + 17.92, 0.34, width_m=1.70, u_off=0.45, mat="WIH_WeatherMossDE")
    add_soot_band_w(sc, mesh, "X", 957.45, -1, -7019.2, -7002.2, y_base + 17.92, 0.34, width_m=1.70, u_off=1.15, mat="WIH_WeatherMossDE")
    #    -- Courtyard west entrance balustrades (ground-following 2-piece joints)
    for (za, zb, uo) in ((-6990.8, -6952.5, 0.40), (-6913.5, -6880.2, 1.70)):
        zm = 0.5 * (za + zb)
        gyb = sc.ground_y(946.2, zm)
        add_soot_band_w(sc, mesh, "X", 946.20, -1, za, zb, gyb + 0.14, 0.50, width_m=1.60, u_off=uo)
    # 7) CYCLE 6/7: Plinth splash-darkening bands (flipped V slice following live FSB ground; spans wrap
    #    0.25 m past each corner so perpendicular faces meet cleanly; north-facing faces use moss variant)
    add_plinth_damp_strip(sc, mesh, "X", 1032.0, 1, -6965.2, -6904.8, height=0.78, step=3.2)      # east parvis retaining wall
    add_plinth_damp_strip(sc, mesh, "X", 979.69, -1, -6955.9, -6909.9, height=0.72, step=3.2)     # courtyard podium retaining wall
    add_plinth_damp_strip(sc, mesh, "X", 995.6, 1, -7019.6, -7002.0, height=0.74, step=3.0)       # north wing east
    add_plinth_damp_strip(sc, mesh, "X", 957.4, -1, -7019.6, -7002.0, height=0.74, step=3.0)      # north wing west
    add_plinth_damp_strip(sc, mesh, "Z", -7019.4, -1, 957.2, 996.0, height=0.76, step=3.2, mat="WIH_WeatherMossDE")   # north wing north
    add_plinth_damp_strip(sc, mesh, "Z", -7002.0, 1, 957.4, 966.0, height=0.70, step=2.6)         # north wing exposed south
    add_plinth_damp_strip(sc, mesh, "X", 966.4, -1, -7002.2, -6991.2, height=0.70, step=2.6)      # transition west
    add_plinth_damp_strip(sc, mesh, "Z", -6991.2, 1, 980.2, 1013.8, height=0.80, step=3.2)        # transition south (east of slab)
    add_plinth_damp_strip(sc, mesh, "X", 1004.4, -1, -6991.4, -6965.2, height=0.76, step=3.0)     # north gallery west
    add_plinth_damp_strip(sc, mesh, "X", 1015.8, 1, -6991.4, -6965.2, height=0.74, step=3.0)      # north gallery east
    add_plinth_damp_strip(sc, mesh, "X", 1003.0, -1, -6905.0, -6878.0, height=0.78, step=3.0)     # south gallery west
    add_plinth_damp_strip(sc, mesh, "X", 1018.6, 1, -6905.0, -6878.0, height=0.74, step=3.0)      # south gallery east
    add_plinth_damp_strip(sc, mesh, "X", 998.6, 1, -6878.3, -6851.2, height=0.76, step=3.2)       # south wing east
    add_plinth_damp_strip(sc, mesh, "X", 947.4, -1, -6878.3, -6851.2, height=0.76, step=3.2)      # south wing west
    add_plinth_damp_strip(sc, mesh, "Z", -6851.4, 1, 947.3, 998.7, height=0.76, step=3.2)         # south wing south
    add_plinth_damp_strip(sc, mesh, "Z", -6878.2, -1, 947.3, 998.7, height=0.72, step=3.2)        # south wing north (courtyard)
    # Cycle 7: moss/lichen variant + corner wraps on north-facing roof/sill curtains
    add_weather_curtain_w(sc, mesh, "Z", -7019.4, -1, 957.5, 995.5, y_base + 16.60, 3.10, mat="WIH_WeatherMossDE")
    add_weather_curtain_w(sc, mesh, "X", 957.4, -1, -7019.2, -7002.2, y_base + 16.60, 3.10, mat="WIH_WeatherMossDE")

    # --- 7. COUR D'HONNEUR TERRACES, PODIUM, GRAND STAIRS & BAROQUE PARTERRES ---
    # 7a. Terrain-conforming lower courtyard paved slab (x=946..980, z=-6991..-6880)
    add_terrain_paved_slab(sc, 946.0, 980.0, -6991.0, -6880.0, "courtyard_flagstone_mat", lift=0.07, base_y=284.2, cell=4.5)

    # 7b. Grand flat Upper Palace Podium (x=980.0..1001.9, z=-6956.0..-6910.0, top 288.50)
    y_upper = 288.50
    box_w(sc, mesh, 980.0, 1001.9, -6956.0, -6910.0, 284.4, y_upper, "courtyard_flagstone_mat", skip_bottom=False)
    # Rusticated sandstone retaining wall on west face of podium (x=979.75..980.2)
    box_w(sc, mesh, 979.75, 980.25, -6956.2, -6910.0, 284.4, y_upper + 0.08, "wih_sandstone_rustic", skip_bottom=False)
    box_w(sc, mesh, 979.65, 980.35, -6956.4, -6909.8, y_upper, y_upper + 0.32, "wih_sandstone_trim", skip_bottom=False)
    # Side retaining cheeks on south/north podium edges near stairs
    box_w(sc, mesh, 980.0, 1001.9, -6956.2, -6955.8, y_upper - 0.2, y_upper + 0.55, "wih_sandstone_trim", skip_bottom=False)
    box_w(sc, mesh, 980.0, 1001.9, -6910.2, -6909.8, y_upper - 0.2, y_upper + 0.55, "wih_sandstone_trim", skip_bottom=False)
    # Podium balustrades along west edge north & south of grand staircase (stair opening z=-6946..-6920)
    add_balustrade(sc, mesh, 980.3, 980.85, -6955.6, -6946.2, y_upper, height=1.10, spacing=2.5)
    add_balustrade(sc, mesh, 980.3, 980.85, -6919.8, -6910.4, y_upper, height=1.10, spacing=2.5)

    # 7c. Monumental central staircase from lower courtyard (~286.7) up to podium (288.50)
    stair_z0, stair_z1 = -6946.0, -6920.0
    n_steps = 10
    y_step0 = 286.64
    rise = (y_upper - y_step0) / n_steps  # 0.186 m
    run = 0.62
    x_stair_start = 980.0 - n_steps * run  # 973.8
    for idx in range(n_steps):
        # idx=0 is bottom (west), idx=n_steps-1 top (east)
        sx0 = x_stair_start + idx * run
        sx1 = min(980.3, sx0 + run + 0.04)
        sy = y_step0 + (idx + 1) * rise
        box_w(sc, mesh, sx0, sx1, stair_z0, stair_z1, 284.4, sy, "wih_sandstone_trim", skip_bottom=False)
        # Anti-slip darker sandstone tread nosing
        box_w(sc, mesh, sx0 - 0.05, sx0 + 0.14, stair_z0 + 0.1, stair_z1 - 0.1, sy, sy + 0.04, "wih_sandstone_dark", skip_bottom=False)
    # Staircase side cheek walls & balustrades
    for cz_side in (stair_z0 - 0.45, stair_z1 + 0.45):
        box_w(sc, mesh, x_stair_start - 0.25, 980.4, cz_side - 0.40, cz_side + 0.40, 284.4, 287.25, "wih_sandstone_pale", skip_bottom=False)
        box_w(sc, mesh, x_stair_start - 0.35, 980.5, cz_side - 0.48, cz_side + 0.48, 287.25, 287.55, "wih_sandstone_trim", skip_bottom=False)
        # Upper sloped balustrade piers along stairs
        for k in range(5):
            pxx = x_stair_start + 0.4 + k * 1.25
            pyy = 287.55 + k * (rise * 2.0)
            box_w(sc, mesh, pxx - 0.16, pxx + 0.16, cz_side - 0.18, cz_side + 0.18, pyy, pyy + 0.95, "wih_sandstone_trim", skip_bottom=False)
            # Cycle 12: carved gilded ball finial on each staircase pier
            lathe_smooth_w(sc, mesh, pxx, cz_side, [(pyy + 0.95, 0.13), (pyy + 1.05, 0.21), (pyy + 1.17, 0.21), (pyy + 1.27, 0.10)],
                           "wih_relief_gold", segs=6, cap_top=True)
    # Flanking urn pedestals at foot & top of grand staircase
    for ux, uz in ((x_stair_start - 0.35, stair_z0 - 0.55), (x_stair_start - 0.35, stair_z1 + 0.55)):
        add_urn_pedestal(sc, mesh, ux, uz, 286.78, scale=1.05)
    for ux, uz in ((980.55, -6956.3), (980.55, -6910.2), (996.0, -6956.3), (996.0, -6910.2)):
        add_urn_pedestal(sc, mesh, ux, uz, y_upper + 0.02, scale=1.0)

    # 7d. Courtyard fountain (repositioned slightly west to x=967.0, z=-6933.0 on lower courtyard slab)
    fx, fz = 967.0, -6933.0
    f_base = sc.ground_y(fx, fz) + 0.05
    cyl_w(sc, mesh, fx, fz, 284.8, f_base + 0.60, 5.3, "wih_sandstone_rustic", segs=16)
    cyl_w(sc, mesh, fx, fz, f_base + 0.60, f_base + 0.78, 5.5, "wih_sandstone_trim", segs=16)
    cyl_w(sc, mesh, fx, fz, f_base + 0.58, f_base + 0.74, 4.55, "water_basin_mat", segs=16)
    # Tiered central stone fountain stem & bowls
    cyl_w(sc, mesh, fx, fz, f_base + 0.55, f_base + 2.85, 0.62, "wih_sandstone_trim", segs=10)
    cyl_w(sc, mesh, fx, fz, f_base + 2.85, f_base + 3.22, 1.65, "wih_sandstone_trim", segs=12)
    cyl_w(sc, mesh, fx, fz, f_base + 3.22, f_base + 4.65, 0.40, "wih_sandstone_trim", segs=10)
    cyl_w(sc, mesh, fx, fz, f_base + 4.65, f_base + 4.92, 0.95, "wih_sandstone_trim", segs=12)
    cone_w(sc, mesh, fx, fz, f_base + 4.92, f_base + 6.15, 0.36, 0.05, "wih_relief_gold", segs=8)

    # 7e. Formal Baroque parterre hedges, diagonal gravel cross-paths, yew cones & seasonal flower accents (Cour d'Honneur)
    crt_beds = [
        # (outer rect x0,x1,z0,z1), (inner rect)
        ((951.5, 976.5, -6985.0, -6954.0), (958.0, 970.0, -6975.5, -6963.5)),
        ((951.5, 976.5, -6912.0, -6882.0), (958.0, 970.0, -6902.5, -6892.0)),
    ]
    for bi, ((ox0, ox1, oz0, oz1), (ix0, ix1, iz0, iz1)) in enumerate(crt_beds):
        # Low sandstone edging curb (terrain-conforming via FSB, protrudes ~0.24m above slab)
        add_stone_wall_ribbon(sc, [(ox0, oz0), (ox1, oz0), (ox1, oz1), (ox0, oz1), (ox0, oz0)],
                              height=0.30, thickness=0.38, mat="wih_sandstone_trim", bury=0.95)
        # Diagonal gravel cross-paths quartering each Baroque parterre
        cx_b = 0.5 * (ox0 + ox1)
        cz_b = 0.5 * (oz0 + oz1)
        add_gravel_path(sc, [(ox0 + 1.4, oz0 + 1.4), (cx_b, cz_b), (ox1 - 1.4, oz1 - 1.4)], width=2.0, mat="park_gravel_mat")
        add_gravel_path(sc, [(ox0 + 1.4, oz1 - 1.4), (cx_b, cz_b), (ox1 - 1.4, oz0 + 1.4)], width=2.0, mat="park_gravel_mat")
        # Clipped low boxwood hedge frame (compact beveled boxwood + sparse leaf cards)
        add_boxwood_hedge_poly(sc, [(ox0 + 0.6, oz0 + 0.6), (ox1 - 0.6, oz0 + 0.6), (ox1 - 0.6, oz1 - 0.6), (ox0 + 0.6, oz1 - 0.6)],
                               height=0.74, width=0.54, seed=41 + int(abs(oz0)))
        # Inner parterre diamond/square clipped hedge
        add_boxwood_hedge_poly(sc, [(ix0, iz0), (ix1, iz0), (ix1, iz1), (ix0, iz1)],
                               height=0.58, width=0.46, seed=47 + int(abs(oz0)))
        # Cycle 4: crisp multi-row alternating flower strips with low clipped boxwood borders (clear of diagonals)
        # solved clearances >= 1.0 m from diagonal gravel paths, yews, urns & inner/outer hedges
        if bi == 0:
            strip_beds = [
                # bed0 (z -6985..-6954)
                (964.0, -6980.0, 2.2, 1.6, ("flower_bed_red_mat", "flower_bed_gold_mat", "flower_bed_lav_mat")),
                (964.0, -6959.2, 2.2, 1.6, ("flower_bed_gold_mat", "flower_bed_red_mat", "flower_bed_gold_mat")),
                (955.1, -6972.75, 1.6, 2.5, ("flower_bed_lav_mat", "flower_bed_red_mat", "flower_bed_gold_mat")),
                (972.85, -6972.75, 1.6, 2.5, ("flower_bed_red_mat", "flower_bed_gold_mat", "flower_bed_lav_mat")),
            ]
        else:
            strip_beds = [
                # bed1 (z -6912..-6882)
                (964.0, -6906.9, 2.0, 1.6, ("flower_bed_gold_mat", "flower_bed_red_mat", "flower_bed_gold_mat")),
                (964.0, -6887.2, 2.0, 1.6, ("flower_bed_red_mat", "flower_bed_gold_mat", "flower_bed_lav_mat")),
                (955.1, -6900.0, 1.6, 2.5, ("flower_bed_lav_mat", "flower_bed_red_mat", "flower_bed_gold_mat")),
                (972.85, -6900.0, 1.6, 2.5, ("flower_bed_red_mat", "flower_bed_gold_mat", "flower_bed_lav_mat")),
            ]
        for sbx, sbz, shx, shz, spal in strip_beds:
            add_flower_strip_bed(sc, mesh, sbx, sbz, shx, shz, palette=spal, frame=True,
                                 border_w=0.26, border_h=0.32, n_strips=5, lift=0.09)
        # Sculpted tiered clipped yew cones framing each parterre corner
        for yx, yz in ((ox0 + 2.0, oz0 + 2.0), (ox1 - 2.0, oz0 + 2.0), (ox0 + 2.0, oz1 - 2.0), (ox1 - 2.0, oz1 - 2.0)):
            add_yew_cone(sc, mesh, yx, yz, sc.ground_y(yx, yz), height=2.15, radius=0.54, tub=True)
        # Central urn pedestal inside each parterre
        add_urn_pedestal(sc, mesh, cx_b, cz_b, sc.ground_y(cx_b, cz_b) + 0.08, scale=0.82)

    # 7f. South Wing COURTYARD PORTICO (pedimented classical entrance portico facing North into Cour d'Honneur)
    sp_x0, sp_x1 = 964.5, 981.5
    sp_cx = 0.5 * (sp_x0 + sp_x1)
    sp_wall_z = -6878.2  # north face of South Wing
    sp_proj = 2.75       # projection North (negative z) into courtyard
    sp_z_front = sp_wall_z - sp_proj
    # Podium & 3 steps below portico
    sp_y0 = 286.70
    box_w(sc, mesh, sp_x0 - 0.4, sp_x1 + 0.4, sp_z_front - 0.7, sp_wall_z + 0.2, 284.5, sp_y0, "wih_sandstone_trim", skip_bottom=False)
    for st in range(2):
        box_w(sc, mesh, sp_x0 - 0.5, sp_x1 + 0.5, sp_z_front - 0.7 - (st + 1) * 0.55, sp_z_front - 0.7 - st * 0.55 + 0.12,
              284.5, sp_y0 - (st + 1) * 0.16, "wih_sandstone_trim", skip_bottom=False)
    # 4 classical columns at z=sp_z_front + 0.35
    col_xs_sp = [sp_cx - 6.6, sp_cx - 2.2, sp_cx + 2.2, sp_cx + 6.6]
    sp_ent_y = y_base + 9.65
    for cx in col_xs_sp:
        box_w(sc, mesh, cx - 0.72, cx + 0.72, sp_z_front + 0.10, sp_z_front + 1.16, sp_y0, sp_y0 + 0.75, "wih_sandstone_trim", skip_bottom=False)
        cyl_w(sc, mesh, cx, sp_z_front + 0.62, sp_y0 + 0.75, sp_y0 + 1.05, 0.62, "wih_sandstone_trim", segs=14)
        fluted_shaft_w(sc, mesh, cx, sp_z_front + 0.62, sp_y0 + 1.05, sp_ent_y - 1.15, 0.52, 0.45, "wih_sandstone_trim", segs=14, flute_depth=0.09)
        cone_w(sc, mesh, cx, sp_z_front + 0.62, sp_ent_y - 1.15, sp_ent_y - 0.35, 0.46, 0.72, "wih_sandstone_trim", segs=10)
        box_w(sc, mesh, cx - 0.78, cx + 0.78, sp_z_front - 0.12, sp_z_front + 1.36, sp_ent_y - 0.35, sp_ent_y, "wih_sandstone_trim", skip_bottom=False)
    # Portico entablature & ceiling slab
    box_w(sc, mesh, sp_x0 - 0.5, sp_x1 + 0.5, sp_z_front - 0.35, sp_wall_z + 0.1, sp_ent_y, sp_ent_y + 0.65, "wih_sandstone_pale", skip_bottom=False)
    box_w(sc, mesh, sp_x0 - 0.7, sp_x1 + 0.7, sp_z_front - 0.55, sp_wall_z + 0.1, sp_ent_y + 0.65, sp_ent_y + 1.25, "wih_sandstone_trim", skip_bottom=False)
    # Portico triangular pediment facing North (-z): use face_axis='Z', wall_coord=sp_z_front-0.55, outward=-1
    add_structural_pediment(sc, mesh, "Z", sp_z_front - 0.55, -1, sp_x0 - 0.4, sp_x1 + 0.4, sp_ent_y + 1.25, 2.65, 0.45,
                            "wih_sandstone_pale", "palace_roof_slate_mat", "wih_sandstone_trim")
    # Tympanum relief medallion & flanking wreaths
    box_w(sc, mesh, sp_cx - 1.15, sp_cx + 1.15, sp_z_front - 1.03, sp_z_front - 0.86, sp_ent_y + 1.80, sp_ent_y + 3.25, "wih_relief_gold", skip_bottom=False)
    for rx in (sp_cx - 3.4, sp_cx + 3.4):
        box_w(sc, mesh, rx - 0.55, rx + 0.55, sp_z_front - 1.02, sp_z_front - 0.87, sp_ent_y + 1.75, sp_ent_y + 2.55, "wih_sandstone_trim", skip_bottom=False)
    # Carved double entrance doors behind portico
    box_w(sc, mesh, sp_cx - 1.65, sp_cx + 1.65, sp_wall_z - 0.08, sp_wall_z + 0.05, sp_y0, sp_y0 + 4.3, "wih_sandstone_dark", skip_bottom=False)
    box_w(sc, mesh, sp_cx - 1.25, sp_cx - 0.12, sp_wall_z - 0.14, sp_wall_z - 0.05, sp_y0 + 0.15, sp_y0 + 4.05, "wih_ochre_deep", skip_bottom=False)
    box_w(sc, mesh, sp_cx + 0.12, sp_cx + 1.25, sp_wall_z - 0.14, sp_wall_z - 0.05, sp_y0 + 0.15, sp_y0 + 4.05, "wih_ochre_deep", skip_bottom=False)

    # 7g. North Courtyard LOGGIA COLONNADE along transition block south face (z=-6991.2, projecting south to z=-6988.6)
    lg_x0, lg_x1 = 967.0, 1003.0
    lg_z_wall = -6991.2
    lg_z_front = lg_z_wall + 2.4  # south (+z) into courtyard = -6988.8
    lg_ent_y = y_base + 7.55
    n_lg_cols = 7
    for i in range(n_lg_cols):
        cx = lg_x0 + 1.2 + (lg_x1 - lg_x0 - 2.4) * i / (n_lg_cols - 1)
        gy = sc.ground_y(cx, lg_z_front - 0.55) + 0.08
        box_w(sc, mesh, cx - 0.55, cx + 0.55, lg_z_front - 1.10, lg_z_front, 285.2, gy + 0.55, "wih_sandstone_trim", skip_bottom=False)
        cyl_w(sc, mesh, cx, lg_z_front - 0.55, gy + 0.55, gy + 0.78, 0.48, "wih_sandstone_trim", segs=12)
        fluted_shaft_w(sc, mesh, cx, lg_z_front - 0.55, gy + 0.78, lg_ent_y - 0.95, 0.40, 0.35, "wih_sandstone_trim", segs=12, flute_depth=0.08)
        cone_w(sc, mesh, cx, lg_z_front - 0.55, lg_ent_y - 0.95, lg_ent_y - 0.35, 0.36, 0.58, "wih_sandstone_trim", segs=10)
        box_w(sc, mesh, cx - 0.64, cx + 0.64, lg_z_front - 1.18, lg_z_front + 0.08, lg_ent_y - 0.35, lg_ent_y, "wih_sandstone_trim", skip_bottom=False)
    # Loggia entablature & terracotta/slate pent roof
    box_w(sc, mesh, lg_x0, lg_x1, lg_z_front - 1.35, lg_z_wall + 0.1, lg_ent_y, lg_ent_y + 0.60, "wih_sandstone_pale", skip_bottom=False)
    box_w(sc, mesh, lg_x0 - 0.2, lg_x1 + 0.2, lg_z_front - 1.55, lg_z_wall + 0.1, lg_ent_y + 0.60, lg_ent_y + 0.95, "wih_sandstone_trim", skip_bottom=False)
    # Loggia pent slate roof + rail
    mesh.add_quad_auto_uv(
        sc.to_local(lg_x0 - 0.2, lg_ent_y + 1.25, lg_z_wall),
        sc.to_local(lg_x1 + 0.2, lg_ent_y + 1.25, lg_z_wall),
        sc.to_local(lg_x1 + 0.2, lg_ent_y + 0.98, lg_z_front - 1.55),
        sc.to_local(lg_x0 - 0.2, lg_ent_y + 0.98, lg_z_front - 1.55),
        "palace_roof_slate_mat",
    )

    # 7h. West Courtyard Entrance Balustrade & Gateway Piers (framing Cour d'Honneur opening at x=946.3)
    for (za, zb) in ((-6990.8, -6952.5), (-6913.5, -6880.2)):
        add_balustrade(sc, mesh, 946.2, 946.8, za, zb, sc.ground_y(946.4, 0.5 * (za + zb)) + 0.06, height=1.12, spacing=2.8)
    for gz in (-6952.2, -6913.8):
        add_urn_pedestal(sc, mesh, 946.5, gz, sc.ground_y(946.5, gz) + 0.08, scale=1.08)

    # --- 9. EAST PARVIS TERRACE & CEREMONIAL STAIRS (clear of asphalt at x>=1043) ---
    box_w(sc, mesh, 1029.5, 1032.0, -6965.0, -6905.0, y_base - 3.0, y_base + 0.25, "stone_wall_de", skip_bottom=False)
    box_w(sc, mesh, 1029.5, 1032.2, -6965.4, -6904.6, y_base + 0.05, y_base + 0.35, "wih_sandstone_trim", skip_bottom=False)
    for step_i in range(6):
        sy = y_base + 0.25 - step_i * 0.19
        box_w(sc, mesh, 1032.0, 1038.4, -6950.0, -6916.0, sy - 2.2, sy, "wih_sandstone_trim", skip_bottom=False)
    add_balustrade(sc, mesh, 1032.2, 1032.8, -6964.6, -6950.4, y_base + 0.35, height=1.05, spacing=4.0)
    add_balustrade(sc, mesh, 1032.2, 1032.8, -6915.6, -6905.4, y_base + 0.35, height=1.05, spacing=4.0)

    # --- 10. CYCLE 6: SCHLOSSTEICH VISTA OVERLOOK, 5-STEP DESCENT + LANDING PAD, DRY-SHORE REEDS ---
    # Zero opaque flat water quads: overlook sits entirely on dry COVER_WATER-free headland rock,
    # and the lake surface stays fully handled by the live Sierra Water Engine.
    ov_x0, ov_x1 = 1227.8, 1236.1
    ov_z0, ov_z1 = -6753.2, -6747.0
    # Natural terrain-conforming flagstone overlook apron (follows the 2.4 m lakeside slope)
    add_terrain_paved_slab(sc, ov_x0, ov_x1, ov_z0, ov_z1, "courtyard_flagstone_mat", lift=0.07, base_y=258.9, cell=1.6)
    # Low dry-stone sandstone viewing parapet hugging the lake-facing west & north-west rim
    add_stone_wall_ribbon(sc, [(ov_x0 + 0.16, ov_z0 + 0.1), (ov_x0 + 0.16, ov_z1 - 0.1)],
                          height=0.82, thickness=0.46, mat="wih_sandstone_pale", bury=0.75)
    add_stone_wall_ribbon(sc, [(ov_x0 + 0.1, ov_z0 + 0.16), (ov_x0 + 3.4, ov_z0 + 0.16)],
                          height=0.82, thickness=0.46, mat="wih_sandstone_pale", bury=0.75)
    # Short flat coping cap on north-west corner pier with urn finial
    add_urn_pedestal(sc, mesh, ov_x0 + 0.24, ov_z0 + 0.24, sc.ground_y(ov_x0 + 0.24, ov_z0 + 0.24) + 0.04, scale=0.56)
    # Cycle 6: flagstone landing pad at the head of the descent (meets spur gravel path)
    stp_x0, stp_x1 = 1229.85, 1233.45
    add_terrain_paved_slab(sc, stp_x0, stp_x1, -6744.05, -6742.55, "courtyard_flagstone_mat", lift=0.075, base_y=261.4, cell=1.8)
    # Spur gravel path now starts cleanly at the landing pad north edge (no overlap with steps/pad)
    add_gravel_path(sc, [(1231.65, -6742.45), (1231.6, -6732.0), (1230.6, -6718.0), (1230.0, -6706.5)], width=2.7, mat="park_gravel_mat")
    # Cycle 6: 5 terrain-hugging sandstone descent steps linking the landing pad down onto the apron
    stp_specs = [
        # (z0, z1, top_y) bottom (north, apron edge) -> top (south, meets landing pad)
        (-6747.25, -6746.55, 262.24),
        (-6746.55, -6745.95, 262.40),
        (-6745.95, -6745.35, 262.56),
        (-6745.35, -6744.75, 262.70),
        (-6744.75, -6744.15, 262.88),
    ]
    for (sz0, sz1, stop_y) in stp_specs:
        sgy_min = min(sc.ground_y(stp_x0, sz0), sc.ground_y(stp_x1, sz0),
                      sc.ground_y(stp_x0, sz1), sc.ground_y(stp_x1, sz1))
        box_w(sc, mesh, stp_x0, stp_x1, sz0, sz1, sgy_min - 0.55, stop_y, "wih_sandstone_trim", skip_bottom=False)
        # anti-slip darker sandstone tread nosing on the downhill (north) edge
        box_w(sc, mesh, stp_x0 + 0.06, stp_x1 - 0.06, sz0 - 0.02, sz0 + 0.13, stop_y, stop_y + 0.030,
              "wih_sandstone_dark", skip_bottom=False)
    # Cycle 7: low sandstone cheek wall on the west side locking the flight into the slope
    for (cz_a, cz_b, cy_top) in ((-6747.25, -6745.95, 262.30), (-6745.95, -6744.15, 262.78)):
        box_w(sc, mesh, stp_x0 - 0.30, stp_x0 - 0.04, cz_a, cz_b, 261.5, cy_top, "wih_sandstone_pale", skip_bottom=False)
        box_w(sc, mesh, stp_x0 - 0.35, stp_x0 + 0.02, cz_a - 0.02, cz_b + 0.02, cy_top, cy_top + 0.14, "wih_sandstone_trim", skip_bottom=False)
    # Slim dark cast-iron handrails & ball-finial newel posts flanking the full 5-step flight
    for hrx in (stp_x0 + 0.10, stp_x1 - 0.10):
        rail_stations = [(-6747.12, 1.06), (-6745.85, 1.06), (-6744.22, 1.06)]
        tops = []
        for (pz, rh) in rail_stations:
            pgy = sc.ground_y(hrx, pz)
            ptop = max(pgy + rh, sc.ground_y(hrx, -6745.85) + 1.06)
            tops.append((pz, pgy, ptop))
        for (pz, pgy, ptop) in tops:
            box_w(sc, mesh, hrx - 0.050, hrx + 0.050, pz - 0.050, pz + 0.050, pgy - 0.42, ptop, "iron_frame_mat", skip_bottom=False)
            box_w(sc, mesh, hrx - 0.075, hrx + 0.075, pz - 0.075, pz + 0.075, ptop - 0.07, ptop + 0.015, "iron_frame_mat", skip_bottom=False)
            lathe_smooth_w(sc, mesh, hrx, pz, [(ptop + 0.015, 0.026), (ptop + 0.070, 0.074),
                                               (ptop + 0.130, 0.086), (ptop + 0.185, 0.040)],
                           "iron_filigree_mat", segs=6, cap_top=True)
        # sloped top handrail + mid rail through all three newel posts
        for seg in range(len(tops) - 1):
            za, gya, toa = tops[seg]
            zb, gyb, tob = tops[seg + 1]
            rod_between_w(sc, mesh, (hrx, toa + 0.045, za), (hrx, tob + 0.045, zb),
                          0.040, 0.040, "iron_frame_mat", segs=5, cap_end=True, cap_start=True)
            rod_between_w(sc, mesh, (hrx, toa - 0.38, za), (hrx, tob - 0.38, zb),
                          0.028, 0.028, "iron_filigree_mat", segs=4, cap_end=False, cap_start=False)
    # Heritage UNESCO vista lectern info board near approach (east of landing pad)
    if not sc.is_asphalt(1235.0, -6744.6):
        sign_vista = sc.mat_bank.make_shop_sign_tex("SCHLOSSTEICH VISTA 280 M", bg_rgb=(22, 62, 42), fg_rgb=(246, 234, 198))
        add_heritage_info_board(sc, mesh, 1235.0, -6744.6, face_dir="E", sign_mat=sign_vista)
    # Park bench on the eastern apron edge facing NW across the lake toward the palace vista
    furniture_de.add_german_park_bench(sc, (1234.85, -6749.35), yaw=46.0, length=1.80)
    # Mushroom park lamp at south-west apron corner clear of the steps
    sc.add_lamp_row([(1228.70, -6746.20)], spacing=6.0, style="pilzleuchte", height=3.6, min_dedup_m=8.5)
    add_wih_lamp_glow_sleeves(sc, 0, 3.6, every=1)
    # Natural weathered boulders & shoreline stones strictly on dry margin buckets around the lake headland
    ov_boulder_sites = [
        (1227.2, -6754.4, 0.62, 0.70, 3), (1229.8, -6754.9, 0.50, 0.58, 5), (1233.1, -6754.8, 0.55, 0.62, 7),
        (1236.7, -6754.4, 0.52, 0.64, 9), (1239.8, -6753.2, 0.46, 0.54, 11), (1242.8, -6752.7, 0.50, 0.60, 13),
        (1246.4, -6750.6, 0.55, 0.68, 17), (1250.8, -6749.0, 0.48, 0.56, 19), (1254.4, -6746.8, 0.52, 0.62, 23),
        (1258.8, -6745.1, 0.44, 0.52, 29), (1227.0, -6750.5, 0.58, 0.66, 31), (1227.5, -6747.8, 0.46, 0.55, 37),
        # Cycle 5: additional weathered dry-margin boulders along the western notch & promontory
        (1225.2, -6754.2, 0.48, 0.58, 61), (1229.4, -6755.0, 0.42, 0.50, 63), (1233.8, -6754.6, 0.50, 0.62, 65),
        (1237.8, -6754.0, 0.46, 0.54, 67), (1241.4, -6753.3, 0.48, 0.58, 69), (1246.2, -6751.2, 0.44, 0.54, 71),
        (1252.4, -6748.3, 0.46, 0.56, 73), (1260.4, -6745.0, 0.50, 0.62, 75), (1273.8, -6768.6, 0.42, 0.50, 77),
        (1278.6, -6761.4, 0.44, 0.52, 79), (1282.2, -6734.6, 0.42, 0.52, 81),
    ]
    for bkx, bkz, bkr, bkh, bks in ov_boulder_sites:
        if not is_water_exact(bkx, bkz):
            add_bank_boulder_w(sc, mesh, bkx, bkz, radius=bkr, height=bkh, seed=bks, mat="wih_sandstone_rustic")
    # Dry-margin sedge/reed clumps (Cycle 6: + western low sedge belt outside parapet + taller slope stands)
    sedge_sites = [
        # original 28 clumps (varied heights)
        (1226.8, -6754.6, 0.82, 0.58, 1), (1228.4, -6755.0, 0.96, 0.64, 2), (1230.7, -6755.0, 0.88, 0.60, 3),
        (1232.5, -6754.8, 1.04, 0.66, 4), (1234.4, -6755.0, 0.82, 0.56, 5), (1236.6, -6754.8, 0.94, 0.62, 6),
        (1238.5, -6753.2, 0.86, 0.58, 7), (1240.8, -6752.9, 1.02, 0.64, 8), (1243.4, -6752.7, 0.90, 0.60, 9),
        (1245.7, -6751.1, 0.84, 0.58, 10), (1248.2, -6750.5, 0.98, 0.64, 11), (1250.6, -6749.0, 0.86, 0.58, 12),
        (1252.8, -6747.8, 0.96, 0.62, 13), (1255.6, -6746.7, 0.88, 0.60, 14), (1258.2, -6745.3, 0.82, 0.56, 15),
        (1261.0, -6744.9, 0.92, 0.60, 16), (1264.2, -6743.1, 0.84, 0.58, 17), (1267.0, -6741.4, 0.90, 0.60, 18),
        (1271.4, -6739.4, 0.98, 0.62, 19), (1272.6, -6766.8, 0.94, 0.62, 20), (1272.8, -6762.8, 0.88, 0.60, 21),
        (1274.7, -6761.0, 1.02, 0.64, 22), (1276.6, -6767.3, 0.92, 0.60, 23), (1279.0, -6763.1, 0.86, 0.58, 24),
        (1279.4, -6760.7, 0.90, 0.60, 25), (1277.4, -6737.0, 0.84, 0.56, 26), (1280.8, -6735.2, 0.90, 0.60, 27),
        (1284.8, -6733.1, 0.82, 0.56, 28),
        # Cycle 5: densified western dry notch & headland clumps (taller, 0.95-1.30 m, dry-bucket validated)
        (1224.6, -6754.9, 0.98, 0.64, 31), (1226.1, -6755.0, 1.12, 0.68, 32), (1227.8, -6754.4, 1.06, 0.64, 33),
        (1229.3, -6754.6, 1.22, 0.70, 34), (1231.0, -6754.5, 1.02, 0.64, 35), (1232.9, -6754.2, 1.16, 0.68, 36),
        (1234.2, -6754.3, 0.98, 0.62, 37), (1235.5, -6753.9, 1.08, 0.64, 38), (1237.4, -6753.2, 1.04, 0.64, 39),
        (1239.2, -6752.5, 1.18, 0.68, 40), (1241.8, -6752.3, 0.96, 0.62, 41), (1244.3, -6751.3, 1.14, 0.66, 42),
        (1246.4, -6750.2, 0.94, 0.60, 43), (1249.4, -6749.7, 1.10, 0.66, 44), (1251.8, -6748.4, 1.02, 0.64, 45),
        (1254.2, -6747.3, 1.16, 0.68, 46), (1256.8, -6746.0, 1.00, 0.62, 47), (1259.6, -6745.2, 0.94, 0.60, 48),
        (1265.6, -6742.3, 1.00, 0.62, 50), (1268.8, -6740.5, 1.06, 0.64, 51), (1270.2, -6740.1, 0.98, 0.62, 52),
        (1274.2, -6738.2, 1.04, 0.64, 53), (1278.6, -6736.1, 0.96, 0.62, 54),
        # western headland pockets west of parapet
        (1225.6, -6752.6, 1.04, 0.66, 55), (1226.2, -6750.6, 1.18, 0.70, 56), (1225.9, -6748.4, 1.02, 0.64, 57),
        (1226.4, -6746.6, 0.96, 0.62, 58),
        # lakeside camera promontory notch (x 1272..1279, z -6769..-6760)
        (1273.0, -6768.2, 1.10, 0.66, 59), (1274.0, -6767.0, 1.22, 0.70, 60), (1275.1, -6766.1, 1.04, 0.64, 61),
        (1276.2, -6765.2, 1.18, 0.68, 62), (1273.2, -6764.2, 1.06, 0.64, 66), (1274.6, -6762.8, 1.16, 0.68, 67),
        (1278.4, -6760.9, 0.94, 0.60, 69),
        # far eastern shore clumps
        (1283.0, -6734.2, 1.08, 0.64, 71), (1286.6, -6733.4, 0.98, 0.62, 72),
        # Cycle 6: continuous low sedge belt hugging the dry slope just outside the west parapet (x 1224.6..1226.8)
        (1224.8, -6753.8, 0.56, 0.60, 81), (1225.6, -6753.2, 0.62, 0.64, 82), (1226.4, -6752.6, 0.58, 0.60, 83),
        (1225.0, -6752.0, 0.64, 0.64, 84), (1226.0, -6751.4, 0.52, 0.58, 85), (1224.6, -6750.8, 0.66, 0.66, 86),
        (1225.8, -6750.0, 0.58, 0.62, 87), (1226.6, -6749.2, 0.62, 0.64, 88), (1225.2, -6748.4, 0.54, 0.60, 89),
        (1226.2, -6747.4, 0.60, 0.62, 90), (1226.8, -6746.2, 0.56, 0.60, 91), (1224.8, -6746.8, 0.64, 0.66, 92),
        (1226.0, -6745.4, 0.58, 0.62, 93), (1225.1, -6744.2, 0.60, 0.62, 94),
        # Cycle 6: taller reed stands on the lower-left slope framing the palace vista
        (1224.5, -6749.8, 1.42, 0.74, 101), (1225.2, -6752.4, 1.52, 0.78, 102), (1226.4, -6748.2, 1.36, 0.72, 103),
        (1225.5, -6746.2, 1.48, 0.76, 104), (1226.8, -6751.0, 1.40, 0.74, 105), (1224.9, -6744.6, 1.34, 0.70, 106),
        (1226.6, -6743.6, 1.30, 0.70, 107), (1224.2, -6751.6, 1.28, 0.68, 108),
        # Cycle 8: far eastern dry-shore reed stands for left/right vista balance (dry-bucket validated, x 1283..1289, z -6734..-6728)
        (1283.5, -6732.0, 1.22, 0.70, 121), (1285.4, -6729.6, 1.26, 0.72, 122), (1287.0, -6733.5, 1.32, 0.74, 123),
        (1288.5, -6731.0, 1.34, 0.74, 124), (1286.5, -6729.5, 1.20, 0.70, 125), (1284.0, -6728.5, 1.18, 0.68, 126),
    ]
    sedge_kept = 0
    for stx, stz, sth, sts, stseed in sedge_sites:
        # strict dry-bucket guard: check center and 4 small-offset probes all dry and off terrace slab/pad
        probes = ((0.0, 0.0), (0.42, 0.0), (-0.42, 0.0), (0.0, 0.42), (0.0, -0.42))
        if any(is_water_exact(stx + ox, stz + oz) for ox, oz in probes):
            continue
        if (ov_x0 - 0.45) <= stx <= (ov_x1 + 0.45) and (ov_z0 - 0.45) <= stz <= (ov_z1 + 0.45):
            continue
        if sc.is_asphalt(stx, stz):
            continue
        if math.hypot(stx - 1277.0, stz + 6763.0) < 1.9:
            continue
        # keep the descent steps, landing pad, railings & info board clear of reeds
        if 1229.2 <= stx <= 1234.6 and -6747.7 <= stz <= -6742.1:
            continue
        if sth >= 1.25:
            # Cycle 7: cluster 3 fuller tufts per tall-stand station for reed-bed mass in wide vista
            for kc, (ox, oz, dh, dsp, ds) in enumerate(((0.0, 0.0, 0.0, 0.24, 0.0),
                                                       (0.38, 0.16, -0.12, 0.20, 7.0),
                                                       (-0.34, -0.20, -0.06, 0.22, 13.0))):
                ctx, ctz = stx + ox, stz + oz
                if any(is_water_exact(ctx + px, ctz + pz) for px, pz in probes):
                    continue
                add_sedge_tuft_w(sc, mesh, ctx, ctz, height=sth + dh, spread=sts + dsp,
                                 seed=stseed + ds, mat="WIH_SedgeLeafMaskDE")
            sedge_kept += 1
        else:
            add_sedge_tuft_w(sc, mesh, stx, stz, height=sth, spread=sts, seed=stseed, mat="WIH_SedgeLeafMaskDE")
            sedge_kept += 1
    # Scattered small grey shore pebbles on dry slope notches (solid low boulder meshes)
    pebble_sites = [
        (1228.6, -6752.2, 0.24, 0.26, 41), (1230.2, -6751.4, 0.20, 0.24, 43), (1235.8, -6752.6, 0.26, 0.28, 47),
        (1239.2, -6751.6, 0.22, 0.24, 51), (1244.8, -6750.2, 0.24, 0.26, 53), (1251.8, -6748.0, 0.22, 0.24, 57),
        (1271.4, -6765.4, 0.28, 0.30, 59), (1275.2, -6760.0, 0.24, 0.28, 61),
        (1225.4, -6753.4, 0.26, 0.28, 63), (1239.8, -6753.0, 0.24, 0.26, 65), (1262.8, -6744.4, 0.25, 0.28, 67),
        (1277.6, -6762.2, 0.26, 0.30, 69), (1281.2, -6735.8, 0.24, 0.26, 71),
        (1225.8, -6747.0, 0.26, 0.28, 73), (1224.9, -6750.2, 0.22, 0.24, 75), (1226.3, -6744.8, 0.24, 0.26, 77),
    ]
    for pbx, pbz, pbr, pbh, pbs in pebble_sites:
        if not is_water_exact(pbx, pbz):
            add_bank_boulder_w(sc, mesh, pbx, pbz, radius=pbr, height=pbh, seed=pbs, mat="wih_sandstone_dark")
    # Keep trees clear of overlook terrace, landing pad, descent steps, spur path & lake sightline corridor
    avoid_rects.append((1223.0, 1241.0, -6757.0, -6743.0))
    avoid_rects.append((1226.0, 1236.0, -6746.0, -6704.0))
    avoid_rects.append((1222.5, 1234.0, -6756.0, -6742.0))

    # Tight collision boxes
    sc.register_collision_box("schloss_corps", "building", 1015.7, -6935.0, 28.5, 62.0, 0.0, y_base - 3.0, 24.5,
                             footprint_xz=[(1001.5, -6966.0), (1030.0, -6904.0)])
    sc.register_collision_box("schloss_north_wing", "building", 976.5, -7010.9, 39.0, 18.0, 0.0, y_base - 3.0, 22.0,
                             footprint_xz=[(957.0, -7020.0), (996.0, -7001.8)])
    sc.register_collision_box("schloss_north_gal", "building", 1010.1, -6978.2, 12.2, 26.5, 0.0, y_base - 3.0, 20.0,
                             footprint_xz=[(1004.0, -6991.5), (1016.2, -6965.0)])
    sc.register_collision_box("schloss_south_gal", "building", 1010.8, -6891.5, 16.5, 27.0, 0.0, y_base - 3.0, 20.0,
                             footprint_xz=[(1002.5, -6905.0), (1019.0, -6878.0)])
    sc.register_collision_box("schloss_south_wing", "building", 973.0, -6864.8, 52.0, 28.5, 0.0, y_base - 3.0, 22.0,
                             footprint_xz=[(947.0, -6879.4), (999.0, -6851.0)])
    sc.register_collision_box("schloss_portico", "building", 1033.1, -6933.0, 14.4, 32.0, 0.0, y_base - 3.0, 25.5,
                             footprint_xz=[(1026.0, -6949.0), (1040.5, -6917.0)])
    # Register avoid rects so wild park tree scatter avoids courtyard, forecourt, palace and overlook zones
    avoid_rects.append((892.0, 1044.0, -7026.0, -6845.0))
    avoid_rects.append((820.0, 947.0, -6984.0, -6880.0))
    # Clear trees from the Schlossteich overlook pad footprint
    placed_trees[:] = [p for p in placed_trees if not (1222.0 <= p[0] <= 1240.0 and -6758.0 <= p[1] <= -6742.0)]
    return sc


# ===========================================================================
# SUB-BLOCK 2: GROSSES GEWAECHSHAUS, SCHLOSHOTEL TERRACE & EAST BERG PARK
# ===========================================================================
def build_greenhouse_hotel(gt, placed_trees, avoid_rects, park_path_pts):
    anchor_xz = (1062.0, -6890.0)
    sc = MapScene(name="ks022_greenhouse_hotel", tiles=gt["sector"]["tiles"], anchor_xz=anchor_xz, radius=310.0)
    register_unesco_materials(sc)
    # Cycle 14: cap PBR texture cache at 448px to hold this block comfortably under 3.17 MiB
    for _spec in sc.mat_bank._tex_specs.values():
        if _spec.get("max_dim", 512) > 448:
            _spec["max_dim"] = 448
    mesh = sc.mesh

    # --- 1. GROSSES GEWAECHSHAUS (x=1044..1078, z=-6898..-6878) ---
    gh_x0, gh_x1 = 1044.0, 1078.0
    gh_z0, gh_z1 = -6898.0, -6878.0
    gh_y = sc.ground_y(gh_x0 + 0.5, -6888.0)
    box_w(sc, mesh, gh_x0 - 0.6, gh_x1 + 0.6, gh_z0 - 0.6, gh_z1 + 0.6, gh_y - 17.0, gh_y + 0.9, "wih_sandstone_rustic", skip_bottom=False)
    box_w(sc, mesh, gh_x0 - 0.8, gh_x1 + 0.8, gh_z0 - 0.8, gh_z1 + 0.8, gh_y + 0.9, gh_y + 1.25, "wih_sandstone_trim", skip_bottom=False)
    # Cycle 13: classical articulation of the tall south/north retaining walls (string courses + pilaster strips)
    _rwy0, _rwy1 = gh_y - 16.8, gh_y + 0.85
    for _by in (gh_y - 1.25, gh_y - 4.4, gh_y - 7.6, gh_y - 10.8):
        box_w(sc, mesh, gh_x0 - 0.72, gh_x1 + 0.72, gh_z1 + 0.56, gh_z1 + 0.80, _by, _by + 0.34, "wih_sandstone_trim", skip_bottom=False)
        box_w(sc, mesh, gh_x0 - 0.72, gh_x1 + 0.72, gh_z0 - 0.80, gh_z0 - 0.56, _by, _by + 0.34, "wih_sandstone_trim", skip_bottom=False)
        box_w(sc, mesh, gh_x0 - 0.70, gh_x0 - 0.46, gh_z0 - 0.72, gh_z1 + 0.72, _by, _by + 0.34, "wih_sandstone_trim", skip_bottom=False)
    # pilaster strips dividing the wall into bays (aligned with the conservatory & pavilion bays)
    for _px in (gh_x0 + 0.4, gh_x0 + 5.0, gh_x0 + 10.5, gh_x0 + 16.0, gh_x0 + 21.5, gh_x0 + 27.0, gh_x1 - 0.4):
        box_w(sc, mesh, _px - 0.42, _px + 0.42, gh_z1 + 0.60, gh_z1 + 0.86, _rwy0, gh_y + 0.94, "wih_sandstone_pale", skip_bottom=False)
        box_w(sc, mesh, _px - 0.50, _px + 0.50, gh_z1 + 0.58, gh_z1 + 0.92, gh_y + 0.94, gh_y + 1.18, "wih_sandstone_trim", skip_bottom=False)
        box_w(sc, mesh, _px - 0.42, _px + 0.42, gh_z0 - 0.86, gh_z0 - 0.60, _rwy0, gh_y + 0.94, "wih_sandstone_pale", skip_bottom=False)
        box_w(sc, mesh, _px - 0.50, _px + 0.50, gh_z0 - 0.92, gh_z0 - 0.58, gh_y + 0.94, gh_y + 1.18, "wih_sandstone_trim", skip_bottom=False)
    # recessed central blind arcade panel on the south & north retaining walls (basement clerestory niches)
    # Cycle 14: glazed basement clerestory panes + transom bars inside each niche, matching niches on north wall
    for _nx in (gh_x0 + 7.8, gh_x0 + 13.3, gh_x0 + 18.8, gh_x0 + 24.3):
        box_w(sc, mesh, _nx - 1.15, _nx + 1.15, gh_z1 + 0.58, gh_z1 + 0.70, gh_y - 5.55, gh_y - 3.0, "wih_sandstone_dark", skip_bottom=False)
        box_w(sc, mesh, _nx - 1.32, _nx + 1.32, gh_z1 + 0.58, gh_z1 + 0.84, gh_y - 3.02, gh_y - 2.74, "wih_sandstone_trim", skip_bottom=False)
        box_w(sc, mesh, _nx - 0.06, _nx + 0.06, gh_z1 + 0.58, gh_z1 + 0.74, gh_y - 5.55, gh_y - 3.0, "iron_frame_mat", skip_bottom=False)
        # glazed clerestory pane + horizontal transoms (recessed behind mullion plane)
        box_w(sc, mesh, _nx - 0.96, _nx - 0.08, gh_z1 + 0.66, gh_z1 + 0.70, gh_y - 5.32, gh_y - 3.24, "glass_palace_mat", skip_bottom=False)
        box_w(sc, mesh, _nx + 0.08, _nx + 0.96, gh_z1 + 0.66, gh_z1 + 0.70, gh_y - 5.32, gh_y - 3.24, "glass_palace_mat", skip_bottom=False)
        for _ty in (gh_y - 4.62, gh_y - 3.92):
            box_w(sc, mesh, _nx - 1.10, _nx + 1.10, gh_z1 + 0.62, gh_z1 + 0.74, _ty - 0.05, _ty + 0.05, "iron_frame_mat", skip_bottom=False)
        # matching north-wall basement niche
        box_w(sc, mesh, _nx - 1.15, _nx + 1.15, gh_z0 - 0.70, gh_z0 - 0.58, gh_y - 5.55, gh_y - 3.0, "wih_sandstone_dark", skip_bottom=False)
        box_w(sc, mesh, _nx - 1.32, _nx + 1.32, gh_z0 - 0.84, gh_z0 - 0.58, gh_y - 3.02, gh_y - 2.74, "wih_sandstone_trim", skip_bottom=False)
        box_w(sc, mesh, _nx - 0.96, _nx - 0.08, gh_z0 - 0.70, gh_z0 - 0.66, gh_y - 5.32, gh_y - 3.24, "glass_palace_mat", skip_bottom=False)
        box_w(sc, mesh, _nx + 0.08, _nx + 0.96, gh_z0 - 0.70, gh_z0 - 0.66, gh_y - 5.32, gh_y - 3.24, "glass_palace_mat", skip_bottom=False)
        box_w(sc, mesh, _nx - 0.06, _nx + 0.06, gh_z0 - 0.74, gh_z0 - 0.58, gh_y - 5.55, gh_y - 3.0, "iron_frame_mat", skip_bottom=False)
        for _ty in (gh_y - 4.62, gh_y - 3.92):
            box_w(sc, mesh, _nx - 1.10, _nx + 1.10, gh_z0 - 0.74, gh_z0 - 0.62, _ty - 0.05, _ty + 0.05, "iron_frame_mat", skip_bottom=False)
    # Buttress piers along east retaining wall breaking up flat stone face
    for bz in (-6895.0, -6889.5, -6884.5, -6881.0):
        box_w(sc, mesh, 1077.8, 1080.3, bz - 0.52, bz + 0.52, gh_y - 17.0, gh_y + 0.85, "wih_sandstone_pale", skip_bottom=False)
        box_w(sc, mesh, 1077.6, 1080.6, bz - 0.64, bz + 0.64, gh_y + 0.85, gh_y + 1.15, "wih_sandstone_trim", skip_bottom=False)

    # Central sandstone pavilion (x=1054.5..1067.5, z=-6899.2..-6876.8)
    cp_x0, cp_x1, cp_z0, cp_z1 = 1054.5, 1067.5, -6899.2, -6876.8
    cp_cx, cp_cz = 0.5 * (cp_x0 + cp_x1), 0.5 * (cp_z0 + cp_z1)
    box_w(sc, mesh, cp_x0, cp_x1, cp_z0, cp_z1, gh_y - 2.0, gh_y + 1.3, "wih_sandstone_rustic", skip_bottom=False)
    box_w(sc, mesh, cp_x0 + 0.4, cp_x1 - 0.4, cp_z0 + 0.4, cp_z1 - 0.4, gh_y + 1.3, gh_y + 8.8, "wih_sandstone_pale")
    box_w(sc, mesh, cp_x0, cp_x1, cp_z0, cp_z1, gh_y + 8.3, gh_y + 9.2, "wih_sandstone_trim")
    add_classical_windows(sc, mesh, "Z", cp_z0 - 0.4, -1, cp_x0 + 2.0, cp_x1 - 2.0, 4, [gh_y + 1.7, gh_y + 5.2],
                          win_w=2.0, win_h=2.5, glass_mat="glass_conservatory_mat", arch_top=True, pilasters=True)
    add_classical_windows(sc, mesh, "Z", cp_z1 + 0.4, 1, cp_x0 + 2.0, cp_x1 - 2.0, 4, [gh_y + 1.7, gh_y + 5.2],
                          win_w=2.0, win_h=2.5, glass_mat="glass_conservatory_mat", arch_top=True, pilasters=True)
    add_classical_windows(sc, mesh, "X", cp_x0 + 0.4, -1, cp_z0 + 2.0, cp_z1 - 2.0, 4, [gh_y + 1.7, gh_y + 5.2],
                          win_w=2.0, win_h=2.5, glass_mat="glass_conservatory_mat", arch_top=True)
    add_classical_windows(sc, mesh, "X", cp_x1 - 0.4, 1, cp_z0 + 2.0, cp_z1 - 2.0, 4, [gh_y + 1.7, gh_y + 5.2],
                          win_w=2.0, win_h=2.5, glass_mat="glass_conservatory_mat", arch_top=True)
    # Central classical pediment frontispiece on South & North faces of pavilion
    add_structural_pediment(sc, mesh, "Z", cp_z0 - 0.4, -1, cp_x0 + 1.8, cp_x1 - 1.8, gh_y + 8.8, 2.35, 0.40,
                            "wih_sandstone_pale", "palace_roof_slate_mat", "wih_sandstone_trim")
    add_structural_pediment(sc, mesh, "Z", cp_z1 + 0.4, 1, cp_x0 + 1.8, cp_x1 - 1.8, gh_y + 8.8, 2.35, 0.40,
                            "wih_sandstone_pale", "palace_roof_slate_mat", "wih_sandstone_trim")
    # Cycle 12: central pavilion sandstone weathering placed on true pale-wall corner strips, base plane & pediment
    # (the classical window bays are engaged 1.0 m proud of the upper pale wall, so streaks sit on the visible corners)
    wall_z0, wall_z1 = cp_z0 + 0.4, cp_z1 - 0.4
    wall_x0, wall_x1 = cp_x0 + 0.4, cp_x1 - 0.4
    for sx0, sx1, uo in ((cp_x0 + 0.55, cp_x0 + 1.85, 0.35), (cp_x1 - 1.85, cp_x1 - 0.55, 1.25)):
        add_weather_curtain_w(sc, mesh, "Z", wall_z0, -1, sx0, sx1, gh_y + 8.34, 2.25, width_m=1.3, u_off=uo, mat="WIH_WeatherMossDE")
        add_weather_curtain_w(sc, mesh, "Z", wall_z1, 1, sx0, sx1, gh_y + 8.34, 2.25, width_m=1.3, u_off=uo + 0.6)
    for sz0, sz1, uo in ((cp_z0 + 0.6, cp_z0 + 1.85, 2.05), (cp_z1 - 1.85, cp_z1 - 0.6, 0.75)):
        add_weather_curtain_w(sc, mesh, "X", wall_x0, -1, sz0, sz1, gh_y + 8.34, 2.25, width_m=1.3, u_off=uo, mat="WIH_WeatherMossDE")
        add_weather_curtain_w(sc, mesh, "X", wall_x1, 1, sz0, sz1, gh_y + 8.34, 2.25, width_m=1.3, u_off=uo + 0.45)
    # pediment front soot bands (proud of the 0.40 m-deep pediment front)
    add_soot_band_w(sc, mesh, "Z", cp_z0 - 0.82, -1, cp_cx - 1.9, cp_cx + 1.9, gh_y + 9.06, 0.36, width_m=1.8, u_off=0.3, mat="WIH_WeatherMossDE")
    add_soot_band_w(sc, mesh, "Z", cp_z1 + 0.82, 1, cp_cx - 1.9, cp_cx + 1.9, gh_y + 9.06, 0.36, width_m=1.8, u_off=1.1)
    # base plinth splash-darkening on the true rustic base plane (cp_z0 / cp_z1)
    add_plinth_damp_strip(sc, mesh, "Z", cp_z0, -1, cp_x0 + 0.5, cp_x1 - 0.5, height=0.72, step=2.6, mat="WIH_WeatherMossDE")
    add_plinth_damp_strip(sc, mesh, "Z", cp_z1, 1, cp_x0 + 0.5, cp_x1 - 0.5, height=0.72, step=2.6)
    # Gilded rosette medallions in tympana
    box_w(sc, mesh, cp_cx - 0.75, cp_cx + 0.75, cp_z0 - 0.82, cp_z0 - 0.66, gh_y + 9.15, gh_y + 10.25, "wih_relief_gold", skip_bottom=False)
    box_w(sc, mesh, cp_cx - 0.75, cp_cx + 0.75, cp_z1 + 0.66, cp_z1 + 0.82, gh_y + 9.15, gh_y + 10.25, "wih_relief_gold", skip_bottom=False)
    # Pavilion cupola drum + dome + finial
    box_w(sc, mesh, cp_cx - 4.0, cp_cx + 4.0, cp_cz - 4.0, cp_cz + 4.0, gh_y + 9.2, gh_y + 10.6, "wih_sandstone_trim")
    cone_w(sc, mesh, cp_cx, cp_cz, gh_y + 10.6, gh_y + 13.4, 3.7, 0.35, "cupola_verdigris_mat", segs=8)
    cyl_w(sc, mesh, cp_cx, cp_cz, gh_y + 13.4, gh_y + 14.6, 0.16, "wih_relief_gold", segs=8)

    # Flanking Glazed Conservatory Wings (West x=1045..1054, East x=1068..1077)
    for g_x0, g_x1 in ((1045.0, 1054.0), (1068.0, 1077.0)):
        box_w(sc, mesh, g_x0, g_x1, gh_z0 + 0.6, gh_z1 - 0.6, gh_y + 1.25, gh_y + 2.3, "wih_sandstone_rustic")
        box_w(sc, mesh, g_x0 + 0.15, g_x1 - 0.15, gh_z0 + 1.0, gh_z1 - 1.0, gh_y + 2.3, gh_y + 6.8, "glass_conservatory_mat", skip_bottom=False)
        n_panels = 5
        for k in range(n_panels + 1):
            mx = g_x0 + (g_x1 - g_x0) * k / n_panels
            box_w(sc, mesh, mx - 0.08, mx + 0.08, gh_z0 + 0.82, gh_z0 + 1.18, gh_y + 2.3, gh_y + 6.90, "iron_frame_mat")
            box_w(sc, mesh, mx - 0.08, mx + 0.08, gh_z1 - 1.18, gh_z1 - 0.82, gh_y + 2.3, gh_y + 6.90, "iron_frame_mat")
            # Sloped roof glazing mullions
            box_w(sc, mesh, mx - 0.06, mx + 0.06, gh_z0 + 0.8, gh_z1 - 0.8, gh_y + 6.85, gh_y + 6.95, "iron_frame_mat")
        for hy in (gh_y + 2.3, gh_y + 4.6, gh_y + 6.75):
            box_w(sc, mesh, g_x0, g_x1, gh_z0 + 0.82, gh_z0 + 1.14, hy - 0.07, hy + 0.07, "wih_sandstone_trim")
            box_w(sc, mesh, g_x0, g_x1, gh_z1 - 1.14, gh_z1 - 0.82, hy - 0.07, hy + 0.07, "wih_sandstone_trim")
        # Glazed pitched roof
        prism_roof_w(sc, mesh, g_x0, g_x1, gh_z0 + 0.6, gh_z1 - 0.6, gh_y + 6.8, gh_y + 9.2, "glass_conservatory_mat", ridge_axis="x", overhang=0.15)
        # Cycle 3: pitched-roof cast-iron glazing bars (Victorian glasshouse rafters) on both slopes
        rz_mid = 0.5 * (gh_z0 + gh_z1)
        n_rafters = 9
        for k in range(n_rafters + 1):
            rx_b = g_x0 + 0.15 + (g_x1 - g_x0 - 0.30) * k / n_rafters
            # South slope (z = gh_z1 - 0.6 -> rz_mid) & North slope (z = gh_z0 + 0.6 -> rz_mid)
            add_sloped_iron_bar_w(sc, mesh, rx_b, gh_z1 - 0.55, gh_y + 6.84, rz_mid, gh_y + 9.24,
                                  x_half=0.055, thick_y=0.075, thick_z=0.075, mat="iron_filigree_mat")
            add_sloped_iron_bar_w(sc, mesh, rx_b, gh_z0 + 0.55, gh_y + 6.84, rz_mid, gh_y + 9.24,
                                  x_half=0.055, thick_y=0.075, thick_z=0.075, mat="iron_filigree_mat")
        # Purlins (horizontal glazing ribs running along wing length on both roof slopes)
        for frac in (0.20, 0.38, 0.56, 0.74, 0.90):
            pz_s = (gh_z1 - 0.55) + (rz_mid - (gh_z1 - 0.55)) * frac
            py_s = gh_y + 6.84 + (gh_y + 9.24 - (gh_y + 6.84)) * frac
            box_w(sc, mesh, g_x0 + 0.05, g_x1 - 0.05, pz_s - 0.055, pz_s + 0.055, py_s - 0.035, py_s + 0.095, "iron_filigree_mat", skip_bottom=True)
            pz_n = (gh_z0 + 0.55) + (rz_mid - (gh_z0 + 0.55)) * frac
            box_w(sc, mesh, g_x0 + 0.05, g_x1 - 0.05, pz_n - 0.055, pz_n + 0.055, py_s - 0.035, py_s + 0.095, "iron_filigree_mat", skip_bottom=True)
        # Eave gutter troughs (cast-iron rainwater channels) along both eaves
        box_w(sc, mesh, g_x0 - 0.12, g_x1 + 0.12, gh_z0 + 0.46, gh_z0 + 0.62, gh_y + 6.62, gh_y + 6.86, "iron_filigree_mat")
        box_w(sc, mesh, g_x0 - 0.12, g_x1 + 0.12, gh_z1 - 0.62, gh_z1 - 0.46, gh_y + 6.62, gh_y + 6.86, "iron_filigree_mat")
        # Interior botanical planter silhouette hints visible through conservatory glass (terraced green benches + tubs)
        for px_in in (g_x0 + 1.6, g_x0 + 4.5, g_x0 + 7.1):
            box_w(sc, mesh, px_in - 0.55, px_in + 0.55, gh_z1 - 4.8, gh_z1 - 2.4, gh_y + 2.3, gh_y + 3.15, "wih_sandstone_rustic")
            box_w(sc, mesh, px_in - 0.60, px_in + 0.60, gh_z1 - 5.1, gh_z1 - 4.8, gh_y + 2.3, gh_y + 4.15, "boxwood_hedge_mat")
            box_w(sc, mesh, px_in - 0.42, px_in + 0.42, gh_z0 + 2.6, gh_z0 + 4.5, gh_y + 2.3, gh_y + 3.65, "yew_cone_mat")
        # Iron ridge cresting bar, decorative scroll rings & finials along wing roof ridge
        box_w(sc, mesh, g_x0 - 0.25, g_x1 + 0.25, rz_mid - 0.075, rz_mid + 0.075, gh_y + 9.18, gh_y + 9.78, "iron_filigree_mat")
        # Upper Victorian filigree cresting rail + scroll rings & fleur-de-lis spikes
        box_w(sc, mesh, g_x0 + 0.1, g_x1 - 0.1, rz_mid - 0.045, rz_mid + 0.045, gh_y + 10.18, gh_y + 10.30, "iron_filigree_mat")
        n_scroll = 22
        for sk in range(n_scroll + 1):
            sx = g_x0 + 0.15 + (g_x1 - g_x0 - 0.30) * sk / n_scroll
            # Vertical scroll bar connecting ridge bar to upper filigree rail
            box_w(sc, mesh, sx - 0.04, sx + 0.04, rz_mid - 0.05, rz_mid + 0.05, gh_y + 9.74, gh_y + 10.24, "iron_filigree_mat")
            # Diagonal X-rococo scrolls between bars
            if sk < n_scroll:
                sx_mid = sx + (g_x1 - g_x0 - 0.30) / (2.0 * n_scroll)
                box_w(sc, mesh, sx_mid - 0.05, sx_mid + 0.05, rz_mid - 0.035, rz_mid + 0.035, gh_y + 9.78, gh_y + 10.16, "iron_filigree_mat", skip_bottom=True)
        # Eave & gable filigree pendant drop finials + main corner spire finials
        for fx in (g_x0 + 0.35, (g_x0 + g_x1) * 0.5, g_x1 - 0.35):
            cyl_w(sc, mesh, fx, rz_mid, gh_y + 10.28, gh_y + 10.95, 0.16, "iron_filigree_mat", segs=8)
            cone_w(sc, mesh, fx, rz_mid, gh_y + 10.95, gh_y + 11.85, 0.18, 0.02, "iron_filigree_mat", segs=8)
        for fx in (g_x0 + 1.0, g_x0 + 3.0, g_x0 + 5.0, g_x0 + 7.0, g_x1 - 1.0):
            cone_w(sc, mesh, fx, rz_mid, gh_y + 10.28, gh_y + 10.95, 0.12, 0.02, "iron_filigree_mat", segs=6)

    # Cycle 3: Classical parterre framing South Pavilion approach (boxwood borders + terracotta yew tubs + flower beds)
    add_boxwood_hedge_poly(sc, [(1046.2, -6876.2), (1054.0, -6876.2)], height=0.84, width=0.62, seed=51)
    add_boxwood_hedge_poly(sc, [(1068.0, -6876.2), (1075.8, -6876.2)], height=0.84, width=0.62, seed=52)
    for tx, tz in ((1048.8, -6873.2), (1052.5, -6873.2), (1070.0, -6873.2), (1073.5, -6873.2)):
        add_yew_cone(sc, mesh, tx, tz, sc.ground_y(tx, tz), height=1.95, radius=0.48, tub=True)
    # Cycle 4: terrain-conforming multi-row flower strips bordered by low boxwood along pavilion approach
    add_flower_strip_bed(sc, mesh, 1049.2, -6874.8, 1.75, 0.62,
                         palette=("flower_bed_red_mat", "flower_bed_gold_mat", "flower_bed_red_mat"),
                         frame=True, border_w=0.22, border_h=0.30, n_strips=3, lift=0.08)
    add_flower_strip_bed(sc, mesh, 1072.8, -6874.8, 1.75, 0.62,
                         palette=("flower_bed_gold_mat", "flower_bed_red_mat", "flower_bed_gold_mat"),
                         frame=True, border_w=0.22, border_h=0.30, n_strips=3, lift=0.08)

    # --- 2. SCHLOSHOTEL TERRACE WING (x=1054..1076, z=-6924..-6902) ---
    sh_x0, sh_x1, sh_z0, sh_z1 = 1054.0, 1076.0, -6924.0, -6902.0
    sh_y = sc.ground_y(sh_x0 + 0.5, -6913.0)
    box_w(sc, mesh, sh_x0 - 0.5, sh_x1 + 0.5, sh_z0 - 0.5, sh_z1 + 0.5, sh_y - 16.0, sh_y + 0.8, "stone_wall_de", skip_bottom=False)
    box_w(sc, mesh, sh_x0 - 0.7, sh_x1 + 0.7, sh_z0 - 0.7, sh_z1 + 0.7, sh_y + 0.8, sh_y + 1.2, "wih_sandstone_trim", skip_bottom=False)
    # Buttress piers along east retaining basement wall (x=1076.4..1079.3)
    for bz in (-6922.2, -6916.4, -6910.6, -6904.4):
        box_w(sc, mesh, 1076.4, 1079.3, bz - 0.55, bz + 0.55, sh_y - 16.0, sh_y + 0.82, "wih_sandstone_pale", skip_bottom=False)
        box_w(sc, mesh, 1076.2, 1079.6, bz - 0.68, bz + 0.68, sh_y + 0.82, sh_y + 1.12, "wih_sandstone_trim", skip_bottom=False)
    # Classical pale sandstone hotel block
    box_w(sc, mesh, sh_x0, sh_x1, sh_z0, sh_z1, sh_y + 1.2, sh_y + 14.4, "wih_sandstone_pale")
    box_w(sc, mesh, sh_x0 - 0.4, sh_x1 + 0.4, sh_z0 - 0.4, sh_z1 + 0.4, sh_y + 13.4, sh_y + 14.5, "wih_sandstone_trim")
    add_balustrade(sc, mesh, sh_x0 - 0.2, sh_x1 + 0.2, sh_z0 - 0.2, sh_z1 + 0.2, sh_y + 14.5, height=1.05, spacing=4.2)
    hip_roof_w(sc, mesh, sh_x0 + 0.5, sh_x1 - 0.5, sh_z0 + 0.5, sh_z1 - 0.5, sh_y + 14.5, sh_y + 18.0, "palace_roof_slate_mat", ridge_axis="z", overhang=0.2)
    # Roof dormers & chimneys on Schlosshotel
    for dz in (-6919.0, -6913.0, -6907.0):
        add_roof_dormer(sc, mesh, 1075.2, dz, sh_y + 15.0, face_axis="X", outward=1, mat_wall="wih_sandstone_pale", mat_roof="palace_roof_slate_mat")
    for cz in (-6921.0, -6905.0):
        add_roof_chimney(sc, mesh, 1065.0, cz, sh_y + 17.2, sh_y + 20.0)
    # Windows on all 4 facades
    add_classical_windows(sc, mesh, "X", sh_x1, 1, sh_z0 + 2.4, sh_z1 - 2.4, 5, [sh_y + 2.4, sh_y + 6.2, sh_y + 10.2],
                          win_w=2.0, win_h=2.55, pediment_levels=[sh_y + 6.2], arch_top=True, pilasters=True)
    add_classical_windows(sc, mesh, "X", sh_x0, -1, sh_z0 + 2.4, sh_z1 - 2.4, 5, [sh_y + 2.4, sh_y + 6.2, sh_y + 10.2],
                          win_w=2.0, win_h=2.55, pediment_levels=[sh_y + 6.2], arch_top=True, pilasters=True)
    add_classical_windows(sc, mesh, "Z", sh_z0, -1, sh_x0 + 2.4, sh_x1 - 2.4, 4, [sh_y + 2.4, sh_y + 6.2, sh_y + 10.2],
                          win_w=1.95, win_h=2.55, pediment_levels=[sh_y + 6.2], pilasters=True)
    add_classical_windows(sc, mesh, "Z", sh_z1, 1, sh_x0 + 2.4, sh_x1 - 2.4, 4, [sh_y + 2.4, sh_y + 6.2, sh_y + 10.2],
                          win_w=1.95, win_h=2.55, pediment_levels=[sh_y + 6.2], pilasters=True)
    # --- 2z. CYCLE 9: SCHLOSHOTEL WEST ENTRANCE CLASSICAL CANOPY HOOD & IRON BRACKETS ---
    cn_x = sh_x0 - 1.85          # canopy front edge (west)
    cn_z0, cn_z1 = -6915.75, -6910.25
    cn_y = sh_y + 5.44
    box_w(sc, mesh, cn_x, sh_x0, cn_z0, cn_z1, cn_y, cn_y + 0.20, "wih_sandstone_trim", skip_bottom=False)
    # stepped cornice lip + gilded fascia bead
    box_w(sc, mesh, cn_x - 0.16, sh_x0, cn_z0 - 0.16, cn_z1 + 0.16, cn_y + 0.20, cn_y + 0.34, "wih_sandstone_pale", skip_bottom=False)
    box_w(sc, mesh, cn_x - 0.20, cn_x - 0.10, cn_z0 - 0.10, cn_z1 + 0.10, cn_y + 0.14, cn_y + 0.22, "wih_relief_gold", skip_bottom=False)
    # carved pediment hood on the west front
    add_structural_pediment(sc, mesh, "X", cn_x - 0.16, -1, cn_z0 + 0.35, cn_z1 - 0.35, cn_y + 0.34, 0.86, 0.34,
                            "wih_sandstone_pale", "palace_roof_slate_mat", "wih_sandstone_trim")
    # pair of slim cast-iron scroll brackets under the canopy + gilt rosette under pediment
    for bz in (cn_z0 + 0.32, cn_z1 - 0.32):
        rod_between_w(sc, mesh, (sh_x0 - 0.06, sh_y + 4.30, bz), (cn_x + 0.12, cn_y - 0.02, bz), 0.052, 0.038, "iron_frame_mat", segs=5, cap_end=True, cap_start=True)
        rod_between_w(sc, mesh, (sh_x0 - 0.10, sh_y + 4.95, bz), (cn_x + 0.45, cn_y - 0.02, bz), 0.040, 0.030, "iron_filigree_mat", segs=5, cap_end=True, cap_start=False)
    add_disc_axis_w(sc, mesh, "X", cn_x - 0.36, cn_x - 0.22, 0.5 * (cn_z0 + cn_z1), cn_y + 0.86, 0.24, "wih_relief_gold", segs=8)
    # twin small gilt canopy finials on the front corners
    for fz in (cn_z0 + 0.16, cn_z1 - 0.16):
        lathe_smooth_w(sc, mesh, cn_x + 0.05, fz, [(cn_y + 0.34, 0.07), (cn_y + 0.50, 0.12), (cn_y + 0.68, 0.055), (cn_y + 0.86, 0.025)],
                       "wih_relief_gold", segs=6, cap_top=True)
    # shallow dark-stone entrance landing pad & step at terrace door below the canopy
    box_w(sc, mesh, sh_x0 - 1.10, sh_x0 - 1.0, -6915.2, -6910.8, sh_y + 0.95, sh_y + 1.18, "wih_sandstone_trim", skip_bottom=False)
    box_w(sc, mesh, sh_x0 - 1.08, sh_x0, -6915.1, -6910.9, sh_y - 0.6, sh_y + 1.12, "wih_sandstone_rustic", skip_bottom=False)
    # Cycle 10: classical entrance portal surround, dark timber double doors, fanlight & flanking bronze lanterns
    pr_x = sh_x0 - 0.30
    pz0, pz1 = -6914.75, -6911.25
    py0, py1 = sh_y + 1.12, sh_y + 4.92
    box_w(sc, mesh, pr_x + 0.06, sh_x0, pz0 - 0.34, pz0, py0, py1 + 0.52, "wih_sandstone_trim", skip_bottom=False)
    box_w(sc, mesh, pr_x + 0.06, sh_x0, pz1, pz1 + 0.34, py0, py1 + 0.52, "wih_sandstone_trim", skip_bottom=False)
    box_w(sc, mesh, pr_x, sh_x0, pz0 - 0.46, pz1 + 0.46, py1 + 0.14, py1 + 0.52, "wih_sandstone_pale", skip_bottom=False)
    box_w(sc, mesh, pr_x - 0.04, sh_x0, pz0 - 0.52, pz1 + 0.52, py1 + 0.44, py1 + 0.62, "wih_sandstone_trim", skip_bottom=False)
    # dark recessed portal backing + fanlight transom glass + paired panelled timber door leaves
    box_w(sc, mesh, pr_x + 0.10, pr_x + 0.22, pz0, pz1, py0, py1, "wih_sandstone_dark", skip_bottom=False)
    box_w(sc, mesh, pr_x + 0.05, pr_x + 0.14, pz0 + 0.16, pz1 - 0.16, py1 - 0.86, py1 - 0.14, "glass_palace_mat", skip_bottom=False)
    # Cycle 11: delicate iron fanlight mullions & transom bar framing the portal glass
    for mz_f in (pz0 + 0.82, 0.5 * (pz0 + pz1), pz1 - 0.82):
        box_w(sc, mesh, pr_x + 0.03, pr_x + 0.12, mz_f - 0.035, mz_f + 0.035, py1 - 0.86, py1 - 0.14, "iron_frame_mat", skip_bottom=False)
    box_w(sc, mesh, pr_x + 0.03, pr_x + 0.13, pz0 + 0.14, pz1 - 0.14, py1 - 0.53, py1 - 0.46, "iron_frame_mat", skip_bottom=False)
    box_w(sc, mesh, pr_x + 0.03, pr_x + 0.13, pz0 + 0.14, pz1 - 0.14, py1 - 0.90, py1 - 0.82, "iron_frame_mat", skip_bottom=False)
    mid_z = 0.5 * (pz0 + pz1)
    for (za, zb) in ((pz0 + 0.10, mid_z - 0.04), (mid_z + 0.04, pz1 - 0.10)):
        box_w(sc, mesh, pr_x + 0.02, pr_x + 0.12, za, zb, py0 + 0.04, py1 - 0.94, "wih_ochre_deep", skip_bottom=False)
        for yy0 in (py0 + 0.32, py0 + 1.56):
            box_w(sc, mesh, pr_x - 0.01, pr_x + 0.05, za + 0.15, zb - 0.15, yy0, yy0 + 0.86, "wih_sandstone_dark", skip_bottom=False)
    for pz_m in (mid_z - 0.17, mid_z + 0.17):
        box_w(sc, mesh, pr_x - 0.05, pr_x + 0.03, pz_m - 0.035, pz_m + 0.035, py0 + 1.02, py0 + 1.46, "wih_relief_gold", skip_bottom=False)
    # flanking bronze wall lanterns with warm bounded glow panels on the portal jambs
    for lz in (pz0 - 0.17, pz1 + 0.17):
        box_w(sc, mesh, pr_x - 0.18, pr_x + 0.04, lz - 0.03, lz + 0.03, sh_y + 3.30, sh_y + 3.37, "iron_frame_mat", skip_bottom=False)
        box_w(sc, mesh, pr_x - 0.29, pr_x - 0.05, lz - 0.11, lz + 0.11, sh_y + 3.24, sh_y + 3.32, "iron_filigree_mat", skip_bottom=False)
        box_w(sc, mesh, pr_x - 0.25, pr_x - 0.09, lz - 0.08, lz + 0.08, sh_y + 2.98, sh_y + 3.24, "WIH_LampGlowDE", skip_bottom=False)
        box_w(sc, mesh, pr_x - 0.28, pr_x - 0.06, lz - 0.10, lz + 0.10, sh_y + 2.90, sh_y + 2.98, "iron_frame_mat", skip_bottom=False)

    # --- 2a. CYCLE 4: SCHLOSHOTEL TERRACE WING QUOINS, RUSTICATION & WEATHERING ---
    for qcx, qcz, qdx, qdz in (
        (sh_x0, sh_z0, 1, 1), (sh_x0, sh_z1, 1, -1),
        (sh_x1, sh_z0, -1, 1), (sh_x1, sh_z1, -1, -1),
    ):
        add_quoin_corner(sc, mesh, qcx, qcz, sh_y + 1.24, sh_y + 13.4, qdx, qdz,
                         n_stones=9, thick=0.24, proud=0.15, long_arm=0.70, mat="wih_quoin_mat")
    sh_bands = [sh_y + 1.30, sh_y + 1.58, sh_y + 1.86, sh_y + 2.14]
    add_rustication_courses(sc, mesh, "X", sh_x1, 1, sh_z0 + 0.8, sh_z1 - 0.8, sh_bands, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    add_rustication_courses(sc, mesh, "X", sh_x0, -1, sh_z0 + 0.8, sh_z1 - 0.8, sh_bands, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    add_rustication_courses(sc, mesh, "Z", sh_z0, -1, sh_x0 + 0.8, sh_x1 - 0.8, sh_bands, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    add_rustication_courses(sc, mesh, "Z", sh_z1, 1, sh_x0 + 0.8, sh_x1 - 0.8, sh_bands, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    # Weathering curtains below cornice & sills
    add_weather_curtain_w(sc, mesh, "X", sh_x1, 1, sh_z0 + 0.4, sh_z1 - 0.4, sh_y + 13.4, 2.55)
    add_weather_curtain_w(sc, mesh, "X", sh_x0, -1, sh_z0 + 0.4, sh_z1 - 0.4, sh_y + 13.4, 2.55)
    add_weather_curtain_w(sc, mesh, "Z", sh_z0, -1, sh_x0 + 0.4, sh_x1 - 0.4, sh_y + 13.4, 2.55)
    add_weather_curtain_w(sc, mesh, "Z", sh_z1, 1, sh_x0 + 0.4, sh_x1 - 0.4, sh_y + 13.4, 2.55)
    for face_ax, wc, od, u0s, u1s, nb, ww in (
        ("X", sh_x1, 1, sh_z0 + 2.4, sh_z1 - 2.4, 5, 2.0),
        ("X", sh_x0, -1, sh_z0 + 2.4, sh_z1 - 2.4, 5, 2.0),
        ("Z", sh_z0, -1, sh_x0 + 2.4, sh_x1 - 2.4, 4, 1.95),
        ("Z", sh_z1, 1, sh_x0 + 2.4, sh_x1 - 2.4, 4, 1.95),
    ):
        span = (u1s - u0s) / float(nb)
        for yl in (sh_y + 2.4, sh_y + 6.2, sh_y + 10.2):
            for ib in range(nb):
                add_weather_sill_w(sc, mesh, face_ax, wc, od, u0s + span * (ib + 0.5), ww + 0.55, yl - 0.16, height=1.05)
    # Cycle 6: Schlosshotel plinth splash-darkening bands & balustrade-joint soot along the roof parapet
    add_weather_curtain_w(sc, mesh, "X", sh_x1, 1, sh_z0 + 0.3, sh_z1 - 0.3, sh_y + 1.98, 0.82, width_m=1.85, u_off=0.45, flip_v=True, d=0.016)
    add_weather_curtain_w(sc, mesh, "X", sh_x0, -1, sh_z0 + 0.3, sh_z1 - 0.3, sh_y + 1.98, 0.82, width_m=1.85, u_off=1.35, flip_v=True, d=0.016)
    add_weather_curtain_w(sc, mesh, "Z", sh_z0, -1, sh_x0 + 0.3, sh_x1 - 0.3, sh_y + 1.98, 0.82, width_m=1.85, u_off=2.15, flip_v=True, d=0.016)
    add_weather_curtain_w(sc, mesh, "Z", sh_z1, 1, sh_x0 + 0.3, sh_x1 - 0.3, sh_y + 1.98, 0.82, width_m=1.85, u_off=0.95, flip_v=True, d=0.016)
    add_soot_band_w(sc, mesh, "X", sh_x1, 1, sh_z0 + 1.0, sh_z1 - 1.0, sh_y + 14.42, 0.42, width_m=1.65, u_off=0.55)
    add_soot_band_w(sc, mesh, "X", sh_x0, -1, sh_z0 + 1.0, sh_z1 - 1.0, sh_y + 14.42, 0.42, width_m=1.65, u_off=1.75, mat="WIH_WeatherMossDE")
    add_soot_band_w(sc, mesh, "Z", sh_z0, -1, sh_x0 + 1.0, sh_x1 - 1.0, sh_y + 14.42, 0.42, width_m=1.65, u_off=2.35, mat="WIH_WeatherMossDE")
    add_soot_band_w(sc, mesh, "Z", sh_z1, 1, sh_x0 + 1.0, sh_x1 - 1.0, sh_y + 14.42, 0.42, width_m=1.65, u_off=0.25)

    # --- 2b. GRAND TERRACED EAST-SLOPE STAIRCASE (x=1078..1100, z=-6903..-6897, zero asphalt) ---
    st_x0, st_x1 = 1078.0, 1100.0
    st_z0, st_z1 = -6903.2, -6896.8
    y_top = sc.ground_y(st_x0, -6900.0) + 0.18
    y_bot = sc.ground_y(st_x1, -6900.0) + 0.16
    n_est = 32
    e_rise = (y_top - y_bot) / n_est
    e_run = (st_x1 - st_x0) / n_est
    for i in range(n_est):
        sx0 = st_x0 + i * e_run
        sx1 = sx0 + e_run + 0.05
        sy = y_top - i * e_rise
        if not (sc.is_asphalt(sx0, -6900.0) or sc.is_asphalt(min(sx1, 1100.0), -6900.0)):
            box_w(sc, mesh, sx0, sx1, st_z0, st_z1, 263.5, sy, "wih_sandstone_trim", skip_bottom=False)
            box_w(sc, mesh, sx0 - 0.04, sx0 + 0.12, st_z0 + 0.08, st_z1 - 0.08, sy, sy + 0.035, "wih_sandstone_dark", skip_bottom=False)
    # Stepped side stringer walls & piers guarding east-slope staircase
    for side_z in (st_z0 - 0.36, st_z1 + 0.36):
        for i in range(0, n_est, 4):
            sx = st_x0 + i * e_run
            sx_end = min(st_x1, sx + 4 * e_run)
            sy_hi = y_top - i * e_rise + 0.85
            sy_lo = y_top - min(i + 4, n_est - 1) * e_rise + 0.85
            # Stepped parapet segment following slope, buried down to 263.5
            box_w(sc, mesh, sx, sx_end, side_z - 0.30, side_z + 0.30, 263.5, max(sy_hi, sy_lo), "wih_sandstone_pale", skip_bottom=False)
            box_w(sc, mesh, sx, sx_end, side_z - 0.40, side_z + 0.40, max(sy_hi, sy_lo), max(sy_hi, sy_lo) + 0.22, "wih_sandstone_trim", skip_bottom=False)
            # Pier finials every 4 steps
            add_urn_pedestal(sc, mesh, sx + 0.25, side_z, max(sy_hi, sy_lo) + 0.20, scale=0.62)

    # --- 3. EAST BERG PARK WALKS, RETAINING WALLS, HEDGES, LAMPS, BENCHES & SIGNS ---
    add_gravel_path(sc, [(1042, -6912), (1050, -6912)], width=3.8)
    add_gravel_path(sc, [(1072, -6868), (1086, -6886), (1096, -6910), (1098, -6942)], width=3.8)
    add_gravel_path(sc, [(1050, -6962), (1064, -6968), (1082, -6978)], width=3.2)
    # Cycle 3: Dry south-shore Schlossteich promenade (z=-6706, 100% dry land above COVER_WATER)
    add_gravel_path(sc, [(1072, -6706), (1130, -6706), (1200, -6706), (1270, -6706), (1335, -6708)], width=3.6)
    park_path_pts.append([(1072, -6706), (1130, -6706), (1200, -6706), (1270, -6706), (1335, -6708)])
    # Wider formal eastern parterre promenade & connecting avenues
    add_gravel_path(sc, [(1100, -6880), (1104, -6910), (1104, -6950), (1098, -6984)], width=5.0)
    add_gravel_path(sc, [(1100, -6900), (1120, -6900), (1144, -6904)], width=4.2)
    add_gravel_path(sc, [(1104, -6933), (1124, -6933), (1150, -6936)], width=4.4)
    park_path_pts.extend([
        [(1072, -6868), (1086, -6886), (1096, -6910), (1098, -6942)],
        [(1100, -6880), (1104, -6910), (1104, -6950), (1098, -6984)],
        [(1100, -6900), (1120, -6900), (1144, -6904)],
        [(1104, -6933), (1124, -6933), (1150, -6936)],
    ])
    add_stone_wall_ribbon(sc, [(1082, -6905), (1082, -6935)], height=1.2, thickness=0.7)
    add_stone_wall_ribbon(sc, [(1088, -6948), (1088, -6972)], height=1.3, thickness=0.7)
    # Organic hedges (alphaMode=MASK) + compact boxwood parterre lines
    sc.add_hedge([(1058, -6874), (1072, -6874), (1072, -6870)], height=1.15, width=0.9, style="privet_trimmed", seed=11)
    sc.add_hedge([(1080, -6926), (1080, -6906)], height=1.25, width=0.95, style="beech_hedge", seed=12)
    add_boxwood_hedge_poly(sc, [(1090, -6892), (1090, -6880)], height=1.05, width=0.78, seed=13)
    add_boxwood_hedge_poly(sc, [(1111, -6918), (1111, -6944)], height=1.18, width=0.88, seed=14)
    add_boxwood_hedge_poly(sc, [(1094, -6962), (1105, -6978)], height=1.08, width=0.82, seed=15)
    add_boxwood_hedge_poly(sc, [(1121, -6924), (1138, -6924)], height=1.14, width=0.84, seed=16)

    # Cycle 14: dry south-shore Schlossteich promenade furniture (benches facing lake, mushroom lamps, heritage lectern)
    for _bx, _bz, _yaw in ((1128.0, -6703.6, 180.0), (1186.0, -6703.6, 180.0), (1244.0, -6703.6, 180.0)):
        if not sc.is_asphalt(_bx, _bz):
            furniture_de.add_german_park_bench(sc, (_bx, _bz), yaw=_yaw, length=1.85)
    _lamp0_p = len(sc.lamp_positions)
    sc.add_lamp_row([(1104.0, -6703.8), (1162.0, -6703.8), (1220.0, -6703.8), (1278.0, -6703.8)], spacing=58.0,
                    style="pilzleuchte", height=4.1, min_dedup_m=20.0)
    add_wih_lamp_glow_sleeves(sc, _lamp0_p, 4.1, every=2)
    if not sc.is_asphalt(1148.0, -6702.0):
        _sgn_prom = sc.mat_bank.make_shop_sign_tex("SCHLOSSTEICH PROMENADE", bg_rgb=(22, 62, 42), fg_rgb=(246, 234, 198))
        add_heritage_info_board(sc, mesh, 1148.0, -6702.0, face_dir="S", sign_mat=_sgn_prom)
    park_path_pts.append([(1072, -6706), (1335, -6708)])

    # Park benches & lamps
    for bx, bz, yaw in [
        (1046.0, -6906.5, 0.0), (1046.0, -6920.0, 180.0),
        (1078.0, -6882.0, 270.0), (1086.0, -6932.0, 90.0),
        (1108.0, -6910.0, 0.0), (1098.0, -6956.0, 180.0),
    ]:
        if not sc.is_asphalt(bx, bz):
            furniture_de.add_german_park_bench(sc, (bx, bz), yaw=yaw, length=1.85)
    _lamp0_g = len(sc.lamp_positions)
    sc.add_lamp_row([(1109.0, -6904.0), (1109.0, -6934.0)], spacing=15.0, style="pilzleuchte", height=4.2, min_dedup_m=11.0)
    sc.add_lamp_row([(1097.0, -6952.0), (1083.0, -6982.0)], spacing=16.0, style="pilzleuchte", height=4.2, min_dedup_m=11.0)
    add_wih_lamp_glow_sleeves(sc, _lamp0_g, 4.2, every=2)
    # Park bollards along east parterre path crossing
    for bx, bz in ((1099.5, -6905.5), (1099.5, -6894.5), (1086.0, -6912.0)):
        if not sc.is_asphalt(bx, bz):
            furniture_de.add_stvo_bollard(sc, (bx, bz), yaw=0.0, style="urban_bollard", height=0.95)

    # Park benches/trees
    # Cycle 4: vista-cleared dry-bank trees + sculpted vista-framing canopy around Schlossteich
    trees_gh = [
        (1084, -6872, "linden", 1.15), (1092, -6868, "oak", 1.20),
        (1094, -6912, "linden", 1.10), (1084, -6928, "oak", 1.15), (1096, -6938, "linden", 1.15),
        (1106, -6950, "oak", 1.20), (1086, -6958, "conifer", 1.25), (1094, -6972, "linden", 1.10),
        (1060, -6952, "oak", 1.10), (1048, -6966, "linden", 1.05),
        (1078, -6928, "conifer", 1.10), (1082, -6864, "linden", 1.00),
        # Cycle 4 vista framing trees on the right flank (outside central palace sight cone)
        (1118, -6892, "oak", 1.22), (1136, -6894, "linden", 1.18), (1100, -6858, "linden", 1.18),
    ]
    for tx, tz, sp, sc_t in trees_gh:
        add_mixed_native_tree(sc, tx, tz, sp, sc_t, placed_trees, min_sep=8.5)

    # East-slope LoD2 buildings
    east_blds = [
        b for b in gt["buildings"]
        if b["cx"] >= 1020.0 and -7010.0 <= b["cz"] <= -6630.0
        and b["name"] not in ("Ballhaus", "Jussow-Tempel", "Halle des Sokrates", "Musikpavillon", "Schloss Wilhelmshoehe")
    ]
    global gt_bbox_cache
    gt_bbox_cache = gt["bbox"]
    _seen_e = set()
    _east_kinds = {
        "Building_DEHE06180000ta0s": "kuhstall",
        "Building_DEHE06180000ta0i": "skip_dup",
        "Building_DEHE06180000ta0r": "skip_dup",
        "Building_DEHE06180000t9Zz": "saalwaechter",
        "Building_DEHE06180000ta0l": "skip_dup",
    }
    for idx, b in enumerate(east_blds):
        pkey = tuple(sorted((round(x, 1), round(z, 1)) for x, z in b["polygon_world"]))
        if pkey in _seen_e:
            continue
        _seen_e.add(pkey)
        ek = _east_kinds.get(b["id"])
        if ek == "skip_dup":
            continue
        if ek in ("kuhstall", "saalwaechter"):
            try:
                add_bespoke_mulang_house(sc, b, 100 + idx, kind=ek)
            except Exception as _e:
                print("[KS-022] bespoke east failed", b["id"], ek, _e)
                kbk.add_lod2_building(sc, b, gt["bbox"], idx=idx)
            continue
        kbk.add_lod2_building(sc, b, gt["bbox"], idx=idx)

    sc.register_collision_box("grosses_gewaechshaus", "building", 1061.0, -6888.0, 34.0, 20.0, 0.0, gh_y - 17.0, 13.5,
                             footprint_xz=[(1044.0, -6898.0), (1078.0, -6878.0)])
    sc.register_collision_box("schlosshotel_terrace", "building", 1065.0, -6913.0, 22.0, 22.0, 0.0, sh_y - 16.0, 18.0,
                             footprint_xz=[(1054.0, -6924.0), (1076.0, -6902.0)])
    avoid_rects.append((1038.0, 1112.0, -6936.0, -6864.0))
    return sc


# ===========================================================================
# SUB-BLOCK 3: SOUTH / WEST BERGPARK MONUMENTS
# ===========================================================================
def build_south_ballhaus_bergpark(gt, placed_trees, avoid_rects, park_path_pts):
    anchor_xz = (886.0, -7020.0)
    sc = MapScene(name="ks022_south_ballhaus_bergpark", tiles=gt["sector"]["tiles"], anchor_xz=anchor_xz, radius=270.0)
    register_unesco_materials(sc)
    mesh = sc.mesh

    # --- 1. BALLHAUS (x=975.5..996.2, z=-7100.9..-7062.8) ---
    by = sc.ground_y(986.0, -7085.0)
    box_w(sc, mesh, 975.5, 996.2, -7098.0, -7063.2, by - 3.0, by + 0.95, "wih_sandstone_rustic")
    box_w(sc, mesh, 976.0, 995.8, -7097.6, -7063.6, by + 0.95, by + 12.6, "wih_sandstone_pale")
    box_w(sc, mesh, 975.8, 996.0, -7097.8, -7063.4, by + 6.6, by + 6.95, "wih_sandstone_trim")
    box_w(sc, mesh, 975.2, 996.6, -7098.4, -7062.8, by + 11.8, by + 13.0, "wih_sandstone_trim")
    add_balustrade(sc, mesh, 975.8, 996.0, -7097.8, -7063.4, by + 13.0, height=1.15, spacing=4.5)
    hip_roof_w(sc, mesh, 976.6, 995.2, -7097.0, -7064.2, by + 13.0, by + 16.4, "palace_roof_slate_mat", ridge_axis="z", overhang=0.35)
    # Ballhaus roof dormers & chimneys
    for dz in (-7092.0, -7080.5, -7069.0):
        add_roof_dormer(sc, mesh, 994.4, dz, by + 13.4, face_axis="X", outward=1, mat_wall="wih_sandstone_pale", mat_roof="palace_roof_slate_mat")
    for cz in (-7094.0, -7070.0):
        add_roof_chimney(sc, mesh, 986.0, cz, by + 15.4, by + 18.2)
    # Rear north stair pavilion
    box_w(sc, mesh, 980.3, 991.0, -7100.8, -7097.8, by - 3.0, by + 12.4, "wih_sandstone_pale")
    prism_roof_w(sc, mesh, 980.3, 991.0, -7100.8, -7097.8, by + 12.4, by + 14.8, "palace_roof_slate_mat", ridge_axis="x", overhang=0.2)
    # Projecting central East frontispiece
    box_w(sc, mesh, 995.8, 1000.2, -7089.5, -7071.5, by - 2.5, by + 0.85, "wih_sandstone_rustic")
    box_w(sc, mesh, 996.0, 1000.0, -7089.0, -7072.0, by + 0.85, by + 12.8, "wih_sandstone_pale")
    box_w(sc, mesh, 995.6, 1000.6, -7089.6, -7071.4, by + 12.0, by + 13.3, "wih_sandstone_trim")
    add_structural_pediment(sc, mesh, "X", 1000.2, 1, -7089.2, -7071.8, by + 13.3, 3.5, 0.55,
                            "wih_sandstone_pale", "palace_roof_slate_mat", "wih_sandstone_trim")
    # Tympanum relief medallion on Ballhaus frontispiece
    box_w(sc, mesh, 1000.72, 1000.90, -7081.75, -7079.25, by + 13.75, by + 15.20, "wih_relief_gold", skip_bottom=False)
    for cz in (-7087.6, -7084.5, -7076.5, -7073.4):
        box_w(sc, mesh, 998.8, 1000.0, cz - 0.58, cz + 0.58, by + 0.85, by + 1.25, "wih_sandstone_trim", skip_bottom=False)
        fluted_shaft_w(sc, mesh, 999.4, cz, by + 1.25, by + 11.55, 0.48, 0.42, "wih_sandstone_trim", segs=12, flute_depth=0.09)
        box_w(sc, mesh, 998.8, 1000.0, cz - 0.60, cz + 0.60, by + 11.55, by + 12.15, "wih_sandstone_trim", skip_bottom=False)
    # Tall classical arched windows on all facades
    add_classical_windows(sc, mesh, "X", 996.0, 1, -7096.6, -7090.4, 2, [by + 2.6, by + 7.4], win_w=2.0, win_h=3.5, arch_top=True)
    add_classical_windows(sc, mesh, "X", 996.0, 1, -7070.6, -7064.4, 2, [by + 2.6, by + 7.4], win_w=2.0, win_h=3.5, arch_top=True)
    add_classical_windows(sc, mesh, "X", 975.8, -1, -7096.6, -7064.4, 6, [by + 2.6, by + 7.4], win_w=2.0, win_h=3.5, arch_top=True, pilasters=True)
    add_classical_windows(sc, mesh, "Z", -7063.4, 1, 978.0, 994.0, 4, [by + 2.6, by + 7.4], win_w=2.0, win_h=3.3, arch_top=True)
    add_classical_windows(sc, mesh, "Z", -7098.0, -1, 976.5, 979.8, 1, [by + 2.6, by + 7.4], win_w=1.9, win_h=3.3, arch_top=True)
    add_classical_windows(sc, mesh, "Z", -7098.0, -1, 991.5, 995.5, 1, [by + 2.6, by + 7.4], win_w=1.9, win_h=3.3, arch_top=True)
    # Cycle 3/4: Ballhaus corner quoins, horizontal rustication banding & frontispiece columns
    for qcx, qcz, qdx, qdz in ((975.9, -7097.9, 1, 1), (975.9, -7063.5, 1, -1), (995.9, -7097.9, -1, 1), (995.9, -7063.5, -1, -1)):
        add_quoin_corner(sc, mesh, qcx, qcz, by + 1.0, by + 11.8, qdx, qdz, n_stones=7, thick=0.26, proud=0.14, long_arm=0.82, mat="wih_sandstone_trim")
    # Frontispiece projecting corner quoins (x=995.9..1000.0, z=-7089.3..-7071.7)
    for qcx, qcz, qdx, qdz in ((999.95, -7089.25, -1, 1), (999.95, -7071.75, -1, -1)):
        add_quoin_corner(sc, mesh, qcx, qcz, by + 1.0, by + 12.2, qdx, qdz, n_stones=7, thick=0.24, proud=0.14, long_arm=0.72, mat="wih_quoin_mat")
    # Horizontal rustication base bands wrapping all four Ballhaus facades
    b_bands = [by + 1.30, by + 1.58, by + 1.86, by + 2.14]
    add_rustication_courses(sc, mesh, "X", 996.0, 1, -7097.4, -7063.6, b_bands, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    add_rustication_courses(sc, mesh, "X", 975.8, -1, -7097.4, -7063.6, b_bands, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    add_rustication_courses(sc, mesh, "Z", -7063.4, 1, 976.2, 995.6, b_bands, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    add_rustication_courses(sc, mesh, "Z", -7098.0, -1, 980.0, 991.0, b_bands, band_h=0.15, proud=0.12, mat="wih_quoin_mat")
    # Frontispiece facade rustication bands between columns (x=1000.0 face, z -7089..-7072)
    add_rustication_courses(sc, mesh, "X", 1000.0, 1, -7088.6, -7072.4, b_bands, band_h=0.14, proud=0.10, mat="wih_quoin_mat")
    # Sculpted acanthus capitals on the four engaged frontispiece columns
    for cz in (-7087.6, -7084.5, -7076.5, -7073.4):
        cone_w(sc, mesh, 999.4, cz, by + 11.15, by + 11.55, 0.44, 0.60, "wih_sandstone_trim", segs=10)
        for (dz_v, hemi) in ((-0.48, -1), (0.48, 1)):
            add_disc_axis_w(sc, mesh, "X", 999.85, 1000.06, cz + dz_v, by + 11.40, 0.18, "wih_sandstone_trim", segs=7)
            add_disc_axis_w(sc, mesh, "X", 1000.02, 1000.09, cz + dz_v, by + 11.40, 0.07, "wih_relief_gold", segs=6)
    # Weathering curtains below Ballhaus cornice, string course & window sills
    add_weather_curtain_w(sc, mesh, "X", 996.0, 1, -7097.3, -7063.7, by + 11.80, 2.50)
    add_weather_curtain_w(sc, mesh, "X", 975.8, -1, -7097.3, -7063.7, by + 11.80, 2.50)
    add_weather_curtain_w(sc, mesh, "Z", -7063.4, 1, 976.3, 995.5, by + 11.80, 2.50)
    add_weather_curtain_w(sc, mesh, "Z", -7098.0, -1, 980.1, 990.9, by + 11.80, 2.50)
    add_weather_curtain_w(sc, mesh, "X", 996.0, 1, -7097.3, -7063.7, by + 6.60, 1.45)
    add_weather_curtain_w(sc, mesh, "X", 1000.0, 1, -7089.0, -7072.0, by + 12.00, 2.15)
    for face_ax, wc, od, u0s, u1s, nb, ww, lvls in (
        ("X", 996.0, 1, -7096.6, -7090.4, 2, 2.0, [by + 2.6, by + 7.4]),
        ("X", 996.0, 1, -7070.6, -7064.4, 2, 2.0, [by + 2.6, by + 7.4]),
        ("X", 975.8, -1, -7096.6, -7064.4, 6, 2.0, [by + 2.6, by + 7.4]),
        ("Z", -7063.4, 1, 978.0, 994.0, 4, 2.0, [by + 2.6, by + 7.4]),
        ("Z", -7098.0, -1, 976.5, 979.8, 1, 1.9, [by + 2.6, by + 7.4]),
        ("Z", -7098.0, -1, 991.5, 995.5, 1, 1.9, [by + 2.6, by + 7.4]),
    ):
        sp_n = (u1s - u0s) / float(nb)
        for yl in lvls:
            for ib in range(nb):
                add_weather_sill_w(sc, mesh, face_ax, wc, od, u0s + sp_n * (ib + 0.5), ww + 0.58, yl - 0.18, height=1.18)
    # Cycle 6: Ballhaus base plinth splash-darkening bands + roof balustrade-joint soot
    for (fa, wc, od, ua, ub, uo) in (
        ("X", 996.0, 1, -7097.0, -7064.0, 0.35), ("X", 975.8, -1, -7097.0, -7064.0, 1.45),
        ("Z", -7063.4, 1, 976.4, 995.4, 2.05), ("Z", -7098.0, -1, 980.4, 990.6, 0.85),
    ):
        add_weather_curtain_w(sc, mesh, fa, wc, od, ua, ub, by + 1.62, 0.74, width_m=1.85, u_off=uo, flip_v=True, d=0.016)
        _moss_bh = (fa == "Z" and od < 0) or (fa == "X" and od < 0)
        add_soot_band_w(sc, mesh, fa, wc, od, ua + 0.4, ub - 0.4, by + 13.02, 0.40, width_m=1.65, u_off=uo + 0.6,
                        mat="WIH_WeatherMossDE" if _moss_bh else "WIH_WeatherStreakDE")
    # --- 1b. CYCLE 4: BALLHAUS EAST CEREMONIAL STEPS (x=1000.2..1003.8, strictly dry ground) ---
    cnt_gy = min(sc.ground_y(1003.8, -7088.6), sc.ground_y(1003.8, -7072.4), sc.ground_y(1000.2, -7080.5))
    n_bsteps = 4
    b_run = 0.72
    b_rise = 0.185
    for si in range(n_bsteps):
        sx0 = 1000.15 + si * b_run
        sx1 = sx0 + b_run + 0.06
        sy = cnt_gy + 1.02 - si * b_rise
        if sc.is_asphalt(sx0, -7080.5) or sc.is_asphalt(sx1, -7080.5):
            continue
        box_w(sc, mesh, sx0, sx1, -7088.9, -7072.1, cnt_gy - 0.55, sy, "wih_sandstone_trim", skip_bottom=False)
        box_w(sc, mesh, sx0 - 0.04, sx0 + 0.10, -7088.8, -7072.2, sy, sy + 0.028, "wih_sandstone_dark", skip_bottom=False)
    # Cycle 8: low dark-stone landing apron at the foot of the East steps (terrain-conforming, clear of asphalt)
    if not any(sc.is_asphalt(px, pz) for px in (1003.1, 1005.5) for pz in (-7089.3, -7071.8)):
        add_terrain_paved_slab(sc, 1003.12, 1005.45, -7089.25, -7071.85, "wih_sandstone_dark", lift=0.055, cell=1.2)
        # low dressed kerb edging around the apron's outer (east/north/south) rim
        for kz in (-7089.32, -7071.78):
            box_w(sc, mesh, 1003.10, 1005.52, kz - 0.09, kz + 0.09, 285.35, 285.74, "wih_sandstone_trim", skip_bottom=False)
        box_w(sc, mesh, 1005.45, 1005.62, -7089.32, -7071.78, 285.25, 285.72, "wih_sandstone_trim", skip_bottom=False)
    # Low stepped stair cheek walls framing East steps (Cycle 5/6: heavier cast-iron handrails on both cheeks)
    for z_ck in (-7089.1, -7071.9):
        box_w(sc, mesh, 1000.15, 1003.1, z_ck - 0.34, z_ck + 0.34, cnt_gy - 0.55, cnt_gy + 0.82, "wih_sandstone_pale", skip_bottom=False)
        box_w(sc, mesh, 1000.08, 1003.2, z_ck - 0.42, z_ck + 0.42, cnt_gy + 0.82, cnt_gy + 0.98, "wih_sandstone_trim", skip_bottom=False)
        # classical urn finial on the building-end pier of each cheek wall
        add_urn_pedestal(sc, mesh, 1000.52, z_ck, cnt_gy + 0.86, scale=0.52)
        # exterior flank of each cheek wall: two thicker iron posts + bolder sloped rails + ball finials
        z_out = z_ck + (-0.38 if z_ck < -7080.0 else 0.38)
        y_ck_top = cnt_gy + 0.98
        post_xs = (1000.34, 1002.94)
        post_tops = []
        for pxi in post_xs:
            gy_p = sc.ground_y(pxi, z_out)
            p_top = max(y_ck_top + 0.74, gy_p + 1.04)
            post_tops.append(p_top)
            box_w(sc, mesh, pxi - 0.056, pxi + 0.056, z_out - 0.056, z_out + 0.056, y_ck_top - 0.08, p_top, "iron_frame_mat", skip_bottom=False)
            box_w(sc, mesh, pxi - 0.088, pxi + 0.088, z_out - 0.088, z_out + 0.088, p_top - 0.075, p_top + 0.020, "iron_frame_mat", skip_bottom=False)
            # Cycle 8: larger outer newel globe for mid-distance legibility
            if pxi == post_xs[1]:
                lathe_smooth_w(sc, mesh, pxi, z_out, [(p_top + 0.020, 0.036), (p_top + 0.086, 0.102),
                                                      (p_top + 0.158, 0.118), (p_top + 0.232, 0.052)],
                               "iron_filigree_mat", segs=7, cap_top=True)
            else:
                lathe_smooth_w(sc, mesh, pxi, z_out, [(p_top + 0.020, 0.030), (p_top + 0.078, 0.084),
                                                      (p_top + 0.142, 0.096), (p_top + 0.205, 0.044)],
                               "iron_filigree_mat", segs=6, cap_top=True)
        # gently descending rails from building (x=1000.34) east to outer newel (x=1002.94)
        y_a, y_b = post_tops[0] + 0.035, post_tops[1] + 0.035
        rod_between_w(sc, mesh, (post_xs[0], y_a, z_out), (post_xs[1], y_b, z_out), 0.048, 0.048, "iron_frame_mat", segs=5, cap_end=True, cap_start=True)
        rod_between_w(sc, mesh, (post_xs[0], y_a - 0.34, z_out), (post_xs[1], y_b - 0.34, z_out), 0.032, 0.032, "iron_filigree_mat", segs=4, cap_end=False, cap_start=False)
        # short balusters between the cheek coping and the sloped handrail
        for kb in range(4):
            tb = (kb + 0.5) / 4.0
            xb = post_xs[0] + (post_xs[1] - post_xs[0]) * tb
            y_rail = y_a + (y_b - y_a) * tb
            box_w(sc, mesh, xb - 0.024, xb + 0.024, z_out - 0.024, z_out + 0.024, y_ck_top - 0.05, y_rail, "iron_filigree_mat", skip_bottom=False)
            lathe_smooth_w(sc, mesh, xb, z_out, [(y_rail - 0.16, 0.022), (y_rail - 0.105, 0.074),
                                                 (y_rail - 0.06, 0.082), (y_rail - 0.02, 0.034)],
                           "iron_frame_mat", segs=6, cap_top=True)
    # Cycle 5/6: taller flanking clipped yew cones in terracotta tubs framing the East ceremonial entrance
    for yz_b in (-7091.15, -7069.85):
        add_yew_cone(sc, mesh, 1003.75, yz_b, sc.ground_y(1003.75, yz_b), height=2.42, radius=0.56, tub=True)

    # --- 2. JUSSOW-TEMPEL (circular classical tholos, ctr (696.0, -6998.5)) ---
    jx, jz = 696.0, -6998.5
    jy = sc.ground_y(jx, jz)
    cyl_w(sc, mesh, jx, jz, jy - 3.0, jy + 0.45, 5.1, "wih_sandstone_rustic", segs=14)
    cyl_w(sc, mesh, jx, jz, jy + 0.45, jy + 0.85, 4.5, "wih_sandstone_trim", segs=14)
    cyl_w(sc, mesh, jx, jz, jy + 0.85, jy + 1.15, 3.9, "wih_sandstone_pale", segs=14)
    for i in range(10):
        ang = 2.0 * math.pi * i / 10
        cx = jx + 3.3 * math.cos(ang)
        cz = jz + 3.3 * math.sin(ang)
        fluted_shaft_w(sc, mesh, cx, cz, jy + 1.15, jy + 4.85, 0.30, 0.26, "wih_sandstone_trim", segs=8, flute_depth=0.08)
        cone_w(sc, mesh, cx, cz, jy + 4.85, jy + 5.35, 0.26, 0.42, "wih_sandstone_trim", segs=8)
    cyl_w(sc, mesh, jx, jz, jy + 1.15, jy + 5.15, 1.9, "wih_sandstone_pale", segs=10)
    cyl_w(sc, mesh, jx, jz, jy + 5.25, jy + 5.85, 3.95, "wih_sandstone_trim", segs=14)
    cyl_w(sc, mesh, jx, jz, jy + 5.85, jy + 6.20, 4.05, "wih_sandstone_trim", segs=14)
    cone_w(sc, mesh, jx, jz, jy + 6.20, jy + 7.95, 3.85, 0.25, "cupola_verdigris_mat", segs=14)
    cyl_w(sc, mesh, jx, jz, jy + 7.95, jy + 8.65, 0.14, "wih_relief_gold", segs=8)

    # --- 3. HALLE DES SOKRATES (octagonal classical pavilion, ctr (837.3, -6989.1)) ---
    sx, sz = 837.3, -6989.1
    sy = sc.ground_y(sx, sz)
    cyl_w(sc, mesh, sx, sz, sy - 3.0, sy + 0.8, 4.4, "wih_sandstone_rustic", segs=8)
    cyl_w(sc, mesh, sx, sz, sy + 0.8, sy + 1.15, 4.0, "wih_sandstone_trim", segs=8)
    cyl_w(sc, mesh, sx, sz, sy + 1.15, sy + 5.25, 3.4, "wih_sandstone_pale", segs=8)
    cyl_w(sc, mesh, sx, sz, sy + 5.25, sy + 5.85, 3.9, "wih_sandstone_trim", segs=8)
    cyl_w(sc, mesh, sx, sz, sy + 5.85, sy + 6.15, 4.0, "wih_sandstone_trim", segs=8)
    cone_w(sc, mesh, sx, sz, sy + 6.15, sy + 7.9, 3.78, 0.35, "palace_roof_slate_mat", segs=8)
    for ax, az in ((sx + 3.45, sz), (sx - 3.45, sz), (sx, sz + 3.45), (sx, sz - 3.45)):
        box_w(sc, mesh, ax - 0.72, ax + 0.72, az - 0.72, az + 0.72, sy + 1.9, sy + 4.5, "glass_palace_mat")
        box_w(sc, mesh, ax - 0.82, ax + 0.82, az - 0.82, az + 0.82, sy + 4.5, sy + 4.78, "wih_sandstone_trim")

    # --- 4. MUSIKPAVILLON (semicircular shell bandstand, ctr (782.8, -6842.6)) ---
    mx, mz = 782.8, -6842.6
    my = sc.ground_y(mx, mz)
    cyl_w(sc, mesh, mx, mz, my - 3.0, my + 0.75, 4.5, "wih_sandstone_rustic", segs=12)
    for i in range(6):
        a0 = math.pi * i / 6
        px = mx + 3.8 * math.cos(a0)
        pz = mz + 3.8 * math.sin(a0)
        box_w(sc, mesh, px - 0.55, px + 0.55, pz - 0.55, pz + 0.55, my + 0.75, my + 4.6, "wih_sandstone_pale")
        box_w(sc, mesh, px - 0.65, px + 0.65, pz - 0.65, pz + 0.65, my + 4.6, my + 4.88, "wih_sandstone_trim")
    cyl_w(sc, mesh, mx, mz, my + 4.6, my + 5.2, 4.2, "wih_sandstone_trim", segs=12)
    cone_w(sc, mesh, mx, mz, my + 5.2, my + 6.7, 4.0, 0.5, "cupola_verdigris_mat", segs=12)

    # --- 8. WEST FORE COURT FORMAL BAROQUE PARTERRES, AXIS PROMENADE & LAMPS (x=900..944, z=-6984..-6888) ---
    # Central East-West grand axis promenade (patterned flagstone ribbon following terrain)
    add_gravel_path(sc, [(896.0, -6933.0), (920.0, -6933.0), (945.5, -6933.0)], width=5.4, mat="courtyard_flagstone_mat")
    # Cross paths linking parterres
    add_gravel_path(sc, [(904.0, -6961.0), (943.0, -6961.0)], width=2.8, mat="park_gravel_mat")
    add_gravel_path(sc, [(904.0, -6905.0), (943.0, -6905.0)], width=2.8, mat="park_gravel_mat")
    # North & South formal forecourt parterre beds (each ~32m x 26m)
    fore_beds = [
        ((905.0, 938.0, -6979.0, -6946.0), (915.0, 928.0, -6969.5, -6955.5)),
        ((905.0, 938.0, -6920.0, -6887.0), (915.0, 928.0, -6910.5, -6896.5)),
    ]
    for (ox0, ox1, oz0, oz1), (ix0, ix1, iz0, iz1) in fore_beds:
        add_stone_wall_ribbon(sc, [(ox0, oz0), (ox1, oz0), (ox1, oz1), (ox0, oz1), (ox0, oz0)],
                              height=0.30, thickness=0.40, mat="wih_sandstone_trim", bury=1.0)
        add_boxwood_hedge_poly(sc, [(ox0 + 0.7, oz0 + 0.7), (ox1 - 0.7, oz0 + 0.7), (ox1 - 0.7, oz1 - 0.7), (ox0 + 0.7, oz1 - 0.7)],
                               height=0.78, width=0.58, seed=71 + int(abs(oz0)))
        add_boxwood_hedge_poly(sc, [(ix0, iz0), (ix1, iz0), (ix1, iz1), (ix0, iz1)],
                               height=0.60, width=0.48, seed=83 + int(abs(oz0)))
        cx_b, cz_b = 0.5 * (ox0 + ox1), 0.5 * (oz0 + oz1)
        add_urn_pedestal(sc, mesh, cx_b, cz_b, sc.ground_y(cx_b, cz_b) + 0.06, scale=0.92)
    # Grand forecourt gateway piers at west end of axis & east Cour d'Honneur gated piers
    for gz in (-6936.4, -6929.6):
        add_urn_pedestal(sc, mesh, 897.2, gz, sc.ground_y(897.2, gz) + 0.05, scale=1.12)
    # Cycle 4: Baroque forecourt parterre enrichment (diagonal gravel cross-paths, yew cones,
    # and crisp multi-row alternating flower strip beds bordered by low clipped boxwood)
    for fb_i, ((ox0, ox1, oz0, oz1), (ix0, ix1, iz0, iz1)) in enumerate(fore_beds):
        fx_c = 0.5 * (ox0 + ox1)
        fz_c = 0.5 * (oz0 + oz1)
        add_gravel_path(sc, [(ox0 + 1.6, oz0 + 1.6), (fx_c, fz_c), (ox1 - 1.6, oz1 - 1.6)], width=2.2, mat="park_gravel_mat")
        add_gravel_path(sc, [(ox0 + 1.6, oz1 - 1.6), (fx_c, fz_c), (ox1 - 1.6, oz0 + 1.6)], width=2.2, mat="park_gravel_mat")
        if fb_i == 0:
            f_strip_beds = [
                (932.7, -6964.3, 2.8, 2.8, ("flower_bed_red_mat", "flower_bed_gold_mat", "flower_bed_lav_mat")),
                (910.2, -6964.8, 2.8, 2.8, ("flower_bed_gold_mat", "flower_bed_red_mat", "flower_bed_gold_mat")),
                (919.2, -6973.8, 2.8, 2.8, ("flower_bed_lav_mat", "flower_bed_red_mat", "flower_bed_gold_mat")),
                (919.2, -6951.3, 2.8, 2.8, ("flower_bed_red_mat", "flower_bed_gold_mat", "flower_bed_lav_mat")),
                # Cycle 5: smaller 2.0 m beds completing the remaining NE & NW quadrants
                (932.9, -6957.4, 1.0, 1.0, ("flower_bed_gold_mat", "flower_bed_lav_mat", "flower_bed_red_mat")),
                (910.1, -6958.2, 1.0, 1.0, ("flower_bed_lav_mat", "flower_bed_gold_mat", "flower_bed_red_mat")),
            ]
        else:
            f_strip_beds = [
                (932.7, -6905.3, 2.8, 2.8, ("flower_bed_red_mat", "flower_bed_gold_mat", "flower_bed_lav_mat")),
                (910.2, -6905.8, 2.8, 2.8, ("flower_bed_gold_mat", "flower_bed_red_mat", "flower_bed_gold_mat")),
                (919.2, -6914.8, 2.8, 2.8, ("flower_bed_lav_mat", "flower_bed_red_mat", "flower_bed_gold_mat")),
                # Cycle 5: smaller 2.0 m beds completing the remaining SE, SW & S quadrants
                (932.9, -6898.8, 1.0, 1.0, ("flower_bed_red_mat", "flower_bed_lav_mat", "flower_bed_gold_mat")),
                (910.1, -6899.6, 1.0, 1.0, ("flower_bed_gold_mat", "flower_bed_lav_mat", "flower_bed_red_mat")),
                (924.5, -6914.6, 1.0, 1.0, ("flower_bed_red_mat", "flower_bed_gold_mat", "flower_bed_lav_mat")),
            ]
        for sbx, sbz, shx, shz, spal in f_strip_beds:
            small_bed = (shx < 1.5)
            add_flower_strip_bed(sc, mesh, sbx, sbz, shx, shz, palette=spal, frame=True,
                                 border_w=0.26 if small_bed else 0.30, border_h=0.32 if small_bed else 0.36,
                                 n_strips=4 if small_bed else 6, lift=0.10)
        # Sculpted clipped yew cones at each outer corner
        for yx, yz in ((ox0 + 2.2, oz0 + 2.2), (ox1 - 2.2, oz0 + 2.2), (ox0 + 2.2, oz1 - 2.2), (ox1 - 2.2, oz1 - 2.2)):
            add_yew_cone(sc, mesh, yx, yz, sc.ground_y(yx, yz), height=2.45, radius=0.60, tub=True)

    # Cycle 3: EXTENDED WEST FORECOURT ALLEE, BAROQUE ROND-POINT & HERITAGE INFO BOARDS (x=820..898, z=-6958..-6908)
    # Extended formal flagstone west approach apron & tree-lined allée flanking the main axis
    add_gravel_path(sc, [(822.0, -6933.0), (870.0, -6933.0), (897.5, -6933.0)], width=5.4, mat="courtyard_flagstone_mat")
    # Circular Baroque gravel rond-point at west approach terminus (x=829, z=-6933)
    rp_pts = []
    for k in range(17):
        ang = 2.0 * math.pi * k / 16.0
        rp_pts.append((829.0 + 5.6 * math.cos(ang), -6933.0 + 5.6 * math.sin(ang)))
    add_gravel_path(sc, rp_pts, width=4.4, mat="park_gravel_mat")
    # Low clipped boxwood borders framing the allée promenade (N & S sides)
    add_boxwood_hedge_poly(sc, [(840.0, -6939.8), (894.0, -6939.8)], height=0.68, width=0.52, seed=91)
    add_boxwood_hedge_poly(sc, [(840.0, -6926.2), (894.0, -6926.2)], height=0.68, width=0.52, seed=92)
    # Formal rows of clipped yew cones lining both sides of the allée
    for ax in (845.0, 860.0, 875.0, 890.0):
        add_yew_cone(sc, mesh, ax, -6943.2, sc.ground_y(ax, -6943.2), height=2.35, radius=0.58, tub=True)
        add_yew_cone(sc, mesh, ax, -6922.8, sc.ground_y(ax, -6922.8), height=2.35, radius=0.58, tub=True)
    # Heritage tree-lined allée (2 rows of mature linden/oak flanking the axis at x=844,858,872,888)
    for tx, tz, sp, s_t in [
        (846.0, -6946.8, "linden", 1.14), (861.0, -6946.8, "linden", 1.10), (876.0, -6946.8, "oak", 1.16), (890.0, -6946.8, "linden", 1.08),
        (846.0, -6919.2, "linden", 1.12), (861.0, -6919.2, "oak", 1.14), (876.0, -6919.2, "linden", 1.12), (890.0, -6919.2, "linden", 1.08),
    ]:
        add_mixed_native_tree(sc, tx, tz, sp, s_t, placed_trees, min_sep=7.5)
    # UNESCO heritage information boards (green iron lecterns with crisp PIL text faces)
    sign_wih = sc.mat_bank.make_shop_sign_tex("SCHLOSS WILHELMSHOEHE", bg_rgb=(22, 62, 42), fg_rgb=(246, 234, 198))
    sign_unesco = sc.mat_bank.make_shop_sign_tex("UNESCO WELTERBE BERG PARK", bg_rgb=(22, 62, 42), fg_rgb=(246, 234, 198))
    sign_hof = sc.mat_bank.make_shop_sign_tex("COUR D'HONNEUR 1786-1798", bg_rgb=(22, 62, 42), fg_rgb=(246, 234, 198))
    for bx, bz, bdir, smat in [
        (839.5, -6937.2, "E", sign_wih),
        (839.5, -6928.8, "E", sign_unesco),
        (900.5, -6947.8, "E", sign_hof),
        (945.2, -6945.2, "E", sign_hof),
    ]:
        if not sc.is_asphalt(bx, bz):
            add_heritage_info_board(sc, mesh, bx, bz, face_dir=bdir, sign_mat=smat)
    # Extended formal mushroom pilzleuchte rows along allée & rond-point
    sc.add_lamp_row([(826.0, -6938.5), (826.0, -6927.5)], spacing=11.5, style="pilzleuchte", height=4.1, min_dedup_m=9.5)
    sc.add_lamp_row([(850.0, -6938.0), (882.0, -6938.0)], spacing=24.0, style="pilzleuchte", height=4.1, min_dedup_m=11.0)
    sc.add_lamp_row([(850.0, -6928.0), (882.0, -6928.0)], spacing=24.0, style="pilzleuchte", height=4.1, min_dedup_m=11.0)
    # Additional park benches along the extended allée
    for bx, bz, yaw in [(846.0, -6940.6, 0.0), (883.0, -6925.4, 180.0)]:
        if not sc.is_asphalt(bx, bz):
            furniture_de.add_german_park_bench(sc, (bx, bz), yaw=yaw, length=1.85)
    # Classical mushroom park lamps along forecourt axis & courtyard edges
    sc.add_lamp_row([(903.0, -6937.5), (927.0, -6937.5), (943.0, -6937.5)], spacing=13.5, style="pilzleuchte", height=4.1, min_dedup_m=11.0)
    sc.add_lamp_row([(903.0, -6928.5), (927.0, -6928.5), (943.0, -6928.5)], spacing=21.0, style="pilzleuchte", height=4.1, min_dedup_m=11.0)
    # Park benches in forecourt
    for bx, bz, yaw in [(903.5, -6940.8, 0.0), (903.5, -6925.2, 180.0), (941.0, -6941.0, 0.0), (941.0, -6925.0, 180.0)]:
        if not sc.is_asphalt(bx, bz):
            furniture_de.add_german_park_bench(sc, (bx, bz), yaw=yaw, length=1.85)
    # Stone bollards along forecourt boundary (off axis)
    for bz in (-6942.0, -6924.0):
        if not sc.is_asphalt(899.0, bz):
            furniture_de.add_stvo_bollard(sc, (899.0, bz), yaw=0.0, style="urban_bollard", height=0.95)


    # --- 5. BERGPARK GRAVEL WALKS & RETAINING WALLS (Cycle 3: strictly dry land above COVER_WATER lakes) ---
    add_gravel_path(sc, [(955, -7012), (966, -7042), (978, -7058), (984, -7060)], width=4.4)
    # West promenade stops cleanly on the dry east bank of the Jussow-Tempel pond (no path across water!)
    add_gravel_path(sc, [(942, -6933), (895, -6948), (850, -6968), (802, -6984), (774, -6992), (758, -6994)], width=4.2)
    # Dry bank promenade loop hugging the east & north dry shore around Jussow pond
    add_gravel_path(sc, [(774, -6992), (772, -7008), (764, -7022), (742, -7028), (724, -7024)], width=3.6)
    add_gravel_path(sc, [(850, -6968), (840, -6986)], width=3.2)
    add_gravel_path(sc, [(802, -6984), (790, -6905), (784, -6850)], width=3.2)
    add_gravel_path(sc, [(900, -6940), (860, -6942), (840, -6928), (802, -6905)], width=3.6)
    park_path_pts.extend([
        [(955, -7012), (966, -7042), (978, -7058), (984, -7060)],
        [(942, -6933), (895, -6948), (850, -6968), (802, -6984), (774, -6992), (758, -6994)],
        [(774, -6992), (772, -7008), (764, -7022), (742, -7028), (724, -7024)],
        [(850, -6968), (840, -6986)],
        [(802, -6984), (790, -6905), (784, -6850)],
        [(900, -6940), (860, -6942), (840, -6928), (802, -6905)],
    ])
    add_stone_wall_ribbon(sc, [(956, -7022), (956, -7056)], height=1.3, thickness=0.75)
    add_stone_wall_ribbon(sc, [(942, -6910), (942, -6955)], height=1.1, thickness=0.7)
    add_stone_wall_ribbon(sc, [(762, -6986), (762, -7006)], height=1.2, thickness=0.7)

    # Organic hedges (alphaMode=MASK) flanking Ballhaus east ceremonial steps (clear of step walkway)
    sc.add_hedge([(1005.0, -7093.6), (1010.2, -7093.6)], height=1.05, width=0.86, style="privet_trimmed", seed=21)
    sc.add_hedge([(1005.0, -7067.4), (1010.2, -7067.4)], height=1.05, width=0.86, style="privet_trimmed", seed=24)
    sc.add_hedge([(870, -6968), (844, -6979)], height=1.25, width=0.95, style="beech_hedge", seed=22)

    # Cycle 9: dark wet-stone bank boulders along the lower cascade/basin edges (strictly dry COVER_WATER-free cells)
    wet_bank_sites = [
        (749.0, -6980.0, 0.62, 0.46, 201), (749.0, -6972.0, 0.54, 0.40, 202), (755.0, -6960.0, 0.68, 0.50, 203),
        (755.0, -6952.0, 0.56, 0.42, 204), (752.0, -6944.0, 0.52, 0.38, 205), (743.0, -6920.0, 0.64, 0.46, 206),
        (740.0, -6916.0, 0.50, 0.36, 207), (734.0, -6908.0, 0.58, 0.42, 208), (731.0, -6900.0, 0.52, 0.40, 209),
        (728.0, -6896.0, 0.48, 0.34, 210), (722.0, -6892.0, 0.60, 0.44, 211), (719.0, -6888.0, 0.50, 0.38, 212),
        (716.0, -6884.0, 0.56, 0.40, 213), (710.0, -6872.0, 0.64, 0.46, 214), (725.0, -6868.0, 0.50, 0.36, 215),
        (713.0, -6860.0, 0.58, 0.42, 216), (710.0, -6848.0, 0.54, 0.40, 217),
        (683.0, -6960.0, 0.60, 0.44, 218), (683.0, -6948.0, 0.52, 0.38, 219), (683.0, -6944.0, 0.48, 0.34, 220),
        (689.0, -6936.0, 0.54, 0.40, 221), (689.0, -6920.0, 0.58, 0.42, 222), (683.0, -6908.0, 0.50, 0.36, 223),
        (680.0, -6892.0, 0.62, 0.44, 224), (683.0, -6888.0, 0.46, 0.32, 225), (674.0, -6880.0, 0.56, 0.40, 226),
        # Cycle 10: brook-channel wet-stone rim extending toward the Schlossteich inlet (dry-bank validated)
        (1074.0, -6736.0, 0.56, 0.40, 231), (1068.0, -6728.0, 0.50, 0.38, 232), (1064.0, -6722.0, 0.58, 0.42, 233),
        (1058.0, -6718.0, 0.52, 0.38, 234), (1052.0, -6714.0, 0.48, 0.36, 235), (1050.0, -6696.0, 0.54, 0.40, 236),
        (1046.0, -6692.0, 0.50, 0.36, 237), (1028.0, -6678.0, 0.56, 0.42, 238), (1024.0, -6674.0, 0.46, 0.34, 239),
        (1020.0, -6670.0, 0.52, 0.38, 240), (1016.0, -6664.0, 0.48, 0.36, 241), (1012.0, -6660.0, 0.54, 0.40, 242),
        # Cycle 11: upstream brook stones + fill along confirmed dry bank cells
        (1072.0, -6734.0, 0.52, 0.38, 243), (1070.0, -6732.0, 0.48, 0.34, 244), (1066.0, -6724.0, 0.54, 0.40, 245),
        (1062.0, -6720.0, 0.46, 0.34, 246), (1054.0, -6716.0, 0.50, 0.36, 247), (1050.0, -6712.0, 0.48, 0.34, 248),
        (1048.0, -6694.0, 0.52, 0.38, 249), (1026.0, -6676.0, 0.50, 0.36, 250), (1022.0, -6672.0, 0.48, 0.34, 251),
        (1018.0, -6666.0, 0.52, 0.38, 252), (1014.0, -6662.0, 0.46, 0.34, 253), (1002.0, -6650.0, 0.54, 0.40, 254),
        # Cycle 12: final wet-stone extension up the brook (z -6650..-6638 dry bank)
        (1000.0, -6648.0, 0.50, 0.36, 255), (998.0, -6646.0, 0.46, 0.34, 256), (994.0, -6644.0, 0.54, 0.40, 257),
        (992.0, -6642.0, 0.48, 0.36, 258), (990.0, -6640.0, 0.52, 0.38, 259),
    ]
    _wb_probes = ((0.0, 0.0), (0.44, 0.0), (-0.44, 0.0), (0.0, 0.44), (0.0, -0.44))
    for (wbx, wbz, wbr, wbh, wbs) in wet_bank_sites:
        if any(is_water_exact(wbx + ox, wbz + oz) for ox, oz in _wb_probes):
            continue
        if sc.is_asphalt(wbx, wbz):
            continue
        add_bank_boulder_w(sc, mesh, wbx, wbz, radius=wbr, height=wbh, seed=wbs, mat="wih_wetstone_mat")
        # paired small dark wet pebble for bank texture
        px2, pz2 = wbx + 0.55, wbz - 0.42
        if not is_water_exact(px2, pz2) and not sc.is_asphalt(px2, pz2):
            add_bank_boulder_w(sc, mesh, px2, pz2, radius=0.22, height=0.20, seed=wbs + 31, mat="wih_wetstone_mat")

    # Cycle 13: dry-bank sedge/reed clumps along lower cascade/basin & upstream brook (water-margin naturalism)
    cascade_brook_sedges = [
        # lower cascade / basin dry margins (x 665..755, z -6987..-6852)
        (665.0, -6987.0, 0.78, 0.58, 301), (707.0, -6987.0, 0.72, 0.56, 302), (668.0, -6984.0, 0.84, 0.60, 303),
        (692.0, -6981.0, 0.76, 0.58, 304), (701.0, -6981.0, 0.80, 0.58, 305), (749.0, -6975.0, 0.74, 0.56, 306),
        (692.0, -6969.0, 0.82, 0.60, 307), (683.0, -6963.0, 0.78, 0.58, 308), (698.0, -6957.0, 0.74, 0.56, 309),
        (755.0, -6957.0, 0.80, 0.58, 310), (701.0, -6954.0, 0.76, 0.58, 311), (683.0, -6951.0, 0.82, 0.60, 312),
        (749.0, -6939.0, 0.78, 0.58, 313), (689.0, -6933.0, 0.74, 0.56, 314), (689.0, -6918.0, 0.80, 0.58, 315),
        (740.0, -6915.0, 0.76, 0.58, 316), (677.0, -6903.0, 0.82, 0.60, 317), (731.0, -6897.0, 0.74, 0.56, 318),
        (683.0, -6894.0, 0.78, 0.58, 319), (689.0, -6888.0, 0.80, 0.58, 320), (668.0, -6879.0, 0.76, 0.58, 321),
        (695.0, -6879.0, 0.82, 0.60, 322), (704.0, -6873.0, 0.74, 0.56, 323), (713.0, -6873.0, 0.78, 0.58, 324),
        (725.0, -6870.0, 0.80, 0.58, 325), (713.0, -6864.0, 0.76, 0.58, 326), (713.0, -6858.0, 0.74, 0.56, 327),
        # brook banks toward Schlossteich inlet (x 987..1077, z -6741..-6645)
        (987.0, -6741.0, 0.78, 0.58, 341), (1008.0, -6741.0, 0.82, 0.60, 342), (1071.0, -6741.0, 0.76, 0.58, 343),
        (999.0, -6738.0, 0.74, 0.56, 344), (1020.0, -6735.0, 0.80, 0.58, 345), (1077.0, -6735.0, 0.78, 0.58, 346),
        (1065.0, -6732.0, 0.82, 0.60, 347), (1032.0, -6729.0, 0.76, 0.58, 348), (1059.0, -6729.0, 0.74, 0.56, 349),
        (1017.0, -6723.0, 0.80, 0.58, 350), (1053.0, -6723.0, 0.78, 0.58, 351), (1023.0, -6717.0, 0.82, 0.60, 352),
        (1047.0, -6717.0, 0.76, 0.58, 353), (1059.0, -6717.0, 0.74, 0.56, 354), (1050.0, -6705.0, 0.80, 0.58, 355),
        (1035.0, -6693.0, 0.78, 0.58, 356), (1026.0, -6681.0, 0.82, 0.60, 357), (1026.0, -6675.0, 0.76, 0.58, 358),
        (1017.0, -6672.0, 0.78, 0.58, 359), (1020.0, -6669.0, 0.74, 0.56, 360), (1011.0, -6666.0, 0.80, 0.58, 361),
        (1017.0, -6663.0, 0.76, 0.58, 362), (987.0, -6645.0, 0.78, 0.58, 363), (996.0, -6645.0, 0.82, 0.60, 364),
    ]
    _cb_sedge_kept = 0
    for (sbx, sbz, sbh, sbs, sseed) in cascade_brook_sedges:
        if any(is_water_exact(sbx + ox, sbz + oz) for ox, oz in _wb_probes):
            continue
        if sc.is_asphalt(sbx, sbz):
            continue
        # keep clear of the dark wet-stone boulders placed just above
        if any(math.hypot(sbx - wbx, sbz - wbz) < 0.85 for (wbx, wbz, _r, _h, _s) in wet_bank_sites):
            continue
        add_sedge_tuft_w(sc, mesh, sbx, sbz, height=sbh, spread=sbs, seed=sseed, mat="WIH_SedgeLeafMaskDE")
        _cb_sedge_kept += 1
    print(f"[KS-022] Cascade/brook dry-margin sedge clumps kept: {_cb_sedge_kept}")

    # Cycle 14: cascade-foot interpretation board and viewing benches on dry ground above the basin
    if not sc.is_asphalt(764.0, -6936.0):
        _sgn_casc = sc.mat_bank.make_shop_sign_tex("KASKADEN WASSERKUNST", bg_rgb=(28, 48, 36), fg_rgb=(246, 234, 198))
        add_heritage_info_board(sc, mesh, 764.0, -6936.0, face_dir="E", sign_mat=_sgn_casc)
    for _cbx, _cbz, _cyaw in ((766.0, -6950.0, 270.0), (766.0, -6910.0, 270.0)):
        if not sc.is_asphalt(_cbx, _cbz):
            furniture_de.add_german_park_bench(sc, (_cbx, _cbz), yaw=_cyaw, length=1.85)

    # Park benches & lamps
    for bx, bz, yaw in [
        (1009.2, -7069.2, 0.0), (982.0, -7058.0, 0.0),
        (916.0, -6946.0, 180.0), (872.0, -6964.0, 180.0),
        (820.0, -6974.0, 180.0), (788.0, -6862.0, 90.0),
        (712.0, -6990.0, 90.0), (846.0, -6972.0, 90.0),
    ]:
        if not sc.is_asphalt(bx, bz):
            furniture_de.add_german_park_bench(sc, (bx, bz), yaw=yaw, length=1.85)
    _lamp0_s = len(sc.lamp_positions)
    sc.add_lamp_row([(1010.4, -7065.8), (1010.4, -7095.4)], spacing=14.0, style="pilzleuchte", height=4.2, min_dedup_m=11.0)
    sc.add_lamp_row([(914.0, -6944.0), (870.0, -6962.0), (722.0, -6988.0)], spacing=24.0, style="pilzleuchte", height=4.2, min_dedup_m=11.0)
    add_wih_lamp_glow_sleeves(sc, _lamp0_s, 4.2, every=3)
    # Park bollards near Ballhaus forecourt & temple walk
    for bx, bz in ((1001.5, -7066.0), (1001.5, -7095.0), (703.0, -6993.5)):
        if not sc.is_asphalt(bx, bz):
            furniture_de.add_stvo_bollard(sc, (bx, bz), yaw=0.0, style="urban_bollard", height=0.95)

    # Park monuments & Ballhaus avoid rects for tree scatter
    avoid_rects.extend([
        (964.0, 1007.0, -7106.0, -7057.0),   # Ballhaus
        (891.0, 947.0, -6996.0, -6880.0),    # West forecourt & parterre
        (938.0, 1046.0, -7108.0, -6840.0),   # Palace, Ballhaus east, courtyard
    ])
    return sc


# ===========================================================================
# SUB-BLOCKS 4..7: MULANG HILLSIDE RESIDENTIAL DISTRICT (LoD2 buildings)
# ===========================================================================
def add_mulang_shutters(sc, bh, seed=0):
    """Cycle 9/10: louvered timber shutters beside compact facade windows (exact compact grid math).

    Cycle 10: three paint variants (forest green, sage, oxblood-brown) plus deterministic
    partly-open splay (~24 deg) on a subset of panels for real Bavarian/Hessen street depth.
    """
    mesh = sc.mesh
    faces = [fk for fk in bh.faces if fk in ("N", "S", "E", "W")]
    if not faces:
        return
    faces_sorted = sorted(faces, key=lambda fk: -float(bh.faces[fk]["L"]))
    longest = faces_sorted[0]
    chosen = [longest]
    if len(faces_sorted) > 1 and (seed % 3) != 0:
        chosen.append(faces_sorted[1])
    paints = ("wih_shutter_mat", "wih_shutter_sage_mat", "wih_shutter_brown_mat")
    for fk in chosen:
        fr = bh.faces[fk]
        L = float(fr["L"])
        if L < 4.2:
            continue
        y_base = float(fr["y_base"])
        y_top = float(fr["y_top"])
        floors = max(1, int(bh.floors))
        fl_h = (y_top - y_base) / float(floors)
        is_prim = (fk == longest)
        bays = max(1, min(6 if is_prim else 4, int(round(L / (3.8 if is_prim else 4.8)))))
        margin = min(0.85, L * 0.10)
        span = max(0.5, L - 2.0 * margin)
        bay_w = span / float(max(1, bays))
        win_w = min(1.55, bay_w * 0.56)
        win_h = min(1.55, fl_h * 0.54)
        avail = (bay_w - win_w) * 0.5
        sw = min(0.50, avail * 0.86)
        if sw < 0.18:
            continue
        p0x, p0z = fr["p0"]
        ux, uz = fr["ux"], fr["uz"]
        nx, nz = fr["nx"], fr["nz"]

        def pt_l(u, y, out_d=0.0):
            return sc.to_local(p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)

        fl_list = [fl for fl in (0, 1) if fl < floors]
        for fl in fl_list:
            cy = y_base + fl * fl_h + fl_h * 0.54
            y0 = max(y_base + 0.35, cy - win_h * 0.5)
            y1 = min(y_top - 0.28, cy + win_h * 0.5)
            if y1 - y0 < 0.6:
                continue
            for b in range(bays):
                if (b + fl + seed) % 3 == 2:
                    continue  # leave some windows unshuttered for natural variety
                cu = margin + (b + 0.5) * bay_w
                u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
                mat_s = paints[(b * 3 + fl * 5 + seed * 2 + (0 if fk == longest else 1)) % 3]
                for side_u in (0, 1):
                    # hinge edge touches window frame; free edge extends outward along face
                    if side_u == 0:
                        dir_s = -1.0
                        hinge_u = u0 - 0.04
                        free_flat = hinge_u - sw
                    else:
                        dir_s = 1.0
                        hinge_u = u1 + 0.04
                        free_flat = hinge_u + sw
                    if min(hinge_u, free_flat) < 0.12 or max(hinge_u, free_flat) > L - 0.12:
                        continue
                    splay = ((b * 5 + fl * 3 + seed * 7 + side_u * 2) % 5 == 0)
                    if splay:
                        ang = 0.42
                        free_u = hinge_u + dir_s * sw * math.cos(ang)
                        free_out = 0.032 + sw * math.sin(ang)
                    else:
                        free_u = free_flat
                        free_out = 0.032
                    ua, ub = (free_u, hinge_u) if free_u < hinge_u else (hinge_u, free_u)
                    oa, ob = (free_out, 0.032) if free_u < hinge_u else (0.032, free_out)
                    # shutter panel quad (proud of wall, behind the window frame)
                    mesh.add_quad_auto_uv(pt_l(ua, y0, oa), pt_l(ub, y0, ob),
                                          pt_l(ub, y1, ob), pt_l(ua, y1, oa),
                                          mat_s, uv_scale=1.2)
                    # two thin louver slat rails interpolated over 12%..88% of the panel span
                    ym = 0.5 * (y0 + y1)
                    for yy in (ym - 0.28, ym + 0.28):
                        t0r, t1r = 0.12, 0.88
                        ur_a = ua + (ub - ua) * t0r
                        ur_b = ua + (ub - ua) * t1r
                        or_a = oa + (ob - oa) * t0r + 0.014
                        or_b = oa + (ob - oa) * t1r + 0.014
                        mesh.add_quad_auto_uv(pt_l(ur_a, yy - 0.035, or_a), pt_l(ur_b, yy - 0.035, or_b),
                                              pt_l(ur_b, yy + 0.035, or_b), pt_l(ur_a, yy + 0.035, or_a),
                                              mat_s, uv_scale=1.2)

# ---------------------------------------------------------------------------
# Cycle 16: Bespoke Bergpark / Mulang Chinoiserie & Historic Village Landmarks
# (replaces stock procedural LoD2 boxes for all named OSM historic structures)
# ---------------------------------------------------------------------------
def _mulang_roof_base(scene, mesh, cx, cz, y_base, y_eave, y_ridge, half_x, half_z, mat_roof, hip_axis="x"):
    """Hipped / pyramidal classical roof shell with deep eaves + doubled curved hip ridges."""
    ox, oz = half_x + 0.85, half_z + 0.85
    y_drop = y_eave - 0.16
    # eave underside soffit
    for (ax, az, bx, bz) in ((-ox, -oz, ox, -oz), (ox, -oz, ox, oz), (ox, oz, -ox, oz), (-ox, oz, -ox, -oz)):
        p = [scene.to_local(cx + ax, y_drop, cz + az), scene.to_local(cx + bx, y_drop, cz + bz),
             scene.to_local(cx + bx, y_eave + 0.10, cz + bz), scene.to_local(cx + ax, y_eave + 0.10, cz + az)]
        mesh.add_quad_auto_uv(p[0], p[3], p[2], p[1], "wih_sandstone_dark", uv_scale=0.6, force_up=False)
    if hip_axis == "pyr":
        pts_e = [(cx - ox, y_eave, cz - oz), (cx + ox, y_eave, cz - oz), (cx + ox, y_eave, cz + oz), (cx - ox, y_eave, cz + oz)]
        r = scene.to_local(cx, y_ridge, cz)
        for i in range(4):
            a, b = pts_e[i], pts_e[(i + 1) % 4]
            la, lb = scene.to_local(*a), scene.to_local(*b)
            # ensure upward-facing slope normal (local z > 0)
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (r[0] - la[0], r[1] - la[1], r[2] - la[2])
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            if nz < 0.0:
                la, lb = lb, la
            mesh.add_tri_world(la, lb, r, mat_roof)
        # four curved corner hip ridges sweeping upward
        for (ax, az) in ((-ox, -oz), (ox, -oz), (ox, oz), (-ox, oz)):
            rod_between_w(scene, mesh, (cx + ax * 0.96, y_eave + 0.06, cz + az * 0.96), (cx + ax * 0.55, y_eave + (y_ridge - y_eave) * 0.55, cz + az * 0.55),
                          0.11, 0.085, "wih_dragon_gold", segs=5, cap_end=False)
            rod_between_w(scene, mesh, (cx + ax * 0.55, y_eave + (y_ridge - y_eave) * 0.55, cz + az * 0.55), (cx + ax * 0.10, y_ridge + 0.12, cz + az * 0.10),
                          0.085, 0.05, "wih_dragon_gold", segs=5, cap_end=True)
            # upturned eave finial horn
            rod_between_w(scene, mesh, (cx + ax * 0.94, y_eave + 0.05, cz + az * 0.94), (cx + ax * 1.12, y_eave + 0.46, cz + az * 1.12),
                          0.085, 0.028, "wih_dragon_gold", segs=4, cap_end=True)
        # gilded lotus finial at apex
        lathe_smooth_w(scene, mesh, cx, cz, [(y_ridge - 0.08, 0.30), (y_ridge + 0.26, 0.42), (y_ridge + 0.56, 0.22), (y_ridge + 0.86, 0.055)],
                       "wih_dragon_gold", segs=8, cap_top=True)
        return
    # hip roof with ridge along X (default)
    r_hx = max(0.4, half_x - half_z * 0.55)
    r0 = scene.to_local(cx - r_hx, y_ridge, cz)
    r1 = scene.to_local(cx + r_hx, y_ridge, cz)
    A = scene.to_local(cx - ox, y_eave, cz - oz); B = scene.to_local(cx + ox, y_eave, cz - oz)
    C = scene.to_local(cx + ox, y_eave, cz + oz); D = scene.to_local(cx - ox, y_eave, cz + oz)
    quad_out_l(mesh, A, B, r1, r0, mat_roof, (0.0, 0.0, 1.0))
    quad_out_l(mesh, D, r0, r1, C, mat_roof, (0.0, 0.0, 1.0))
    tri_out_l(mesh, A, r0, D, mat_roof, (0.0, 0.0, 1.0))
    tri_out_l(mesh, B, C, r1, mat_roof, (0.0, 0.0, 1.0))
    # ridge + hip crests in gilded wood/dragon relief
    rod_between_w(scene, mesh, (cx - r_hx, y_ridge + 0.08, cz), (cx + r_hx, y_ridge + 0.08, cz), 0.10, 0.10, "wih_dragon_gold", segs=5, cap_end=True, cap_start=True)
    for (ax, az) in ((-ox, -oz), (ox, -oz), (ox, oz), (-ox, oz)):
        rid_x = -r_hx if ax < 0 else r_hx
        rod_between_w(scene, mesh, (cx + ax * 0.96, y_eave + 0.05, cz + az * 0.96), (cx + rid_x, y_ridge + 0.06, cz),
                      0.095, 0.06, "wih_dragon_gold", segs=5, cap_end=False)
        rod_between_w(scene, mesh, (cx + ax * 0.94, y_eave + 0.04, cz + az * 0.94), (cx + ax * 1.10, y_eave + 0.42, cz + az * 1.10),
                      0.075, 0.024, "wih_dragon_gold", segs=4, cap_end=True)
    for fx in (-r_hx - 0.15, r_hx + 0.15):
        lathe_smooth_w(scene, mesh, cx + fx, cz, [(y_ridge, 0.16), (y_ridge + 0.28, 0.20), (y_ridge + 0.52, 0.06)], "wih_dragon_gold", segs=6, cap_top=True)


def _mulang_octagon_walls(scene, mesh, cx, cz, ybot, ytop, r, mat_wall, mat_trim, n=8, rot=math.pi / 8, plinth_h=0.5, mat_plinth="wih_sandstone_rustic"):
    """Octagonal/rotunda classical wall stack with plinth and cornice rim."""
    pts = [(cx + r * math.cos(rot + 2 * math.pi * i / n), cz + r * math.sin(rot + 2 * math.pi * i / n)) for i in range(n)]
    scene.mesh.add_cylinder_world(*scene.to_local(cx, ybot, cz)[:2], scene.to_local(cx, ybot, cz)[2], scene.to_local(cx, ytop, cz)[2], r, mat_wall, segs=n, cap_top=False)
    # plinth ring
    scene.mesh.add_cylinder_world(*scene.to_local(cx, ybot - 0.4, cz)[:2], scene.to_local(cx, ybot - 0.4, cz)[2], scene.to_local(cx, ybot + plinth_h, cz)[2], r + 0.22, mat_plinth, segs=n, cap_top=False)
    # cornice rim
    scene.mesh.add_cylinder_world(*scene.to_local(cx, ytop - 0.22, cz)[:2], scene.to_local(cx, ytop - 0.22, cz)[2], scene.to_local(cx, ytop + 0.12, cz)[2], r + 0.30, mat_trim, segs=n, cap_top=True)
    return pts


def add_bespoke_pagode(sc, mesh, cx, cz):
    """Chinoiserie Pagode Mulang (1782): single-storey octagonal tholos with curved Chinese roof, vermilion columns,
    lattice glazing, dragon reliefs, inscribed plaque & curving garden path."""
    gy = sc.ground_y(cx, cz)
    # octagonal stone terrace + 3 shallow steps on south-east approach
    cyl_w(sc, mesh, cx, cz, gy - 1.6, gy + 0.42, 5.3, "wih_sandstone_rustic", segs=8)
    cyl_w(sc, mesh, cx, cz, gy + 0.42, gy + 0.72, 5.0, "wih_sandstone_trim", segs=8)
    cyl_w(sc, mesh, cx, cz, gy - 1.2, gy + 0.50, 4.35, "wih_sandstone_pale", segs=8)
    for k in range(3):
        h_u = 4.3 - k * 0.28
        box_w(sc, mesh, cx + 3.4 + k * 0.34, cx + 4.05 + k * 0.34, cz - 1.7, cz + 1.7, gy - 0.5, gy + 0.62 - k * 0.16, "wih_sandstone_trim", skip_bottom=False)
    # octagonal stepped terrace balustrade (8 low curb segments with vermilion posts)
    for i in range(8):
        a0 = math.pi / 8 + i * math.pi / 4
        px, pz = cx + 4.68 * math.cos(a0), cz + 4.68 * math.sin(a0)
        box_w(sc, mesh, px - 0.16, px + 0.16, pz - 0.16, pz + 0.16, gy + 0.42, gy + 1.42, "wih_vermilion_lacquer", skip_bottom=False)
        lathe_smooth_w(sc, mesh, px, pz, [(gy + 1.42, 0.13), (gy + 1.56, 0.21), (gy + 1.72, 0.09)], "wih_dragon_gold", segs=6, cap_top=True)
    # octagonal body walls (warm plaster) + dado
    _mulang_octagon_walls(sc, mesh, cx, cz, gy + 0.72, gy + 4.05, 3.65, "wih_sandstone_pale", "wih_sandstone_trim", n=8, rot=math.pi / 8, plinth_h=0.55, mat_plinth="wih_vermilion_lacquer")
    # 8 vermilion lacquer columns around the perimeter + gilded bracket capitals (dougong hint)
    for i in range(8):
        a0 = math.pi / 8 + i * math.pi / 4
        px, pz = cx + 3.82 * math.cos(a0), cz + 3.82 * math.sin(a0)
        cyl_w(sc, mesh, px, pz, gy + 0.72, gy + 4.05, 0.20, "wih_vermilion_lacquer", segs=8)
        cyl_w(sc, mesh, px, pz, gy + 4.05, gy + 4.26, 0.33, "wih_dragon_gold", segs=8)
    # 8 tall lattice windows: dark glass, jade mullions & vermilion transoms, alternating with 2 doors
    for i in range(8):
        a0 = math.pi / 8 + i * math.pi / 4
        # skip east & south-east faces for doors
        if i in (0, 1):
            # carved vermilion double doors with gilded moon-scroll handles
            dx, dz = cx + 3.68 * math.cos(a0), cz + 3.68 * math.sin(a0)
            tx, tz = -math.sin(a0), math.cos(a0)
            box_w(sc, mesh, dx - abs(tx) * 0.72 - 0.08, dx + abs(tx) * 0.72 + 0.08, dz - abs(tz) * 0.72 - 0.08, dz + abs(tz) * 0.72 + 0.08, gy + 0.72, gy + 3.35, "wih_vermilion_lacquer", skip_bottom=False)
            box_w(sc, mesh, dx - abs(tx) * 0.56, dx + abs(tx) * 0.56, dz - abs(tz) * 0.56 + 0.04, dz + abs(tz) * 0.56 + 0.04, gy + 2.60, gy + 3.15, "wih_chino_paper", skip_bottom=False)
            add_disc_axis_w(sc, mesh, "X" if abs(tx) > 0.5 else "Z", dx - 0.12 if abs(tx) > 0.5 else dx - 0.5,
                            dx + 0.12 if abs(tx) > 0.5 else dx + 0.5, dz if abs(tx) > 0.5 else dz - 0.12,
                            gy + 1.85, 0.11, "wih_dragon_gold", segs=6)
            continue
        wx_, wz_ = cx + 3.72 * math.cos(a0), cz + 3.72 * math.sin(a0)
        # lattice window frame (jade green + vermilion transom)
        box_w(sc, mesh, wx_ - 0.62, wx_ + 0.62, wz_ - 0.62, wz_ + 0.62, gy + 1.15, gy + 3.45, "glass_palace_mat", skip_bottom=False)
        # vertical + horizontal lattice bars
        for kx in (-0.62, 0.0, 0.62):
            box_w(sc, mesh, wx_ + kx - 0.045, wx_ + kx + 0.045, wz_ - 0.66, wz_ + 0.66, gy + 1.15, gy + 3.45, "wih_jade_lacquer", skip_bottom=False)
        for ky in (1.15, 2.30, 3.45):
            box_w(sc, mesh, wx_ - 0.66, wx_ + 0.66, wz_ - 0.66, wz_ + 0.66, gy + ky - 0.05, gy + ky + 0.05, "wih_vermilion_lacquer", skip_bottom=False)
    # Glazed green-jade frieze band under eaves with gilded dragon-scroll medallions
    cyl_w(sc, mesh, cx, cz, gy + 3.95, gy + 4.36, 3.78, "wih_jade_lacquer", segs=8)
    for i in range(8):
        a0 = math.pi / 8 + i * math.pi / 4
        add_disc_axis_w(sc, mesh, "X" if abs(math.cos(a0)) > abs(math.sin(a0)) else "Z",
                        cx + 3.86 * math.cos(a0) - 0.10, cx + 3.86 * math.cos(a0) + 0.10,
                        cz + 3.86 * math.sin(a0), gy + 4.16, 0.26, "wih_dragon_gold", segs=7)
    # Double-tier sweeping Chinese hip roof (broad curved lower skirt + upper pyramidal crown)
    _mulang_roof_base(sc, mesh, cx, cz, gy + 4.36, gy + 4.44, gy + 6.10, 4.35, 4.35, "wih_ochre_roof", hip_axis="pyr")
    # second smaller upper pagoda tier
    cyl_w(sc, mesh, cx, cz, gy + 6.02, gy + 6.72, 2.05, "wih_vermilion_lacquer", segs=8)
    cyl_w(sc, mesh, cx, cz, gy + 6.72, gy + 6.86, 2.30, "wih_jade_lacquer", segs=8)
    _mulang_roof_base(sc, mesh, cx, cz, gy + 6.86, gy + 6.90, gy + 8.28, 2.75, 2.75, "wih_ochre_roof", hip_axis="pyr")
    # gilded eave bell pendants around lower roof corners
    for i in range(8):
        a0 = math.pi / 8 + i * math.pi / 4
        px, pz = cx + 4.55 * math.cos(a0), cz + 4.55 * math.sin(a0)
        lathe_smooth_w(sc, mesh, px, pz, [(gy + 4.12, 0.05), (gy + 3.88, 0.12), (gy + 3.70, 0.04)], "wih_dragon_gold", segs=5, cap_top=False)
    # gilded Chinese name plaque over the main east door + heritage lectern in front
    box_w(sc, mesh, cx + 4.04, cx + 4.14, cz - 0.95, cz + 0.95, gy + 3.40, gy + 3.85, "wih_dark_plaque" if False else "iron_frame_mat", skip_bottom=False)
    box_w(sc, mesh, cx + 4.10, cx + 4.17, cz - 0.82, cz + 0.82, gy + 3.47, gy + 3.78, "wih_dragon_gold", skip_bottom=False)
    # Japanese pagoda lantern on stone base (east of steps)
    lx, lz = cx + 5.6, cz + 2.2
    if not sc.is_asphalt(lx, lz):
        lgy = sc.ground_y(lx, lz)
        box_w(sc, mesh, lx - 0.42, lx + 0.42, lz - 0.42, lz + 0.42, lgy - 0.3, lgy + 0.55, "wih_sandstone_pale", skip_bottom=False)
        cyl_w(sc, mesh, lx, lz, lgy + 0.55, lgy + 1.22, 0.16, "wih_sandstone_trim", segs=6)
        box_w(sc, mesh, lx - 0.28, lx + 0.28, lz - 0.28, lz + 0.28, lgy + 1.22, lgy + 1.55, "WIH_LampGlowDE", skip_bottom=False)
        cone_w(sc, mesh, lx, lz, lgy + 1.55, lgy + 1.98, 0.56, 0.10, "wih_sandstone_rustic", segs=6)
        lathe_smooth_w(sc, mesh, lx, lz, [(lgy + 1.98, 0.08), (lgy + 2.12, 0.13), (lgy + 2.28, 0.03)], "wih_sandstone_trim", segs=6, cap_top=True)
    if not sc.is_asphalt(cx + 5.9, cz - 2.6):
        sgn = sc.mat_bank.make_shop_sign_tex("PAGODE MULANG 1782", bg_rgb=(24, 58, 44), fg_rgb=(244, 222, 160))
        add_heritage_info_board(sc, mesh, cx + 5.9, cz - 2.6, face_dir="E", sign_mat=sgn)
    sc.register_collision_box("pagode_mulang", "building", cx, cz, 9.6, 9.6, 0.0, gy - 1.6, 9.0, footprint_xz=[(cx - 3.8, cz - 3.8), (cx + 3.8, cz - 3.8), (cx + 3.8, cz + 3.8), (cx - 3.8, cz + 3.8)])


def add_bespoke_milchhaeuschen(sc, mesh, cx, cz):
    """Chinoiserie Milchhaeuschen (dairy pavilion) with curved golden-brown pyr roof, veranda, milk-urn recess & gilded finial."""
    gy = sc.ground_y(cx, cz)
    # octagonal stone plinth + two entry steps
    cyl_w(sc, mesh, cx, cz, gy - 1.4, gy + 0.40, 4.3, "wih_sandstone_rustic", segs=8)
    cyl_w(sc, mesh, cx, cz, gy + 0.40, gy + 0.66, 4.0, "wih_sandstone_trim", segs=8)
    box_w(sc, mesh, cx + 3.0, cx + 3.75, cz - 1.25, cz + 1.25, gy - 0.4, gy + 0.52, "wih_sandstone_trim", skip_bottom=False)
    # octagonal plaster body + vermilion corner posts
    _mulang_octagon_walls(sc, mesh, cx, cz, gy + 0.66, gy + 3.15, 2.95, "wih_sandstone_pale", "wih_sandstone_trim", n=8, rot=math.pi / 8, plinth_h=0.45, mat_plinth="wih_vermilion_lacquer")
    for i in range(8):
        a0 = math.pi / 8 + i * math.pi / 4
        px, pz = cx + 3.10 * math.cos(a0), cz + 3.10 * math.sin(a0)
        box_w(sc, mesh, px - 0.13, px + 0.13, pz - 0.13, pz + 0.13, gy + 0.66, gy + 3.15, "wih_vermilion_lacquer", skip_bottom=False)
    # 8 casement lattice windows (4 faces with glass, alternate faces with cream chinoiserie panels)
    for i in range(8):
        a0 = math.pi / 8 + i * math.pi / 4
        px, pz = cx + 2.86 * math.cos(a0), cz + 2.86 * math.sin(a0)
        if i == 0:
            # painted double door
            box_w(sc, mesh, px - 0.08, px + 0.08, pz - 0.62, pz + 0.62, gy + 0.66, gy + 2.68, "wih_jade_lacquer", skip_bottom=False)
            box_w(sc, mesh, px + 0.06, px + 0.11, pz - 0.50, pz + 0.50, gy + 1.70, gy + 2.45, "wih_chino_paper", skip_bottom=False)
            continue
        if i % 2 == 0:
            box_w(sc, mesh, px - 0.50, px + 0.50, pz - 0.50, pz + 0.50, gy + 1.45, gy + 2.62, "glass_palace_mat", skip_bottom=False)
            box_w(sc, mesh, px - 0.53, px + 0.53, pz - 0.03, pz + 0.03, gy + 1.45, gy + 2.62, "wih_jade_lacquer", skip_bottom=False)
            box_w(sc, mesh, px - 0.53, px + 0.53, pz - 0.53, pz + 0.53, gy + 2.03, gy + 2.09, "wih_vermilion_lacquer", skip_bottom=False)
        else:
            # painted chinoiserie mural panel
            box_w(sc, mesh, px - 0.44, px + 0.44, pz - 0.44, pz + 0.44, gy + 1.35, gy + 2.78, "wih_chino_paper", skip_bottom=False)
            box_w(sc, mesh, px - 0.50, px + 0.50, pz - 0.50, pz + 0.50, gy + 1.27, gy + 1.37, "wih_jade_lacquer", skip_bottom=False)
            box_w(sc, mesh, px - 0.50, px + 0.50, pz - 0.50, pz + 0.50, gy + 2.76, gy + 2.86, "wih_vermilion_lacquer", skip_bottom=False)
    # jade frieze band + broad golden-brown pyramidal hip roof with dragon corners & tall gilded finial
    cyl_w(sc, mesh, cx, cz, gy + 3.08, gy + 3.44, 3.22, "wih_jade_lacquer", segs=8)
    _mulang_roof_base(sc, mesh, cx, cz, gy + 3.44, gy + 3.50, gy + 6.20, 3.95, 3.95, "wih_ochre_roof", hip_axis="pyr")
    lathe_smooth_w(sc, mesh, cx, cz, [(gy + 6.70, 0.16), (gy + 6.95, 0.26), (gy + 7.22, 0.11), (gy + 7.48, 0.03)], "wih_dragon_gold", segs=7, cap_top=True)
    # gilded milk-can emblem over the door + heritage board
    box_w(sc, mesh, cx + 3.12, cx + 3.20, cz - 0.42, cz + 0.42, gy + 2.95, gy + 3.30, "wih_dragon_gold", skip_bottom=False)
    sgn = sc.mat_bank.make_shop_sign_tex("MILCHHAEUSCHEN 1782", bg_rgb=(26, 60, 46), fg_rgb=(244, 222, 160))
    if not sc.is_asphalt(cx + 4.6, cz + 2.1):
        add_heritage_info_board(sc, mesh, cx + 4.6, cz + 2.1, face_dir="E", sign_mat=sgn)
    sc.register_collision_box("milchhaeuschen", "building", cx, cz, 7.6, 7.6, 0.0, gy - 1.4, 7.5, footprint_xz=[(cx - 3.0, cz - 3.0), (cx + 3.0, cz - 3.0), (cx + 3.0, cz + 3.0), (cx - 3.0, cz + 3.0)])


def _bespoke_chino_facade(sc, mesh, cx, cz, half_x, half_z, y0, y1, n_bays_x=3, n_bays_z=2, wall_mat="wih_sandstone_pale", door_side="E"):
    """Adds classical/chinoiserie facade articulation: plinth, string course, pilasters, framed glazed sash windows, central door & eaves brackets."""
    # proud plinth, string course & cornice fascia on all 4 faces
    box_w(sc, mesh, cx - half_x - 0.12, cx + half_x + 0.12, cz - half_z - 0.12, cz + half_z + 0.12, y0 - 1.6, y0 + 0.55, "wih_sandstone_rustic", skip_bottom=False)
    box_w(sc, mesh, cx - half_x - 0.06, cx + half_x + 0.06, cz - half_z - 0.06, cz + half_z + 0.06, y0 + 2.95, y0 + 3.16, "wih_sandstone_trim", skip_bottom=False)
    box_w(sc, mesh, cx - half_x - 0.22, cx + half_x + 0.22, cz - half_z - 0.22, cz + half_z + 0.22, y1 - 0.30, y1 + 0.12, "wih_sandstone_trim", skip_bottom=False)
    # eave bracket brackets (dougong / classical modillions) on all 4 faces
    for fx in [cx - half_x + 0.4 + i * ((2 * half_x - 0.8) / 6.0) for i in range(7)]:
        for sgn in (-1, 1):
            zz = cz + sgn * (half_z + 0.14)
            box_w(sc, mesh, fx - 0.09, fx + 0.09, zz - 0.14, zz + 0.14, y1 - 0.42, y1 - 0.02, "wih_vermilion_lacquer" if (int(fx * 7) % 2 == 0) else "wih_jade_lacquer", skip_bottom=False)
    for fz in [cz - half_z + 0.4 + i * ((2 * half_z - 0.8) / 4.0) for i in range(5)]:
        for sgn in (-1, 1):
            xx = cx + sgn * (half_x + 0.14)
            box_w(sc, mesh, xx - 0.14, xx + 0.14, fz - 0.09, fz + 0.09, y1 - 0.42, y1 - 0.02, "wih_vermilion_lacquer" if (int(fz * 7) % 2 == 0) else "wih_jade_lacquer", skip_bottom=False)
    # windows on long (X) faces
    span_z = (2 * half_z - 1.6) / float(n_bays_z)
    for sgn in (-1, 1):
        wx_face = cx + sgn * (half_x + 0.02)
        for ib in range(n_bays_z):
            wz_c = cz - half_z + 0.8 + span_z * (ib + 0.5)
            # stone surround
            box_w(sc, mesh, wx_face - 0.10, wx_face + 0.10, wz_c - 0.72, wz_c + 0.72, y0 + 1.05, y0 + 3.02, "wih_sandstone_trim", skip_bottom=False)
            box_w(sc, mesh, wx_face + (0.06 if sgn > 0 else -0.14), wx_face + (0.14 if sgn > 0 else -0.06), wz_c - 0.55, wz_c + 0.55, y0 + 1.25, y0 + 2.80, "glass_palace_mat", skip_bottom=False)
            # mullion cross
            box_w(sc, mesh, wx_face + (0.10 if sgn > 0 else -0.18), wx_face + (0.18 if sgn > 0 else -0.10), wz_c - 0.03, wz_c + 0.03, y0 + 1.25, y0 + 2.80, "WhiteFrameDE", skip_bottom=False)
            box_w(sc, mesh, wx_face + (0.10 if sgn > 0 else -0.18), wx_face + (0.18 if sgn > 0 else -0.10), wz_c - 0.55, wz_c + 0.55, y0 + 1.98, y0 + 2.06, "WhiteFrameDE", skip_bottom=False)
            # little pedimented hood + sill
            box_w(sc, mesh, wx_face - 0.16, wx_face + 0.24, wz_c - 0.80, wz_c + 0.80, y0 + 3.02, y0 + 3.18, "wih_vermilion_lacquer" if sgn > 0 else "wih_jade_lacquer", skip_bottom=False)
            box_w(sc, mesh, wx_face - 0.14, wx_face + 0.24, wz_c - 0.78, wz_c + 0.78, y0 + 0.94, y0 + 1.06, "wih_sandstone_trim", skip_bottom=False)
    # windows on short (Z) faces, door centered on door_side ("N","S","E","W" — in these buildings we treat "E" as +X, "N" as -Z)
    span_x = (2 * half_x - 1.8) / float(n_bays_x)
    for sgn in (-1, 1):
        wz_face = cz + sgn * (half_z + 0.02)
        is_door = (door_side == ("N" if sgn < 0 else "S"))
        for ib in range(n_bays_x):
            wx_c = cx - half_x + 0.9 + span_x * (ib + 0.5)
            if is_door and ib == n_bays_x // 2:
                # classical paneled entrance door with fanlight & frame
                box_w(sc, mesh, wx_c - 1.02, wx_c + 1.02, wz_face - 0.12, wz_face + 0.12, y0 + 0.50, y0 + 3.22, "wih_sandstone_trim", skip_bottom=False)
                box_w(sc, mesh, wx_c - 0.82, wx_c + 0.82, wz_face + sgn * 0.02 - 0.06, wz_face + sgn * 0.02 + 0.06, y0 + 0.55, y0 + 2.75, "wih_vermilion_lacquer" if sgn < 0 else "wih_jade_lacquer", skip_bottom=False)
                box_w(sc, mesh, wx_c - 0.66, wx_c + 0.66, wz_face + sgn * 0.04 - 0.07, wz_face + sgn * 0.04 + 0.07, y0 + 2.85, y0 + 3.14, "glass_palace_mat", skip_bottom=False)
                # two step threshold
                box_w(sc, mesh, wx_c - 1.15, wx_c + 1.15, wz_face + sgn * 0.10 - 0.38, wz_face + sgn * 0.10 + 0.38, y0 - 0.3, y0 + 0.46, "wih_sandstone_trim", skip_bottom=False)
                continue
            box_w(sc, mesh, wx_c - 0.74, wx_c + 0.74, wz_face - 0.10, wz_face + 0.10, y0 + 1.05, y0 + 3.02, "wih_sandstone_trim", skip_bottom=False)
            box_w(sc, mesh, wx_c - 0.57, wx_c + 0.57, wz_face + (0.06 if sgn > 0 else -0.14), wz_face + (0.14 if sgn > 0 else -0.06), y0 + 1.25, y0 + 2.80, "glass_palace_mat", skip_bottom=False)
            box_w(sc, mesh, wx_c - 0.03, wx_c + 0.03, wz_face + (0.10 if sgn > 0 else -0.18), wz_face + (0.18 if sgn > 0 else -0.10), y0 + 1.25, y0 + 2.80, "WhiteFrameDE", skip_bottom=False)
            box_w(sc, mesh, wx_c - 0.57, wx_c + 0.57, wz_face + (0.10 if sgn > 0 else -0.18), wz_face + (0.18 if sgn > 0 else -0.10), y0 + 1.98, y0 + 2.06, "WhiteFrameDE", skip_bottom=False)
            box_w(sc, mesh, wx_c - 0.82, wx_c + 0.82, wz_face - 0.16, wz_face + 0.24, y0 + 3.02, y0 + 3.18, "wih_vermilion_lacquer" if sgn < 0 else "wih_jade_lacquer", skip_bottom=False)
            box_w(sc, mesh, wx_c - 0.80, wx_c + 0.80, wz_face - 0.14, wz_face + 0.24, y0 + 0.94, y0 + 1.06, "wih_sandstone_trim", skip_bottom=False)
    # corner pilasters in vermilion & dressing
    for sx_ in (-1, 1):
        for sz_ in (-1, 1):
            px, pz = cx + sx_ * (half_x - 0.12), cz + sz_ * (half_z - 0.12)
            box_w(sc, mesh, px - 0.20, px + 0.20, pz - 0.20, pz + 0.20, y0 + 0.55, y1 - 0.10, "wih_sandstone_pale", skip_bottom=False)


def _bespoke_roof_ridge_chimneys(sc, mesh, cx, cz, y_ridge, half_x, half_z, ridge_axis="x", n_chim=2):
    # gilded ridge cresting rod
    if ridge_axis == "x":
        rod_between_w(sc, mesh, (cx - half_x, y_ridge, cz), (cx + half_x, y_ridge, cz), 0.085, 0.085, "wih_sandstone_trim", segs=5, cap_end=True, cap_start=True)
        for i in range(n_chim):
            fx = cx + (-0.55 + 1.1 * i / max(1, n_chim - 1)) * half_x if n_chim > 1 else cx
            box_w(sc, mesh, fx - 0.36, fx + 0.36, cz - 0.36, cz + 0.36, y_ridge - 0.50, y_ridge + 1.15, "wih_sandstone_pale", skip_bottom=False)
            box_w(sc, mesh, fx - 0.44, fx + 0.44, cz - 0.44, cz + 0.44, y_ridge + 1.15, y_ridge + 1.32, "wih_sandstone_trim", skip_bottom=False)
    else:
        rod_between_w(sc, mesh, (cx, y_ridge, cz - half_z), (cx, y_ridge, cz + half_z), 0.085, 0.085, "wih_sandstone_trim", segs=5, cap_end=True, cap_start=True)


def add_bespoke_mulang_house(sc, b, idx, kind="house"):
    """Replace stock Mulang LoD2 box with a bespoke-modeled chinoiserie / historic village house.

    Works in the oriented rectangle frame of the building (u along long axis, v along short axis)
    so every wall, window, half-timbered gable, door and roof slope tracks arbitrary OSM rotation.
    """
    mesh = sc.mesh
    corners, m = kbk.oriented_rect_from_poly(b["polygon_world"])
    corners = kbk.shrink_rect_clear_of_asphalt(sc, corners, gt_bbox_cache, margin_m=0.8)
    if corners is None:
        return None
    # Cycle 16: strict interior asphalt probe — shrink toward centroid until every interior sample is clear of GM_ASPHALT
    def _rect_clear(cs):
        if not cs:
            return False
        cx0 = sum(q[0] for q in cs) / len(cs); cz0 = sum(q[1] for q in cs) / len(cs)
        ux0, uz0 = cs[1][0] - cs[0][0], cs[1][1] - cs[0][1]; L0 = math.hypot(ux0, uz0); ux0, uz0 = ux0 / L0, uz0 / L0
        vx0, vz0 = cs[3][0] - cs[0][0], cs[3][1] - cs[0][1]; L1 = math.hypot(vx0, vz0); vx0, vz0 = vx0 / L1, vz0 / L1
        for iu in range(7):
            for iv in range(5):
                u = (iu / 6.0) * L0; v = (iv / 4.0) * L1
                px = cs[0][0] + u * ux0 + v * vx0
                pz = cs[0][1] + u * uz0 + v * vz0
                if sc.is_asphalt(px, pz):
                    return False
        return True
    for _scale in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.76, 0.72, 0.68, 0.64):
        if _rect_clear(corners):
            break
        mx0 = sum(q[0] for q in corners) / 4.0; mz0 = sum(q[1] for q in corners) / 4.0
        corners = [(mx0 + (q[0] - mx0) * 0.96, mz0 + (q[1] - mz0) * 0.96) for q in corners]
    # Recompute oriented metrics on the shrunk safe corners so the collider is strictly asphalt-free
    _, m = kbk.oriented_rect_from_poly(corners)
    # oriented frame: origin at corners[0], u along 0->1 (long edge), v along 0->3 (short edge)
    O0 = corners[0]
    ux, uz = corners[1][0] - O0[0], corners[1][1] - O0[1]
    Lu = math.hypot(ux, uz); ux, uz = ux / Lu, uz / Lu
    vx, vz = corners[3][0] - O0[0], corners[3][1] - O0[1]
    Lv = math.hypot(vx, vz); vx, vz = vx / Lv, vz / Lv
    cx = O0[0] + 0.5 * Lu * ux + 0.5 * Lv * vx
    cz = O0[1] + 0.5 * Lu * uz + 0.5 * Lv * vz
    # Mapkit collision-box yaw convention is world-XZ (X East, Z South): atan2(uz, ux) (= m["yaw_rad"])
    yaw_deg = math.degrees(math.atan2(uz, ux))
    # collider half extents strictly inside shrunk corners (pull in 0.15 m margin)
    col_Lu = max(2.0, Lu - 0.30)
    col_Lv = max(2.0, Lv - 0.30)
    h = float(b.get("height_m") or 6.5)
    gy_lo = min(sc.ground_y(x, z) for x, z in corners)
    gy_c = sc.ground_y(cx, cz)
    sk = gy_lo - 1.8

    def P(u, v, y):
        return (O0[0] + u * ux + v * vx, y, O0[1] + u * uz + v * vz)

    def quad_w(p0, p1, p2, p3, mat, nrm=None, force_up=False):
        lp = [sc.to_local(*q) for q in (p0, p1, p2, p3)]
        if nrm is not None:
            ln = (float(nrm[0]), -float(nrm[2]), float(nrm[1]))
            quad_out_l(mesh, lp[0], lp[1], lp[2], lp[3], mat, ln)
        else:
            mesh.add_quad_auto_uv(lp[0], lp[1], lp[2], lp[3], mat, force_up=force_up)

    def obox(u0, u1, v0, v1, y0, y1, mat, skip_bottom=True):
        """Oriented box: faces emitted with correct outward normals in the (u,v) frame."""
        if u1 <= u0 or v1 <= v0 or y1 <= y0:
            return
        a = P(u0, v0, y0); b_ = P(u1, v0, y0); c = P(u1, v1, y0); d = P(u0, v1, y0)
        A = P(u0, v0, y1); B = P(u1, v0, y1); C = P(u1, v1, y1); D = P(u0, v1, y1)
        # local normals: u axis in local is (ux, uz), v axis is (vx, vz)
        n_u_pos = (ux, 0.0, uz); n_u_neg = (-ux, 0.0, -uz)
        n_v_pos = (vx, 0.0, vz); n_v_neg = (-vx, 0.0, -vz)
        quad_w(b_, c, C, B, mat, n_u_pos)      # u = u1 face
        quad_w(d, a, A, D, mat, n_u_neg)       # u = u0 face
        quad_w(c, d, D, C, mat, n_v_pos)       # v = v1 face
        quad_w(a, b_, B, A, mat, n_v_neg)      # v = v0 face
        quad_w(A, B, C, D, mat, (0.0, 0.0, 1.0))  # top
        if not skip_bottom:
            quad_w(a, d, c, b_, mat, (0.0, 0.0, -1.0))

    def tri_w(p0, p1, p2, mat, nrm=None):
        lp = [sc.to_local(*q) for q in (p0, p1, p2)]
        if nrm is not None:
            ln = (float(nrm[0]), -float(nrm[2]), float(nrm[1]))
            tri_out_l(mesh, lp[0], lp[1], lp[2], mat, ln)
        else:
            mesh.add_tri_world(lp[0], lp[1], lp[2], mat)

    def roof_gable(u_ov=0.45, v_ov=0.45, eave_y=5.0, ridge_y=7.5, mat="roof_clay_de", ridge_trim="wih_sandstone_trim"):
        """Gable roof, ridge along u (long axis), with overhangs & gable triangles."""
        n_v_neg = (-vx, 0.0, -vz); n_v_pos = (vx, 0.0, vz)
        n_u_neg = (-ux, 0.0, -uz); n_u_pos = (ux, 0.0, uz)
        e0 = P(-u_ov, -v_ov, eave_y - 0.06); e1 = P(Lu + u_ov, -v_ov, eave_y - 0.06)
        e2 = P(Lu + u_ov, Lv + v_ov, eave_y - 0.06); e3 = P(-u_ov, Lv + v_ov, eave_y - 0.06)
        r0 = P(0, Lv * 0.5, ridge_y); r1 = P(Lu, Lv * 0.5, ridge_y)
        quad_w(e0, e1, r1, r0, mat, n_v_neg)
        quad_w(e3, r0, r1, e2, mat, n_v_pos)
        # gable triangles at u=0 and u=Lu
        g00 = P(0, 0, eave_y); g01 = P(0, Lv, eave_y); g10 = P(Lu, 0, eave_y); g11 = P(Lu, Lv, eave_y)
        tri_w(g00, g01, r0, "wih_sandstone_pale", n_u_neg)
        tri_w(g10, r1, g11, "wih_sandstone_pale", n_u_pos)
        # ridge beam + eave fascia
        rod_between_w(sc, mesh, r0, r1, 0.10, 0.10, ridge_trim, segs=5, cap_end=True, cap_start=True)
        return (r0, r1, eave_y, ridge_y)

    def roof_hip(u_ov=0.65, v_ov=0.65, eave_y=5.0, ridge_y=7.5, mat="roof_slate_de", gilded_hips=False, finial=False):
        """Hip roof with ridge along u; optional chinoiserie upturned corners & gilded hips."""
        e0 = P(-u_ov, -v_ov, eave_y - 0.06); e1 = P(Lu + u_ov, -v_ov, eave_y - 0.06)
        e2 = P(Lu + u_ov, Lv + v_ov, eave_y - 0.06); e3 = P(-u_ov, Lv + v_ov, eave_y - 0.06)
        r_hx = max(0.4, (Lu - Lv) * 0.5 * 0.55)
        r0 = P(Lu * 0.5 - r_hx, Lv * 0.5, ridge_y); r1 = P(Lu * 0.5 + r_hx, Lv * 0.5, ridge_y)
        n_v_neg = (-vx, 0.0, -vz); n_v_pos = (vx, 0.0, vz)
        n_u_neg = (-ux, 0.0, -uz); n_u_pos = (ux, 0.0, uz)
        quad_w(e0, e1, r1, r0, mat, n_v_neg)
        quad_w(e3, r0, r1, e2, mat, n_v_pos)
        tri_w(e0, r0, e3, mat, n_u_neg)
        tri_w(e1, e2, r1, mat, n_u_pos)
        trim_mat = "wih_dragon_gold" if gilded_hips else "wih_sandstone_trim"
        rod_between_w(sc, mesh, r0, r1, 0.085, 0.085, trim_mat, segs=5, cap_end=True, cap_start=True)
        for (p_end, p_ridge, sx_, sz_) in ((e0, r0, -1, -1), (e1, r1, 1, -1), (e2, r1, 1, 1), (e3, r0, -1, 1)):
            rod_between_w(sc, mesh, (p_end[0], p_end[1] + 0.06, p_end[2]), (p_ridge[0], p_ridge[1] + 0.06, p_ridge[2]),
                          0.085, 0.055, trim_mat, segs=5, cap_end=True, cap_start=False)
            if gilded_hips:
                rod_between_w(sc, mesh, p_end, (p_end[0] + (sx_ * ux + sz_ * vx) * 0.55, p_end[1] + 0.40, p_end[2] + (sx_ * uz + sz_ * vz) * 0.55),
                              0.07, 0.022, "wih_dragon_gold", segs=4, cap_end=True)
        if finial:
            lathe_smooth_w(sc, mesh, cx, cz, [(ridge_y - 0.08, 0.22), (ridge_y + 0.26, 0.32), (ridge_y + 0.56, 0.13), (ridge_y + 0.84, 0.035)],
                           "wih_dragon_gold", segs=7, cap_top=True)
        return (r0, r1, eave_y, ridge_y)

    def window_panel(face, u_or_v, y_bot, y_top, w_w=1.0, glass_mat="glass_palace_mat", frame_mat="WhiteFrameDE",
                     surround_mat="wih_sandstone_trim", hood_mat="wih_vermilion_lacquer", shutters=None, door=False, doors_mat="wih_vermilion_lacquer"):
        """Emit a framed sash window or panelled door on face 'v0' (v=0), 'v1' (v=Lv), 'u0' (u=0), 'u1' (u=Lu)."""
        if face in ("v0", "v1"):
            vv = 0.0 if face == "v0" else Lv
            sgn = -1 if face == "v0" else 1
            ctr = u_or_v
            hw = w_w * 0.5
            def fb(u0, u1, v0, v1, y0, y1, mat):
                if sgn < 0:
                    obox(u0, u1, max(-0.02, v0), v1, y0, y1, mat)
                else:
                    obox(u0, u1, v0, min(Lv + 0.02, v1), y0, y1, mat)
            # surround proud into wall: emit thin box straddling wall plane
            d_in, d_out = (0.10, 0.14) if sgn > 0 else (-0.14, -0.10)
            if not door:
                obox(ctr - hw - 0.14, ctr + hw + 0.14, vv + d_in, vv + d_out, y_bot - 0.16, y_top + 0.24, surround_mat)
                obox(ctr - hw, ctr + hw, vv + d_out * 0.8, vv + d_out * 1.20, y_bot, y_top, glass_mat)
                obox(ctr - 0.035, ctr + 0.035, vv + d_out * 1.05, vv + d_out * 1.30, y_bot, y_top, frame_mat)
                obox(ctr - hw, ctr + hw, vv + d_out * 1.05, vv + d_out * 1.30, (y_bot + y_top) * 0.5 - 0.04, (y_bot + y_top) * 0.5 + 0.04, frame_mat)
                obox(ctr - hw - 0.24, ctr + hw + 0.24, vv + d_out * 0.9, vv + d_out * 1.9, y_top + 0.20, y_top + 0.38, hood_mat)
                obox(ctr - hw - 0.22, ctr + hw + 0.22, vv + d_out * 0.9, vv + d_out * 1.8, y_bot - 0.26, y_bot - 0.14, surround_mat)
                if shutters:
                    for off in (-1, 1):
                        s_c = ctr + off * (hw + 0.34)
                        obox(s_c - 0.21, s_c + 0.21, vv + d_out * 0.6, vv + d_out * 1.5, y_bot, y_top, shutters)
                        for fy in (0.28, 0.72):
                            yy = y_bot + (y_top - y_bot) * fy
                            obox(s_c - 0.24, s_c + 0.24, vv + d_out * 0.7, vv + d_out * 1.6, yy - 0.05, yy + 0.05, "wih_dragon_gold")
            else:
                obox(ctr - 1.05, ctr + 1.05, vv + d_in, vv + d_out * 1.5, y_bot - 0.62, y_top + 0.34, surround_mat)
                obox(ctr - 0.84, ctr + 0.84, vv + d_out * 0.9, vv + d_out * 1.7, y_bot, y_top - 0.42, doors_mat)
                obox(ctr - 0.68, ctr + 0.68, vv + d_out * 1.2, vv + d_out * 1.55, y_top - 0.36, y_top - 0.04, glass_mat)
                # gilded pull handles
                for hx_ in (ctr - 0.16, ctr + 0.16):
                    obox(hx_ - 0.05, hx_ + 0.05, vv + d_out * 1.6, vv + d_out * 2.0, y_bot + 0.95, y_bot + 1.40, "wih_dragon_gold")
                # door step
                obox(ctr - 1.18, ctr + 1.18, vv + (d_out * 1.5 if sgn > 0 else -0.55), vv + (0.55 if sgn > 0 else d_out * 1.5), y_bot - 0.80, y_bot - 0.30, "wih_sandstone_trim")
        else:
            uu = 0.0 if face == "u0" else Lu
            sgn = -1 if face == "u0" else 1
            ctr = u_or_v
            hw = w_w * 0.5
            d_in, d_out = (0.10, 0.14) if sgn > 0 else (-0.14, -0.10)
            if not door:
                obox(uu + d_in, uu + d_out, ctr - hw - 0.14, ctr + hw + 0.14, y_bot - 0.16, y_top + 0.24, surround_mat)
                obox(uu + d_out * 0.8, uu + d_out * 1.20, ctr - hw, ctr + hw, y_bot, y_top, glass_mat)
                obox(uu + d_out * 1.05, uu + d_out * 1.30, ctr - 0.035, ctr + 0.035, y_bot, y_top, frame_mat)
                obox(uu + d_out * 1.05, uu + d_out * 1.30, ctr - hw, ctr + hw, (y_bot + y_top) * 0.5 - 0.04, (y_bot + y_top) * 0.5 + 0.04, frame_mat)
                obox(uu + d_out * 0.9, uu + d_out * 1.9, ctr - hw - 0.24, ctr + hw + 0.24, y_top + 0.20, y_top + 0.38, hood_mat)
                obox(uu + d_out * 0.9, uu + d_out * 1.8, ctr - hw - 0.22, ctr + hw + 0.22, y_bot - 0.26, y_bot - 0.14, surround_mat)
            else:
                obox(uu + d_in, uu + d_out * 1.5, ctr - 1.05, ctr + 1.05, y_bot - 0.62, y_top + 0.34, surround_mat)
                obox(uu + d_out * 0.9, uu + d_out * 1.7, ctr - 0.84, ctr + 0.84, y_bot, y_top - 0.42, doors_mat)

    # ---------------- SWAN GAZEBO (Schwanenhaeuschen) ----------------
    if kind == "schwanen":
        gy_s = sc.ground_y(cx, cz)
        cyl_w(sc, mesh, cx, cz, gy_s - 2.4, gy_s + 0.45, 3.3, "wih_sandstone_rustic", segs=8)
        cyl_w(sc, mesh, cx, cz, gy_s + 0.45, gy_s + 0.88, 3.55, "wih_sandstone_trim", segs=8)
        cyl_w(sc, mesh, cx, cz, gy_s + 0.88, gy_s + 1.15, 2.95, "wih_sandstone_pale", segs=8)
        for i in range(8):
            a0 = math.pi / 8 + i * math.pi / 4
            px, pz = cx + 2.75 * math.cos(a0), cz + 2.75 * math.sin(a0)
            fluted_shaft_w(sc, mesh, px, pz, gy_s + 1.15, gy_s + 4.05, 0.25, 0.22, "wih_sandstone_trim", segs=8, flute_depth=0.08)
            cone_w(sc, mesh, px, pz, gy_s + 4.05, gy_s + 4.38, 0.22, 0.36, "wih_sandstone_trim", segs=8)
        cyl_w(sc, mesh, cx, cz, gy_s + 4.38, gy_s + 4.78, 3.25, "wih_sandstone_pale", segs=8)
        cyl_w(sc, mesh, cx, cz, gy_s + 4.78, gy_s + 5.10, 3.42, "wih_sandstone_trim", segs=8)
        cone_w(sc, mesh, cx, cz, gy_s + 5.10, gy_s + 6.85, 3.35, 0.24, "cupola_verdigris_mat", segs=12)
        cyl_w(sc, mesh, cx, cz, gy_s + 6.85, gy_s + 7.55, 0.13, "wih_relief_gold", segs=8)
        sc.register_collision_box("schwanenhaeuschen", "building", cx, cz, 5.6, 5.6, 0.0, gy_s - 2.4, 7.6,
                                  footprint_xz=[(cx - 3.1, cz - 3.1), (cx + 3.1, cz - 3.1), (cx + 3.1, cz + 3.1), (cx - 3.1, cz + 3.1)])
        return True

    # ---------------- LONG HISTORIC BARN: Ehemaliger Kuhstall / Ehemaliger Schafstall ----------------
    if kind in ("kuhstall", "schafstall"):
        is_schaf = (kind == "schafstall")
        y0 = gy_c
        wall_top = y0 + (6.0 if is_schaf else 5.4)
        ridge_y = y0 + (10.2 if is_schaf else 7.9)
        # stone plinth + plaster/stone walls
        obox(0.0, Lu, 0.0, Lv, sk, y0 + 1.45, "stone_wall_de" if is_schaf else "wih_sandstone_rustic")
        obox(0.0, Lu, 0.0, Lv, y0 + 1.45, wall_top - 0.38, "wih_sandstone_pale")
        obox(-0.10, Lu + 0.10, -0.10, Lv + 0.10, wall_top - 0.38, wall_top, "wih_sandstone_trim")
        # corbelled eave band
        obox(-0.25, Lu + 0.25, -0.25, Lv + 0.25, wall_top, wall_top + 0.22, "wih_sandstone_trim")
        # roof
        r0, r1, eave_y, ridge_y = roof_gable(u_ov=0.50, v_ov=0.52, eave_y=wall_top + 0.22, ridge_y=ridge_y,
                                             mat="roof_clay_de", ridge_trim="wih_sandstone_trim" if not is_schaf else "wih_shutter_brown_mat")
        # chimneys
        for fu in (0.24, 0.76):
            cc = P(Lu * fu, Lv * 0.5, 0.0)[0::2]
            obox(Lu * fu - 0.38, Lu * fu + 0.38, Lv * 0.5 - 0.38, Lv * 0.5 + 0.38, ridge_y - 0.5, ridge_y + 1.15, "wih_sandstone_pale")
            obox(Lu * fu - 0.46, Lu * fu + 0.46, Lv * 0.5 - 0.46, Lv * 0.5 + 0.46, ridge_y + 1.15, ridge_y + 1.34, "wih_sandstone_trim")
        # dormers on both roof slips (for schafstall + kuhstall)
        n_dorm = 3 if is_schaf else 2
        for i in range(n_dorm):
            fu = (i + 0.5) / n_dorm
            for v_side in (0, 1):
                vv = -0.45 if v_side == 0 else Lv + 0.45
                dor_y = wall_top + (ridge_y - wall_top) * 0.48
                obox(Lu * fu - 0.72, Lu * fu + 0.72, vv - 0.55, vv + 0.55, dor_y - 0.65, dor_y + 0.55, "wih_sandstone_pale")
                # little pitched dormer hood
                d_eave = dor_y + 0.55
                p0 = P(Lu * fu - 0.86, vv - 0.70 if v_side == 0 else vv + 0.70, d_eave)
                p1 = P(Lu * fu + 0.86, vv - 0.70 if v_side == 0 else vv + 0.70, d_eave)
                p2 = P(Lu * fu + 0.86, vv, d_eave + 0.55)
                p3 = P(Lu * fu - 0.86, vv, d_eave + 0.55)
                quad_w(p0, p1, p2, p3, "roof_clay_de")
                # dormer glass
                g_v = vv - 0.58 if v_side == 0 else vv + 0.58
                obox(Lu * fu - 0.42, Lu * fu + 0.42, g_v - 0.03, g_v + 0.03, dor_y - 0.30, dor_y + 0.34, "glass_palace_mat")
        # facade bays: timber/stone-framed barn doors + windows on both long sides
        n_bays = 5 if is_schaf else 4
        for v_face in ("v0", "v1"):
            for ib in range(n_bays):
                uf = (ib + 0.5) / n_bays
                if ib == n_bays // 2:
                    # big double barn door with lintel, classically framed
                    if is_schaf:
                        window_panel(v_face, Lu * uf, y0 + 0.25, y0 + 3.55, w_w=2.7, door=True, doors_mat="wih_shutter_brown_mat", surround_mat="wih_sandstone_trim", glass_mat="glass_palace_mat")
                    else:
                        window_panel(v_face, Lu * uf, y0 + 0.25, y0 + 3.65, w_w=2.6, door=True, doors_mat="wih_ochre_deep" if v_face == "v0" else "wih_shutter_brown_mat", surround_mat="wih_sandstone_trim", glass_mat="glass_palace_mat")
                else:
                    window_panel(v_face, Lu * uf, y0 + 1.75, y0 + 3.55, w_w=1.45 if is_schaf else 1.35,
                                 glass_mat="glass_palace_mat", frame_mat="WhiteFrameDE", surround_mat="wih_sandstone_trim",
                                 hood_mat="brick_red_de" if is_schaf else "wih_sandstone_trim")
                    # upper hayloft hatch
                    window_panel(v_face, Lu * uf, y0 + 4.15 if not is_schaf else y0 + 4.45, y0 + 5.0 if not is_schaf else y0 + 5.45, w_w=0.85,
                                 glass_mat="glass_palace_mat", frame_mat="wih_shutter_brown_mat", surround_mat="wih_shutter_brown_mat", hood_mat="wih_shutter_brown_mat")
        # gable end: oculus / half-timbering
        for u_face in ("u0", "u1"):
            window_panel(u_face, Lv * 0.5, y0 + 1.2, y0 + 3.3, w_w=1.3, glass_mat="glass_palace_mat", surround_mat="wih_sandstone_trim", hood_mat="wih_sandstone_trim")
            for yy in (wall_top + 0.5, wall_top + 1.7):
                obox(0.05 if u_face == "u0" else -0.05, 0.14 if u_face == "u0" else -0.14, 0.5, Lv - 0.5, yy, yy + 0.16, "wih_shutter_brown_mat")
        # eaves brackets under gable overhang
        for ib in range(8):
            uu = (ib + 0.5) * Lu / 8.0
            for v_s in (0.0, Lv):
                obox(uu - 0.09, uu + 0.09, v_s - 0.16, v_s + 0.16, wall_top - 0.55, wall_top + 0.05, "wih_shutter_brown_mat")
        # heritage boards with proper names
        sign_txt = "EHEM. SCHAFSTALL" if is_schaf else "EHEM. KUHSTALL"
        sgn = sc.mat_bank.make_shop_sign_tex(sign_txt, bg_rgb=(40, 46, 34), fg_rgb=(244, 228, 182))
        out_u = (Lu * 0.5) + (Lu * 0.5 + 3.0) * 0.9
        bx_s, bz_s = P(min(Lu - 1.2, Lu * 0.5 + 3.4), Lv * 0.5 + (Lv * 0.5 + 2.1), 0.0)[0::2]
        if not sc.is_asphalt(bx_s, bz_s):
            add_heritage_info_board(sc, mesh, bx_s, bz_s, face_dir="E", sign_mat=sgn)
        sc.register_collision_box(f"bespoke_{kind}_{idx}", "building", cx, cz, col_Lu, col_Lv, yaw_deg, sk, ridge_y - y0, footprint_xz=None)
        return True

    # ---------------- CHINOISERIE / HOSTELLERIE HOUSES ----------------
    is_bagatelle = (kind == "bagatelle")
    is_kueche = (kind == "kueche")
    is_m6 = (kind == "mulang6")
    is_saal = (kind == "saalwaechter")
    floors = 2 if is_bagatelle else 1
    fh = 3.15 if is_bagatelle else 2.95
    y0 = gy_c
    wall_top = y0 + floors * fh + 1.05
    eave_y = wall_top + 0.36
    # body shell
    obox(0.0, Lu, 0.0, Lv, sk, y0 + 0.92, "wih_sandstone_rustic", skip_bottom=False)
    obox(0.0, Lu, 0.0, Lv, y0 + 0.92, wall_top - 0.25, "wih_sandstone_pale")
    # string course between floors for 2-storey bagatelle
    if is_bagatelle:
        obox(-0.06, Lu + 0.06, -0.06, Lv + 0.06, y0 + fh + 0.90, y0 + fh + 1.10, "wih_sandstone_trim")
    # cornice & eave band
    obox(-0.16, Lu + 0.16, -0.16, Lv + 0.16, wall_top - 0.25, wall_top + 0.08, "wih_sandstone_trim")
    obox(-0.30, Lu + 0.30, -0.30, Lv + 0.30, wall_top + 0.08, eave_y, "wih_sandstone_trim")
    # roof: hip or gable with chinoiserie gilded hips
    if is_m6:
        r0, r1, ee, ridge_y = roof_hip(u_ov=0.55, v_ov=0.55, eave_y=eave_y, ridge_y=eave_y + 2.55, mat="roof_slate_de", gilded_hips=False, finial=False)
        # central dormer on north slope + sign
        obox(Lu * 0.5 - 0.85, Lu * 0.5 + 0.85, -0.45, 0.55, eave_y + 0.55, eave_y + 1.75, "wih_sandstone_pale")
        obox(Lu * 0.5 - 0.58, Lu * 0.5 + 0.58, -0.52, -0.45, eave_y + 0.85, eave_y + 1.50, "glass_palace_mat")
        p0 = P(Lu * 0.5 - 1.0, -0.72, eave_y + 1.76); p1 = P(Lu * 0.5 + 1.0, -0.72, eave_y + 1.76)
        p2 = P(Lu * 0.5 + 1.0, 0.55, eave_y + 2.26); p3 = P(Lu * 0.5 - 1.0, 0.55, eave_y + 2.26)
        quad_w(p0, p1, p2, p3, "roof_slate_de")
    else:
        r0, r1, ee, ridge_y = roof_hip(u_ov=0.68, v_ov=0.68, eave_y=eave_y, ridge_y=eave_y + (3.0 if is_bagatelle else 2.8),
                                        mat="roof_clay_de" if (is_bagatelle or is_saal) else "wih_ochre_roof",
                                        gilded_hips=(is_kueche or is_bagatelle), finial=(is_kueche or is_bagatelle))
    # chimneys
    for fu in (0.26, 0.74):
        obox(Lu * fu - 0.36, Lu * fu + 0.36, Lv * 0.5 - 0.36, Lv * 0.5 + 0.36, ridge_y - 0.55, ridge_y + 1.05, "wih_sandstone_pale")
        obox(Lu * fu - 0.44, Lu * fu + 0.44, Lv * 0.5 - 0.44, Lv * 0.5 + 0.44, ridge_y + 1.05, ridge_y + 1.24, "wih_sandstone_trim")
    # eave brackets (chinoiserie dougong hint) all around
    for ib in range(7):
        uu = 0.35 + ib * (Lu - 0.70) / 6.0
        for vv, mat_b in ((0.0, "wih_vermilion_lacquer"), (Lv, "wih_jade_lacquer")):
            obox(uu - 0.10, uu + 0.10, vv - 0.16, vv + 0.16, wall_top - 0.55, wall_top + 0.05, mat_b)
    for ib in range(4):
        vv = 0.35 + ib * (Lv - 0.70) / 3.0
        for uu, mat_b in ((0.0, "wih_jade_lacquer"), (Lu, "wih_vermilion_lacquer")):
            obox(uu - 0.16, uu + 0.16, vv - 0.10, vv + 0.10, wall_top - 0.55, wall_top + 0.05, mat_b)
    # facades: doors & windows (with shutters, colored hoods, mullions)
    n_long = 3 if Lu > 10.0 else 2
    for v_face in ("v0", "v1"):
        for fl in range(floors):
            yb = y0 + 1.70 + fl * fh
            yt = yb + 1.78
            for ib in range(n_long):
                uf = (ib + 0.5) * Lu / n_long
                if fl == 0 and ib == n_long // 2:
                    door_mat = "wih_vermilion_lacquer" if v_face == "v0" else "wih_jade_lacquer"
                    window_panel(v_face, uf, y0 + 0.58, y0 + 3.02, w_w=1.6, glass_mat="glass_palace_mat", door=True, doors_mat=door_mat, surround_mat="wih_sandstone_trim")
                    # entrance lamp pair for bagatelle / kueche
                    if is_bagatelle or is_kueche:
                        for off in (-1.25, 1.25):
                            lvv = -0.35 if v_face == "v0" else Lv + 0.35
                            obox(uf + off - 0.12, uf + off + 0.12, lvv - 0.12, lvv + 0.12, y0 + 2.55, y0 + 2.95, "WIH_LampGlowDE")
                            obox(uf + off - 0.16, uf + off + 0.16, lvv - 0.16, lvv + 0.16, y0 + 2.95, y0 + 3.06, "iron_frame_mat")
                else:
                    if is_saal:
                        sh = "wih_shutter_sage_mat" if fl == 0 else "wih_shutter_brown_mat"
                    elif is_kueche:
                        sh = "wih_jade_lacquer"
                    elif is_bagatelle:
                        sh = "wih_shutter_sage_mat" if fl == 0 else "wih_vermilion_lacquer"
                    else:
                        sh = "wih_vermilion_lacquer"
                    hood = "wih_jade_lacquer" if (is_kueche and ib % 2 == 0) else "wih_vermilion_lacquer"
                    window_panel(v_face, uf, yb, yt, w_w=1.05 if not is_bagatelle else 1.0,
                                 glass_mat="glass_palace_mat", frame_mat="WhiteFrameDEV" if False else "WhiteFrameDE",
                                 surround_mat="wih_sandstone_trim", hood_mat=hood, shutters=(sh if (fl == 0 or is_bagatelle) else None))
    # short-end windows
    for u_face in ("u0", "u1"):
        for fl in range(floors):
            yb = y0 + 1.70 + fl * fh
            hood = "wih_jade_lacquer" if is_kueche else "wih_vermilion_lacquer"
            window_panel(u_face, Lv * 0.5, yb, yb + 1.78, w_w=1.0, glass_mat="glass_palace_mat", surround_mat="wih_sandstone_trim", hood_mat=hood)
            if is_bagatelle and fl == 0:
                # side French door with tiny iron balcony
                window_panel(u_face, Lv * 0.5, y0 + 0.58, y0 + 3.02, w_w=1.5, glass_mat="glass_palace_mat", door=True, doors_mat="wih_vermilion_lacquer")
                for kbx in range(6):
                    vv = 0.5 + kbx * (Lv - 1.0) / 5.0
                    obox(-0.55 if u_face == "u0" else Lu, 0.0 if u_face == "u0" else Lu + 0.55, vv - 0.035, vv + 0.035, y0 + 0.58, y0 + 1.72, "iron_filigree_mat")
                obox(-0.55 if u_face == "u0" else Lu, 0.0 if u_face == "u0" else Lu + 0.55, 0.5, Lv - 0.5, y0 + 1.66, y0 + 1.76, "wih_sandstone_trim")
    # corner pilasters (quoin-like) & roof signage
    for uu in (0.0, Lu):
        for vv in (0.0, Lv):
            obox(uu - 0.10, uu + 0.10, vv - 0.10, vv + 0.10, y0 + 0.92, wall_top - 0.25, "wih_sandstone_trim")
    if is_m6 or is_bagatelle or is_kueche or is_saal:
        txt = {"mulang6": "MULANG NO.6", "bagatelle": "BAGATELLE MULANG", "kueche": "HOFKUECHE MULANG", "saalwaechter": "SAALWAECHTER"}[kind]
        sgn = sc.mat_bank.make_shop_sign_tex(txt, bg_rgb=(28, 54, 42), fg_rgb=(246, 228, 178))
        bx_s, bz_s = P(min(Lu - 1.0, Lu * 0.5 + 1.5), -1.6 if not is_m6 else -1.6, 0.0)[0::2]
        bx_s2 = cx + (Lu * 0.5 + 3.2)
        if not sc.is_asphalt(cx + 3.0, cz + 3.2):
            add_heritage_info_board(sc, mesh, cx + 3.0, cz + 3.2, face_dir="E", sign_mat=sgn)
    # front-door yews / stone tubs at the entrance axis
    for off in (-1.15, 1.15):
        gx, gz = P(min(Lu - 0.8, Lu * 0.5 + off), -0.85, 0.0)[0::2]
        if not sc.is_asphalt(gx, gz):
            add_yew_cone(sc, mesh, gx, gz, sc.ground_y(gx, gz), height=1.9, radius=0.45, tub=True)
    sc.register_collision_box(f"bespoke_{kind}_{idx}", "building", cx, cz, col_Lu, col_Lv, yaw_deg, sk, ridge_y - y0, footprint_xz=None)
    return True

def build_mulang_block(gt, blds, name, anchor_xz, hedge_pts, trees, placed_trees, radius=185.0):
    sc = MapScene(name=name, tiles=gt["sector"]["tiles"], anchor_xz=anchor_xz, radius=radius)
    register_unesco_materials(sc)
    if name == "ks022_north_mulang_2":
        # Cycle 6/9/16: keep this densest hillside block <= 3.17 MiB by capping its PBR texture cache at 384px
        for _spec in sc.mat_bank._tex_specs.values():
            if _spec.get("max_dim", 512) > 384:
                _spec["max_dim"] = 384
    # Cycle 7: Mulang facade/roof micro-variation using the existing PBR palette only (0 extra textures)
    _wall_cycle = ("plaster_cream_de", "plaster_warm_de", "plaster_grey_de", "brick_red_de", "plaster_cream_de", "plaster_warm_de")
    _roof_cycle = ("roof_clay_de", "roof_slate_de", "roof_clay_de", "roof_clay_de", "roof_slate_de")
    global gt_bbox_cache
    gt_bbox_cache = gt["bbox"]
    _seen_poly = set()
    # Cycle 16: named historic structures get bespoke-modeled chinoiserie geometry instead of stock boxes
    _bespoke_kind = {
        "Building_DEHE06180000ta00": "pagode",
        "Building_DEHE06180000ta04": "milch",
        "Building_DEHE06180000ta0y": "bagatelle",
        "Building_DEHE06180000ta03": "kueche",
        "Building_DEHE06180000t9Wj": "mulang6",
        "Building_DEHE06180000t9W2": "schwanen",
        "Building_DEHE06180000t9W6": "schafstall",
        "Building_DEHE06180000ta0l": "saalwaechter",
        "Building_DEHE06180000t9Zz": "skip_dup",
    }
    for idx, b in enumerate(blds):
        if b["id"] in ("Building_DEHE06180000ug4s",):
            continue
        # Cycle 16: drop duplicate LoD2 polygons (same retained footprint) to kill overlapping stock boxes
        pkey = tuple(sorted((round(x, 1), round(z, 1)) for x, z in b["polygon_world"]))
        if pkey in _seen_poly:
            continue
        _seen_poly.add(pkey)
        kind = _bespoke_kind.get(b["id"])
        if kind == "skip_dup":
            continue
        if kind == "pagode":
            add_bespoke_pagode(sc, sc.mesh, b["cx"], b["cz"])
            continue
        if kind == "milch":
            add_bespoke_milchhaeuschen(sc, sc.mesh, b["cx"], b["cz"])
            continue
        if kind:
            try:
                add_bespoke_mulang_house(sc, b, idx, kind=kind)
            except Exception as _e:
                print("[KS-022] bespoke house failed", b["id"], kind, _e)
                kbk.add_lod2_building(sc, b, gt["bbox"], idx=idx)
            continue
        hsh = (int(abs(b["cx"]) * 13 + abs(b["cz"]) * 7) + idx) % 6
        bcol = (b.get("building_colour") or "").lower()
        tris0 = sc.mesh.triangle_count()
        if not bcol:
            bh = kbk.add_lod2_building(sc, b, gt["bbox"], idx=idx, wall_mat=_wall_cycle[hsh],
                                       roof_mat=_roof_cycle[(hsh + idx) % len(_roof_cycle)])
        else:
            bh = kbk.add_lod2_building(sc, b, gt["bbox"], idx=idx)
        # Cycle 9: timber louvered shutters on compact-window Mulang houses (sparse, deterministic)
        if bh is not None and tris0 >= 8000 and idx % 2 == 0:
            add_mulang_shutters(sc, bh, idx)
    if hedge_pts:
        sc.add_hedge(hedge_pts, height=1.40, width=1.0, style="beech_hedge", seed=31 + len(blds))
    for tx, tz, sp, sc_t in trees:
        add_mixed_native_tree(sc, tx, tz, sp, sc_t, placed_trees, min_sep=8.2)
    return sc


def _bld_weight(b):
    xs = [p[0] for p in b["polygon_world"]]
    zs = [p[1] for p in b["polygon_world"]]
    return (max(xs) - min(xs) + max(zs) - min(zs)) * max(b["height_m"] or 8.0, 8.0)


def main():
    load_cover_water_cells()
    gt = kbk.load_sector_gt(SECTOR_ID)
    os.makedirs(os.path.join(ASSETS_DIR, "landmarks"), exist_ok=True)

    # Partition all remaining LoD2 buildings
    east_blds = [
        b for b in gt["buildings"]
        if b["cx"] >= 1020.0 and -7010.0 <= b["cz"] <= -6630.0
        and b["name"] not in ("Ballhaus", "Jussow-Tempel", "Halle des Sokrates", "Musikpavillon", "Schloss Wilhelmshoehe")
    ]
    east_ids = {b["id"] for b in east_blds}
    rem_blds = [
        b for b in gt["buildings"]
        if b["id"] not in east_ids
        and b["name"] not in ("Schloss Wilhelmshoehe", "Ballhaus", "Jussow-Tempel", "Halle des Sokrates", "Musikpavillon")
        and b["id"] not in ("way/1523642243", "way/1523642244")
        and b["id"] not in ("Building_DEHE06180000ug4s",)
    ]
    rem_blds.sort(key=_bld_weight, reverse=True)
    bins = [[[], 0.0] for _ in range(4)]
    for b in rem_blds:
        bins.sort(key=lambda t: t[1])
        bins[0][0].append(b)
        bins[0][1] += _bld_weight(b)
    g_1, g_2, g_3, g_4 = [sorted(bs, key=lambda b: (b["cx"], b["cz"])) for bs, _ in bins]
    print(f"[KS-022] Partition: east={len(east_blds)} mulang_1={len(g_1)} mulang_2={len(g_2)} mulang_3={len(g_3)} mulang_4={len(g_4)}")

    placed_trees = []
    # Seed placed_trees with all other-sector trees inside/near bbox to guarantee >= 6.2m spacing
    try:
        import json
        lm_now = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        for b in lm_now.get("buildings", []) or []:
            if b.get("sectorId") == SECTOR_ID:
                continue
            bid_l = str(b.get("id", "")).lower()
            glb_l = os.path.basename(str(b.get("glb") or "")).lower()
            if "_tree_" in bid_l or "tree_" in glb_l:
                tx, tz = float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0)
                if 560.0 <= tx <= 1390.0 and -7140.0 <= tz <= -6360.0:
                    placed_trees.append((tx, tz))
    except Exception:
        pass

    avoid_rects = []
    park_path_pts = []

    sc_schloss = build_schloss_hero(gt, placed_trees, avoid_rects)
    sc_green = build_greenhouse_hotel(gt, placed_trees, avoid_rects, park_path_pts)
    sc_south = build_south_ballhaus_bergpark(gt, placed_trees, avoid_rects, park_path_pts)

    # --- Lush mixed native Bergpark forest scatter (all species >= 11 m tall native GLBs) ---
    species_cycle = ["linden", "oak", "conifer", "birch", "linden", "oak", "conifer"]
    branch_boxes = [
        (min(p[0] for p in b["polygon_world"]) - 2.0, max(p[0] for p in b["polygon_world"]) + 2.0,
         min(p[1] for p in b["polygon_world"]) - 2.0, max(p[1] for p in b["polygon_world"]) + 2.0)
        for b in gt["buildings"]
    ]

    def near_path(tx, tz, dist=3.0):
        for poly in park_path_pts:
            for ii in range(len(poly) - 1):
                ax, az = poly[ii]
                bx, bz = poly[ii + 1]
                dx, dz = bx - ax, bz - az
                L2 = dx * dx + dz * dz
                if L2 < 1e-6:
                    continue
                tpar = max(0.0, min(1.0, ((tx - ax) * dx + (tz - az) * dz) / L2))
                px, pz = ax + dx * tpar, az + dz * tpar
                if math.hypot(tx - px, tz - pz) < dist:
                    return True
        return False

    def in_vista_corridor(tx, tz):
        # Keep the Schlossteich -> east portico reflection vista corridors completely clear of wild trees
        P = (1040.5, -6933.0)
        for (Cx, Cz, lat_lim) in ((1230.5, -6751.0, 8.2), (1277.0, -6763.0, 9.2)):
            dx, dz = P[0] - Cx, P[1] - Cz
            L = math.hypot(dx, dz)
            ux, uz = dx / L, dz / L
            nx, nz = -uz, ux
            vx, vz = tx - Cx, tz - Cz
            tt = (vx * ux + vz * uz) / L
            lat = vx * nx + vz * nz
            if 0.42 < tt < 0.995 and abs(lat) < lat_lim:
                return True
        # Cycle 5: dry shoreline wedge directly in front of the overlook & lakeside cameras
        for (Cx, Cz, fx, fz, rx, rz, f_min, f_max, lat_lim) in (
            (1230.5, -6751.0, -0.72176, -0.69214, 0.69214, -0.72176, 4.0, 46.0, 17.0),
            (1277.0, -6763.0, -0.81474, -0.58557, 0.58557, -0.81474, 3.0, 95.0, 11.0),
        ):
            vx, vz = tx - Cx, tz - Cz
            fwd = vx * fx + vz * fz
            lat = vx * rx + vz * rz
            if f_min < fwd < f_max and abs(lat) < lat_lim:
                return True
        return False

    def safe_tree_spot(tx, tz, exclude_palace=True):
        if tx < 615.0 or tx > 1340.0 or tz < -7095.0 or tz > -6408.0:
            return False
        if sc_south.is_asphalt(tx, tz):
            return False
        if is_water_near(tx, tz, 4.2):
            return False
        if in_vista_corridor(tx, tz):
            return False
        for (x0, x1, z0, z1) in avoid_rects:
            if x0 <= tx <= x1 and z0 <= tz <= z1:
                return False
        # Avoid 3 park temples
        if math.hypot(tx - 696.0, tz + 6998.5) < 12.0:
            return False
        if math.hypot(tx - 837.3, tz + 6989.1) < 11.0:
            return False
        if math.hypot(tx - 782.8, tz + 6842.6) < 11.0:
            return False
        if near_path(tx, tz, 3.2):
            return False
        for (x0, x1, z0, z1) in branch_boxes:
            if x0 <= tx <= x1 and z0 <= tz <= z1:
                return False
        return True

    new_park_trees = 0
    # Zone A: South-West Bergpark flank (x 635..940, z -7100..-6710)
    ci = 0
    for gz in range(-7096, -6715, 17):
        for gx in range(638, 941, 17):
            tx = gx + ((int(gx * 7 + gz * 13) % 9) - 4) * 1.3
            tz = gz + ((int(gx * 11 + gz * 5) % 9) - 4) * 1.3
            if not safe_tree_spot(tx, tz):
                continue
            sp = species_cycle[ci % len(species_cycle)]
            ci += 1
            sc_t = 1.08 + ((ci * 7) % 5) * 0.06
            if add_mixed_native_tree(sc_south, tx, tz, sp, sc_t, placed_trees, min_sep=9.2):
                new_park_trees += 1

    # Zone B: South-Central & East flank (x 1048..1235, z -7100..-6720)
    for gz in range(-7094, -6725, 16):
        for gx in range(1050, 1236, 16):
            tx = gx + ((int(gx * 9 + gz * 7) % 9) - 4) * 1.2
            tz = gz + ((int(gx * 5 + gz * 11) % 9) - 4) * 1.2
            if not safe_tree_spot(tx, tz):
                continue
            if sc_green.is_asphalt(tx, tz):
                continue
            sp = species_cycle[ci % len(species_cycle)]
            ci += 1
            sc_t = 1.05 + ((ci * 5) % 6) * 0.055
            if add_mixed_native_tree(sc_green, tx, tz, sp, sc_t, placed_trees, min_sep=9.2):
                new_park_trees += 1
    # Also place a few extra park trees on south edge z -6840..-6710, x 640..940
    for gz in range(-6820, -6715, 18):
        for gx in range(642, 938, 19):
            tx = gx + ((int(gx * 3 + gz * 17) % 7) - 3) * 1.4
            tz = gz + ((int(gx * 13 + gz * 3) % 7) - 3) * 1.4
            if not safe_tree_spot(tx, tz):
                continue
            sp = species_cycle[ci % len(species_cycle)]
            ci += 1
            if add_mixed_native_tree(sc_south, tx, tz, sp, 1.08 + ((ci * 3) % 4) * 0.06, placed_trees, min_sep=9.2):
                new_park_trees += 1

    # Cycle 3: Dry-land perimeter framing trees around Schlossteich & Ballhaus approach (all strictly above COVER_WATER)
    for tx, tz, sp, sc_t in [
        (1095.0, -6878.0, "oak", 1.22), (1112.0, -6874.0, "linden", 1.15), (1135.0, -6879.0, "birch", 1.12),
        (1255.0, -6874.0, "linden", 1.20), (1275.0, -6868.0, "oak", 1.22), (1298.0, -6875.0, "linden", 1.16),
        (1318.0, -6822.0, "oak", 1.24), (1328.0, -6812.0, "linden", 1.18), (1320.0, -6835.0, "conifer", 1.22),
        (1288.0, -6724.0, "linden", 1.20), (1265.0, -6720.0, "oak", 1.22), (1240.0, -6722.0, "linden", 1.18),
        (1215.0, -6720.0, "birch", 1.16), (1188.0, -6722.0, "linden", 1.20), (1160.0, -6726.0, "oak", 1.20),
        (1135.0, -6732.0, "linden", 1.18), (1112.0, -6742.0, "oak", 1.22), (1082.0, -6845.0, "linden", 1.18),
        (1076.0, -6825.0, "oak", 1.20), (1072.0, -6805.0, "conifer", 1.22),
        (962.0, -7038.0, "linden", 1.18), (950.0, -7048.0, "oak", 1.24), (934.0, -7035.0, "linden", 1.16),
        (972.0, -7072.0, "oak", 1.20), (958.0, -7078.0, "conifer", 1.24), (912.0, -6920.0, "linden", 1.16),
    ]:
        if safe_tree_spot(tx, tz) and not sc_green.is_asphalt(tx, tz):
            if add_mixed_native_tree(sc_green, tx, tz, sp, sc_t, placed_trees, min_sep=8.2):
                new_park_trees += 1

    # Mulang blocks with mixed species trees
    sc_m1 = build_mulang_block(
        gt, g_1, "ks022_north_mulang_1", (1060.0, -6520.0),
        None,
        [(892, -6558, "linden", 1.0), (940, -6552, "oak", 1.05), (1026, -6468, "linden", 0.95),
         (1110, -6548, "linden", 1.0), (1142, -6605, "oak", 1.05), (1205, -6600, "linden", 1.0),
         (1288, -6515, "oak", 1.05), (1310, -6472, "linden", 1.0), (902, -6585, "conifer", 1.15),
         (1076, -6552, "oak", 1.05)],
        placed_trees,
    )
    sc_m2 = build_mulang_block(
        gt, g_2, "ks022_north_mulang_2", (1135.0, -6490.0),
        [(920, -6560), (960, -6565), (1000, -6578)],
        [(978, -6482, "linden", 1.0), (1085, -6520, "linden", 1.0), (1128, -6567, "oak", 1.05),
         (1245, -6575, "conifer", 1.15), (1125, -6488, "linden", 0.98), (1172, -6448, "oak", 1.0),
         (1223, -6627, "linden", 0.98), (1275, -6625, "oak", 1.05), (932, -6528, "birch", 1.05),
         (1186, -6552, "conifer", 1.12)],
        placed_trees,
    )
    sc_m3 = build_mulang_block(
        gt, g_3, "ks022_north_mulang_3", (1205.0, -6555.0),
        None,
        [(880, -6510, "conifer", 1.10), (1010, -6542, "linden", 1.0), (1138, -6662, "linden", 1.0),
         (1195, -6672, "oak", 1.10), (1255, -6682, "linden", 1.0), (1295, -6672, "linden", 1.05),
         (1315, -6618, "conifer", 1.15), (1330, -6645, "linden", 1.0), (962, -6668, "oak", 1.08),
         (1160, -6628, "birch", 1.05)],
        placed_trees,
    )
    sc_m4 = build_mulang_block(
        gt, g_4, "ks022_north_mulang_4", (1255.0, -6440.0),
        None,
        [(1045, -6445, "linden", 1.0), (1160, -6440, "oak", 1.0), (1240, -6435, "linden", 0.95),
         (1320, -6432, "linden", 1.0), (900, -6442, "conifer", 1.10), (960, -6438, "oak", 1.05),
         (1210, -6472, "conifer", 1.12), (1285, -6439, "birch", 1.04)],
        placed_trees,
    )

    # Count native trees registered
    tree_total = (len(sc_schloss.tree_instances) + len(sc_green.tree_instances) + len(sc_south.tree_instances)
                  + len(sc_m1.tree_instances) + len(sc_m2.tree_instances) + len(sc_m3.tree_instances) + len(sc_m4.tree_instances))
    print(f"[KS-022] Native trees in scenes: {tree_total} (new park trees added: {new_park_trees})")

    specs = [
        (
            "ks022_schloss_hero", "KS-022 Schloss Wilhelmshoehe UNESCO Hero Palace",
            sc_schloss,
            [
                {"minX": 940.0, "maxX": 1040.0, "minZ": -7025.0, "maxZ": -6845.0},
                {"minX": 1225.0, "maxX": 1239.5, "minZ": -6755.5, "maxZ": -6744.5},
            ],
            3.45,
        ),
        (
            "ks022_greenhouse_hotel", "KS-022 Grosses Gewaechshaus & Schlosshotel Terrace",
            sc_green,
            [
                {"minX": 1040.0, "maxX": 1110.0, "minZ": -6935.0, "maxZ": -6865.0},
                {"minX": 1020.0, "maxX": 1350.0, "minZ": -7010.0, "maxZ": -6630.0},
            ],
            3.45,
        ),
        (
            "ks022_south_ballhaus_bergpark", "KS-022 Ballhaus & South-West Bergpark Monuments",
            sc_south,
            [
                {"minX": 650.0, "maxX": 940.0, "minZ": -7100.0, "maxZ": -6700.0},
                {"minX": 940.0, "maxX": 1040.0, "minZ": -7100.0, "maxZ": -7025.0},
            ],
            3.45,
        ),
        (
            "ks022_north_mulang_1", "KS-022 Mulang District 1",
            sc_m1,
            [{"minX": 600.0, "maxX": 1350.0, "minZ": -6700.0, "maxZ": -6600.0}],
            3.45,
        ),
        (
            "ks022_north_mulang_2", "KS-022 Mulang District 2",
            sc_m2,
            [{"minX": 600.0, "maxX": 1350.0, "minZ": -6600.0, "maxZ": -6480.0}],
            3.45,
        ),
        (
            "ks022_north_mulang_3", "KS-022 Mulang District 3",
            sc_m3,
            [{"minX": 600.0, "maxX": 1120.0, "minZ": -6480.0, "maxZ": -6400.0}],
            3.45,
        ),
        (
            "ks022_north_mulang_4", "KS-022 Mulang District 4",
            sc_m4,
            [{"minX": 1120.0, "maxX": 1350.0, "minZ": -6480.0, "maxZ": -6400.0}],
            3.45,
        ),
    ]

    scene_specs = []
    for eid, ename, sc, masks, max_mib in specs:
        glb_path = os.path.join(ASSETS_DIR, "landmarks", f"{eid}.glb")
        manifest_path = os.path.join(SDIR, "exports", f"{eid}_manifest.json")
        os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
        ok, rep = sc.build_and_verify(
            glb_path,
            max_mib=max_mib,
            out_manifest_json=manifest_path,
            raise_on_fail=False,
        )
        print(f"[KS-022] Built {eid}: ok={ok} size={rep.get('size_mib', 0):.2f} MiB tris={rep.get('tris', '?')} errs={str(rep.get('errors', []))[:160]}")
        if not ok:
            print("  REPORT:", rep)
        scene_specs.append({
            "scene": sc,
            "id": eid,
            "name": ename,
            "glb": glb_path,
            "report": rep,
            "extra_masks": masks,
        })

    reg = kbk.register_sector_scenes(
        SECTOR_ID,
        scene_specs,
        supersedes=gt["sector"]["existing_landmark_ids"],
    )
    print(f"[KS-022] Registered entries: {reg}")
    # Cycle 4: attach sanctioned engine `clearTrees` suppression boxes so stock FSB ambient tile trees
    # never wall off the Schlossteich overlook / reflection vista, Ballhaus east approach, or west allée.
    try:
        with open(ksh.LANDMARKS_JSON, "r", encoding="utf-8") as f:
            lm_data = json.load(f)
        ks_entries = [e for e in lm_data.get("buildings", []) if e.get("sectorId") == SECTOR_ID]
        clear_map = {
            "ks022_schloss_hero": [
                {"minX": 1225.0, "maxX": 1239.5, "minZ": -6756.0, "maxZ": -6744.5},   # Schlossteich overlook terrace
                {"minX": 1226.5, "maxX": 1235.0, "minZ": -6746.5, "maxZ": -6704.0},   # overlook spur path
                {"minX": 1208.0, "maxX": 1227.0, "minZ": -6759.0, "maxZ": -6739.0},   # Cycle 5: clear ambient trunks off overlook wide-vista foreground
                {"minX": 1268.0, "maxX": 1284.5, "minZ": -6772.5, "maxZ": -6758.0},   # Cycle 5: clear ambient trees off lakeside promontory notch
                {"minX": 1056.0, "maxX": 1122.0, "minZ": -6908.0, "maxZ": -6852.0},   # lake->palace reflection vista land corridor
                {"minX": 1072.0, "maxX": 1080.0, "minZ": -6896.0, "maxZ": -6888.0},   # foreground obstruction notch
            ],
            "ks022_greenhouse_hotel": [
                {"minX": 1050.0, "maxX": 1125.0, "minZ": -6908.0, "maxZ": -6850.0},   # stock tile trees along lake corridor
            ],
            "ks022_south_ballhaus_bergpark": [
                {"minX": 1000.0, "maxX": 1013.0, "minZ": -7096.0, "maxZ": -7064.0},   # Ballhaus east ceremonial steps & forecourt
                {"minX": 1018.0, "maxX": 1046.0, "minZ": -6672.0, "maxZ": -6636.0},   # Cycle 13: clear ambient stock trunks along upstream brook channel banks
            ],
        }
        for e in ks_entries:
            eid = str(e.get("id", ""))
            if eid in clear_map:
                e["clearTrees"] = clear_map[eid]
        res2 = ksh.register_sector_entries(SECTOR_ID, ks_entries, supersedes=[])
        print("[KS-022] clearTrees patched:", {k: len(v) for k, v in clear_map.items()},
              "total=", res2.get("total_buildings"), "sacred_tha=", res2.get("sacred_tha_intact"), flush=True)
    except Exception as e:
        print("[KS-022] clearTrees patch failed:", e, flush=True)


if __name__ == "__main__":
    main()
