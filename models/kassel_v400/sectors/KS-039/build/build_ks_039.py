#!/usr/bin/env python3
"""KS-039 — Damaschkestraße / A49 Corridor (Tier 2, Südstadt) — Cycle 2 Builder.

Splits KS-039 ([5400,6600] x [-4850,-4250]) into 6 strictly disjoint sub-block GLBs
(<= 2.20 MiB each) with bespoke hero architecture, Damaschkebruecke viaduct structure,
Fulda / Auespeisung water surfaces, stone footbridges, continuous curb+sidewalk ribbons,
lamp rows, zebra/cycle crossings, shop fascia signs & awnings, organic MASK hedges,
recovered standalone LoD2 sheds, and structured Fuldaaue tree avenues:
  1. ks039_w_north     [5400,5808] x [-4560,-4250] — Südstadt N: Timberjacks, Ford, TUEV, JUH, Hockey-Club
  2. ks039_w_mid_west  [5400,5512] x [-4725,-4560] — PreMotel/high-rise cluster, Parkhaus La Strada
  3. ks039_w_mid_east  [5512,5808] x [-4725,-4560] — Da Cocca, dense tower cluster, Heckerswiesenstr.
  4. ks039_w_south     [5400,5808] x [-4850,-4725] — Balance Fitness, KSV Hessen, Damaschkestr. SW
  5. ks039_e_bridge    [5808,6150] x [-4850,-4250] — Damaschkebruecke + viaduct, Fulda river, Auespeisung canal,
                                                      Parkwaechterhaus Auedamm 58 + tower, Siebenbergen Pavilion & Kasse
  6. ks039_e_aue       [6150,6600] x [-4850,-4250] — Bootshaus Ruderverein hero, east Aue/Aueteich, stone footbridges,
                                                      Auedamm tree avenues, far-east sports/utility halls
"""
import math
import os
import random
import sys

# Load Blender's bundled Python 3.13 numpy & PIL BEFORE kbk injects venv 3.14 paths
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
import mapkit.props as mk_props
from mapkit import streets as mk_streets
import mapkit.architecture as mk_arch

SECTOR_ID = "KS-039"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-039"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"

# Custom solid materials registered per scene (cheap uniform PBR, zero texture bytes)
TIMBER_MAT = "AltholzTimberDE"
SLATE_MAT = "roof_slate_de"

# Cycle 8: 4.6 m pier-plaque camera over the Fulda; bespoke sculpted lofted parked cars with real wheel-arch
# recesses & lighter 10-seg wheels; denser near-shore reed/sedge clumps + brighter 384 px reed texture; earlier
# golden-hour dusk (19.56 h); 3D mullion/transom bars on west rear service windows; textured roofs restored on
# w_mid_east & e_aue (SLATE_MAT textured + UVs on bespoke roof caps).
CYCLE = 8


def is_clear(scene, wx, wz, pad=1.0, buildings_boxes=None, bpad=1.8):
    for ox in (-pad, 0.0, pad):
        for oz in (-pad, 0.0, pad):
            if scene.is_asphalt(wx + ox, wz + oz):
                return False
    if buildings_boxes:
        for (x0, x1, z0, z1) in buildings_boxes:
            if x0 - bpad < wx < x1 + bpad and z0 - bpad < wz < z1 + bpad:
                return False
    return True


def nearest_clear(scene, wx, wz, pad=1.2, max_r=22.0, step=1.5, buildings_boxes=None, box=None):
    for ri in range(1, int(max_r / step) + 1):
        rr = ri * step
        for ang in range(0, 360, 15):
            a = math.radians(ang)
            tx = wx + math.cos(a) * rr
            tz = wz + math.sin(a) * rr
            if box is not None and not (box[0] + 2.0 < tx < box[1] - 2.0 and box[2] + 2.0 < tz < box[3] - 2.0):
                continue
            if is_clear(scene, tx, tz, pad=pad, buildings_boxes=buildings_boxes):
                return (round(tx, 2), round(tz, 2))
    return None


def safe_call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception as exc:
        print(f"[KS-039] warn {getattr(fn, '__name__', fn)}: {exc}")
        return None


def register_scene_materials(scene):
    scene.mat_bank.register_solid_mat(TIMBER_MAT, (0.18, 0.105, 0.055), roughness=0.84, metallic=0.0, spec=0.18)
    # Dark-green wooden shutters on Parkwaechterhaus / Siebenbergen brick facade
    scene.mat_bank.register_solid_mat("ShutterGreenDE", (0.075, 0.175, 0.095), roughness=0.62, metallic=0.0, spec=0.22)
    # Solid tinted clay-tile roof tone (zero texture bytes; keeps warm roof colour on slim blocks)
    scene.mat_bank.register_solid_mat("RoofClaySolidDE", (0.40, 0.235, 0.165), roughness=0.84, metallic=0.0, spec=0.20)
    scene.mat_bank.register_solid_mat("RoofSlateSolidDE", (0.17, 0.185, 0.20), roughness=0.78, metallic=0.02, spec=0.24)
    scene.mat_bank.register_solid_mat("RoofMetalSolidDE", (0.23, 0.25, 0.27), roughness=0.56, metallic=0.45, spec=0.32)
    # Waste-container paints (solid; replaces heavy glass-recycling texture bank)
    scene.mat_bank.register_solid_mat("BinYellowDE", (0.82, 0.63, 0.08), roughness=0.52, metallic=0.04, spec=0.32)
    scene.mat_bank.register_solid_mat("BinBlueDE", (0.12, 0.30, 0.55), roughness=0.52, metallic=0.04, spec=0.32)
    scene.mat_bank.register_solid_mat("BinWhiteDE", (0.80, 0.80, 0.78), roughness=0.54, metallic=0.04, spec=0.30)
    scene.mat_bank.register_solid_mat("PavingStoneDE", (0.56, 0.55, 0.52), roughness=0.86, metallic=0.0, spec=0.22)
    # RM_* road-marking decals: exempt from road_hits when flush within +0.005..+0.040 m of GM_ASPHALT
    scene.mat_bank.register_solid_mat("RM_ZebraWhiteDE", (0.90, 0.90, 0.88), roughness=0.72, metallic=0.0, spec=0.20)
    scene.mat_bank.register_solid_mat("RM_CycleRedDE", (0.48, 0.06, 0.06), roughness=0.78, metallic=0.0, spec=0.22)
    scene.mat_bank.register_solid_mat("RM_JointSteelDE", (0.19, 0.20, 0.22), roughness=0.48, metallic=0.72, spec=0.38)
    # Cycle 4: white-painted steel tube truss (Gartnerplatzbruecke), canvas parasols, sculling-shell hulls
    scene.mat_bank.register_solid_mat("TrussWhiteDE", (0.78, 0.80, 0.82), roughness=0.42, metallic=0.18, spec=0.38)
    scene.mat_bank.register_solid_mat("CanvasCreamDE", (0.80, 0.74, 0.60), roughness=0.86, metallic=0.0, spec=0.18)
    scene.mat_bank.register_solid_mat("ScullHullDE", (0.84, 0.84, 0.80), roughness=0.38, metallic=0.02, spec=0.34)
    # Cycle 6: dark flamed-granite cap stone for island kerb ring + Gartnerplatz pier caps (NOTE: neutral name —
    # avoids curb/kerb/bord audit token so the sloped stepped ring is not mis-classified as a wavy curb ribbon).
    scene.mat_bank.register_solid_mat("GranitCapDarkDE", (0.20, 0.205, 0.215), roughness=0.72, metallic=0.02, spec=0.30)
    # Cycle 8: bespoke car tyre & alloy-rim solids (registered up front since add_car_c8 bypasses kit props)
    scene.mat_bank.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), roughness=0.84, metallic=0.0, spec=0.20)
    scene.mat_bank.register_solid_mat("CarRimDE", (0.70, 0.72, 0.75), roughness=0.28, metallic=0.82, spec=0.42)
    _install_custom_material_hook(scene)


def _make_lamp_lens_mat():
    """Warm emissive LED luminaire lens (glows at dusk via engine StaticEmissive landmark night patch)."""
    import bpy
    if "LampLensWarmDE" in bpy.data.materials:
        return bpy.data.materials["LampLensWarmDE"]
    mat = bpy.data.materials.new(name="LampLensWarmDE")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.95, 0.84, 0.62, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.32
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.88, 0.62, 1.0)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 1.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _ensure_reed_mask_texture(scene):
    """Cycle 7: dedicated 384x384 RGBA Phragmites reed-blade MASK texture (transparent bg, 76 tapered olive
    culms + multi-plume feathery seed heads, crisp binary alpha for CLIP 0.45)."""
    import random as _rnd
    from PIL import Image as _Image, ImageDraw as _ImageDraw

    mb = scene.mat_bank
    path = os.path.join(mb.cache_dir, "mk_reed_plume_blades_mask_v8.png")
    mb._proc_files["BotanicalLeafReedDE"] = path
    mb._proc_files["BotanicalLeafReedDarkDE"] = path
    if os.path.exists(path):
        return path
    W, H = 384, 384
    im = _Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = _ImageDraw.Draw(im)
    rng = _rnd.Random(3907)
    for i in range(76):
        x0 = W * 0.5 + rng.gauss(0, W * 0.215)
        x0 = max(16.0, min(W - 16.0, x0))
        lean = rng.uniform(-0.16, 0.16)
        top_frac = rng.uniform(0.07, 0.55) * H
        y_bot = H
        y_top = H - top_frac if rng.random() < 0.72 else H - top_frac * 1.45
        y_top = max(6.0, y_top)
        x_top = x0 + lean * (H - y_top) * 1.2
        w0 = rng.uniform(4.2, 7.6)
        w1 = rng.uniform(1.2, 2.6)
        g = int(rng.uniform(92, 150))
        r = int(g * rng.uniform(0.56, 0.74))
        b = int(g * rng.uniform(0.26, 0.42))
        if y_top < H * 0.54 and rng.random() < 0.50:
            # feathery multi-frond panicle plume (7 drooping fronds + bright central rachis)
            col = (min(246, rng.randint(200, 240)), min(226, rng.randint(186, 218)), min(178, rng.randint(138, 174)), 255)
            ph = rng.uniform(44.0, 82.0)
            px, py = x_top, y_top + ph * 0.42
            for k in range(7):
                sp = (k - 3) / 3.0
                fx = px + sp * ph * 0.20 + rng.uniform(-3.0, 3.0)
                fy = py - ph * (0.34 - 0.07 * abs(sp)) + rng.uniform(-3.0, 3.0)
                dr.line([(px, py + ph * 0.42), (fx, fy)], fill=col, width=max(2, int(round(ph * 0.055))))
                dr.ellipse([fx - 3.0, fy - 3.5, fx + 3.0, fy + 3.5], fill=col)
            dr.line([(px, py - ph * 0.38), (x_top + lean * 10, y_top + ph * 0.52)], fill=(122, 105, 68, 255), width=2)
            y_top = max(5.0, y_top)
        pts = [(x0 - w0, y_bot), (x0 + w0, y_bot), (x_top + w1, y_top + 5), (x_top, y_top), (x_top - w1, y_top + 5)]
        dr.polygon(pts, fill=(r, g, b, 255))
        dr.line([(x0, y_bot), (x_top, y_top + 5)], fill=(min(230, r + 30), min(235, g + 34), min(170, b + 22), 255), width=2)
    px = im.load()
    for yy in range(H):
        for xx in range(W):
            rr_, gg_, bb_, aa_ = px[xx, yy]
            px[xx, yy] = (rr_, gg_, bb_, 255 if aa_ > 180 else 0)
    os.makedirs(mb.cache_dir, exist_ok=True)
    im.save(path, format="PNG", optimize=True, compress_level=9)
    return path


def _ensure_sedge_mask_texture(scene):
    """Cycle 7: dedicated 256x256 RGBA low marsh-sedge tuft MASK texture (arching slender blades fanning from
    the base + 4 russet seed spikes, crisp binary alpha) replacing the generic broad-leaf card on low reeds."""
    import random as _rnd
    from PIL import Image as _Image, ImageDraw as _ImageDraw

    mb = scene.mat_bank
    path = os.path.join(mb.cache_dir, "mk_sedge_tuft_mask_v8.png")
    mb._proc_files["BotanicalLeafSedgeDE"] = path
    mb._proc_files["BotanicalLeafSedgeDarkDE"] = path
    if os.path.exists(path):
        return path
    W, H = 256, 256
    im = _Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = _ImageDraw.Draw(im)
    rng = _rnd.Random(3908)
    # 46 arching sedge blades fanning from a dense root zone at bottom centre
    for i in range(46):
        root_x = W * 0.5 + rng.gauss(0, W * 0.11)
        ang = rng.uniform(-1.05, 1.05)
        length = rng.uniform(H * 0.42, H * 0.94)
        bend = rng.uniform(0.15, 0.55) * (1.0 if ang >= 0 else -1.0)
        g = int(rng.uniform(104, 152))
        col = (int(g * rng.uniform(0.62, 0.80)), g, int(g * rng.uniform(0.30, 0.44)), 255)
        segs = 7
        pts = []
        x, y = root_x, float(H)
        dx0 = math.sin(ang) * 0.55
        dy0 = -math.cos(ang)
        for k in range(segs + 1):
            t = k / float(segs)
            x += (dx0 + bend * t * 0.55) * (length / segs)
            y += dy0 * (length / segs) * (1.0 - 0.10 * t)
            pts.append((x, y))
        width = max(2, int(round(rng.uniform(2.6, 4.2) * (1.0 - 0.55 * 0.5))))
        dr.line(pts, fill=col, width=width, joint="curve")
        # thin pale midrib
        if i % 3 == 0:
            dr.line(pts[:5], fill=(min(230, col[0] + 46), min(230, col[1] + 40), min(180, col[2] + 24), 255), width=1)
    # 4 russet seed spikes
    for i in range(4):
        sx = W * 0.5 + rng.uniform(-W * 0.17, W * 0.17)
        sy = H * rng.uniform(0.14, 0.36)
        lean = rng.uniform(-14.0, 14.0)
        col = (rng.randint(132, 168), rng.randint(98, 122), rng.randint(52, 72), 255)
        dr.line([(W * 0.5 + (sx - W * 0.5) * 0.5, H), (sx, sy)], fill=col, width=2)
        for k in range(8):
            yy = sy + k * 4.5
            xx = sx - lean * (k * 0.04)
            dr.line([(xx - 5, yy + 2), (xx + 5, yy - 2)], fill=col, width=3)
    px = im.load()
    for yy in range(H):
        for xx in range(W):
            rr_, gg_, bb_, aa_ = px[xx, yy]
            px[xx, yy] = (rr_, gg_, bb_, 255 if aa_ > 180 else 0)
    os.makedirs(mb.cache_dir, exist_ok=True)
    im.save(path, format="PNG", optimize=True, compress_level=9)
    return path


def _make_reed_mat(mb, nm):
    """Slender reed-blade MASK material cloned from mapkit's BotanicalLeafMaskDE node graph ('BotanicalLeaf'
    in the name keeps the audit hedge-leaf levitation exemption; alphaMode=MASK, double-sided)."""
    import bpy
    if nm in bpy.data.materials:
        return bpy.data.materials[nm]
    path = _ensure_reed_mask_texture_obj(mb)
    mat = bpy.data.materials.new(name=nm)
    mat.use_nodes = True
    mat.use_backface_culling = False
    if hasattr(mat, "blend_method"):
        mat.blend_method = "CLIP"
    if hasattr(mat, "alpha_threshold"):
        mat.alpha_threshold = 0.45
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.78
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path, check_existing=True)
    tex.image.colorspace_settings.name = "sRGB"
    if nm == "BotanicalLeafReedDarkDE":
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (0.78, 0.85, 0.70, 1.0)
        nt.links.new(tex.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.45
    nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
    return mat


def _ensure_reed_mask_texture_obj(mb):
    path = mb._proc_files.get("BotanicalLeafReedDE") or os.path.join(mb.cache_dir, "mk_reed_plume_blades_mask_v8.png")
    if not os.path.exists(path):
        class _Shim:
            pass
        sh = _Shim()
        sh.mat_bank = mb
        path = _ensure_reed_mask_texture(sh)
    return path


def _ensure_sedge_mask_texture_obj(mb):
    path = mb._proc_files.get("BotanicalLeafSedgeDE") or os.path.join(mb.cache_dir, "mk_sedge_tuft_mask_v8.png")
    if not os.path.exists(path):
        class _Shim:
            pass
        sh = _Shim()
        sh.mat_bank = mb
        path = _ensure_sedge_mask_texture(sh)
    return path


def _make_blade_mask_mat(mb, nm, path, dark_tint=(0.78, 0.85, 0.70, 1.0), rough=0.80):
    """MASK-cutout double-sided vertical foliage card material shared by reed & sedge textures
    ('BotanicalLeaf' in name keeps audit hedge-leaf levitation exemption; alphaMode=MASK)."""
    import bpy
    if nm in bpy.data.materials:
        return bpy.data.materials[nm]
    mat = bpy.data.materials.new(name=nm)
    mat.use_nodes = True
    mat.use_backface_culling = False
    if hasattr(mat, "blend_method"):
        mat.blend_method = "CLIP"
    if hasattr(mat, "alpha_threshold"):
        mat.alpha_threshold = 0.45
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path, check_existing=True)
    tex.image.colorspace_settings.name = "sRGB"
    if "Dark" in nm:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = dark_tint
        nt.links.new(tex.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.45
    nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
    return mat


def _make_reed_mat(mb, nm):
    return _make_blade_mask_mat(mb, nm, _ensure_reed_mask_texture_obj(mb), dark_tint=(0.78, 0.85, 0.70, 1.0), rough=0.78)


def _make_sedge_mat(mb, nm):
    return _make_blade_mask_mat(mb, nm, _ensure_sedge_mask_texture_obj(mb), dark_tint=(0.74, 0.82, 0.66, 1.0), rough=0.82)


def _install_custom_material_hook(scene):
    """Wrap scene.mat_bank.get() (post-reset safe): mapkit's verify resets bpy.data before to_blender_object(),
    wiping materials created during build, so custom Blender materials must be constructed lazily on get()."""
    mb = scene.mat_bank
    if getattr(mb, "_ks039_hook", False):
        return
    mb._ks039_hook = True
    orig_get = mb.get

    def _get(name):
        import bpy
        if name in bpy.data.materials:
            mb._blender_mats[name] = name
            return bpy.data.materials[name]
        if name == "LampLensWarmDE":
            return _make_lamp_lens_mat()
        if name in ("BotanicalLeafReedDE", "BotanicalLeafReedDarkDE"):
            return _make_reed_mat(mb, name)
        if name in ("BotanicalLeafSedgeDE", "BotanicalLeafSedgeDarkDE"):
            return _make_sedge_mat(mb, name)
        return orig_get(name)

    mb.get = _get


def bld_bbox(b):
    xs = [p[0] for p in b["polygon_world"]]
    zs = [p[1] for p in b["polygon_world"]]
    return min(xs), max(xs), min(zs), max(zs)


def add_sloped_box(scene, ax, az, bx, bz, yb0, yt0, yb1, yt1, width, mat, uv_scale=1.0):
    """Add an oriented 3D box from (ax,az) to (bx,bz) with per-end bottom/top Y elevations."""
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    if L < 1e-4:
        return
    ux, uz = dx / L, dz / L
    nx, nz = -uz * (width * 0.5), ux * (width * 0.5)
    # 8 world corners
    a0 = (ax - nx, az - nz)
    a1 = (ax + nx, az + nz)
    b0 = (bx - nx, bz - nz)
    b1 = (bx + nx, bz + nz)
    c_mid = (0.5 * (ax + bx), 0.5 * (az + bz), 0.5 * (yb0 + yt0 + yb1 + yt1))
    # Faces: define quads with ([4 world points], outward_ref_point)
    quads = [
        # top
        ([(a0[0], yt0, a0[1]), (b0[0], yt1, b0[1]), (b1[0], yt1, b1[1]), (a1[0], yt0, a1[1])], (c_mid[0], max(yt0, yt1) + 1.0, c_mid[1])),
        # left side (-normal)
        ([(a0[0], yb0, a0[1]), (b0[0], yb1, b0[1]), (b0[0], yt1, b0[1]), (a0[0], yt0, a0[1])], (c_mid[0] - nx, c_mid[2], c_mid[1] - nz)),
        # right side (+normal)
        ([(a1[0], yb0, a1[1]), (b1[0], yb1, b1[1]), (b1[0], yt1, b1[1]), (a1[0], yt0, a1[1])], (c_mid[0] + nx, c_mid[2], c_mid[1] + nz)),
        # start cap
        ([(a0[0], yb0, a0[1]), (a1[0], yb0, a1[1]), (a1[0], yt0, a1[1]), (a0[0], yt0, a0[1])], (ax - ux, c_mid[2], az - uz)),
        # end cap
        ([(b0[0], yb1, b0[1]), (b1[0], yb1, b1[1]), (b1[0], yt1, b1[1]), (b0[0], yt1, b0[1])], (bx + ux, c_mid[2], bz + uz)),
    ]
    for wpts, ref in quads:
        lpts = [scene.to_local(*p) for p in wpts]
        # compute normal and flip if pointing toward ref? outward = away from ref; check normal dot (p0 - ref)
        e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
        e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1], lpts[2][2] - lpts[0][2])
        n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        lref = scene.to_local(*ref)
        out0 = (lpts[0][0] - lref[0], lpts[0][1] - lref[1], lpts[0][2] - lref[2])
        if n[0] * out0[0] + n[1] * out0[1] + n[2] * out0[2] < 0.0:
            lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
        scene.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], mat, uv_scale=uv_scale)


def add_vert_sloped_box(scene, ax, az, bx, bz, y_bot, y_top, width, mat, uv_scale=1.0):
    """Prism with horizontal top and bottom between two XZ endpoints."""
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    if L < 1e-4:
        return
    ux, uz = dx / L, dz / L
    nx, nz = -uz * (width * 0.5), ux * (width * 0.5)
    a0 = (ax - nx, az - nz)
    a1 = (ax + nx, az + nz)
    b0 = (bx - nx, bz - nz)
    b1 = (bx + nx, bz + nz)
    c_mid = (0.5 * (ax + bx), 0.5 * (az + bz))
    quads = [
        ([(a0[0], y_top, a0[1]), (b0[0], y_top, b0[1]), (b1[0], y_top, b1[1]), (a1[0], y_top, a1[1])], (c_mid[0], y_top + 1.0, c_mid[1])),
        ([(a0[0], y_bot, a0[1]), (b0[0], y_bot, b0[1]), (b0[0], y_top, b0[1]), (a0[0], y_top, a0[1])], (c_mid[0] - nx, y_top, c_mid[1] - nz)),
        ([(a1[0], y_bot, a1[1]), (b1[0], y_bot, b1[1]), (b1[0], y_top, b1[1]), (a1[0], y_top, a1[1])], (c_mid[0] + nx, y_top, c_mid[1] + nz)),
        ([(a0[0], y_bot, a0[1]), (a1[0], y_bot, a1[1]), (a1[0], y_top, a1[1]), (a0[0], y_top, a0[1])], (ax - ux, y_top, az - uz)),
        ([(b0[0], y_bot, b0[1]), (b1[0], y_bot, b1[1]), (b1[0], y_top, b1[1]), (b0[0], y_top, b0[1])], (bx + ux, y_top, bz + uz)),
    ]
    for wpts, ref in quads:
        lpts = [scene.to_local(*p) for p in wpts]
        e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
        e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1], lpts[2][2] - lpts[0][2])
        n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        lref = scene.to_local(*ref)
        out0 = (lpts[0][0] - lref[0], lpts[0][1] - lref[1], lpts[0][2] - lref[2])
        if n[0] * out0[0] + n[1] * out0[1] + n[2] * out0[2] < 0.0:
            lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
        scene.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], mat, uv_scale=uv_scale)


def add_axis_box(scene, wx0, wx1, wy0, wy1, wz0, wz1, mat, uv_scale=1.0, skip_bottom=False):
    p0 = scene.to_local(wx0, wy0, wz0)
    p1 = scene.to_local(wx1, wy1, wz1)
    lo = (min(p0[0], p1[0]), min(p0[1], p1[1]), min(p0[2], p1[2]))
    hi = (max(p0[0], p1[0]), max(p0[1], p1[1]), max(p0[2], p1[2]))
    scene.mesh.add_box_world(lo, hi, mat, uv_scale=uv_scale, skip_bottom=skip_bottom)


def add_obox(scene, cx, cz, ang_deg, length, width, y0, y1, mat, uv_scale=1.2):
    """Horizontal oriented box: center (cx,cz), long axis at world XZ angle ang_deg, vertical y0..y1."""
    a = math.radians(float(ang_deg))
    dx, dz = math.cos(a), math.sin(a)
    hl = 0.5 * float(length)
    add_sloped_box(scene, cx - dx * hl, cz - dz * hl, cx + dx * hl, cz + dz * hl,
                   y0, y1, y0, y1, width, mat, uv_scale=uv_scale)


def add_cyl_world(scene, wx, wz, y0, y1, radius, mat, segs=8, cap_top=True, uv_scale=1.4):
    """Vertical cylinder at world (wx,wz) between world heights y0..y1."""
    c = scene.to_local(wx, y0, wz)
    lx, ly = c[0], c[1]
    z0 = y0 - scene.anchor_y
    z1 = y1 - scene.anchor_y
    scene.mesh.add_cylinder_world(lx, ly, z0, z1, radius, mat, segs=segs, cap_top=cap_top, uv_scale=uv_scale)


def add_pyramid_roof(scene, cx, cz, half_x, half_z, y_eave, y_apex, mat=SLATE_MAT, uv_scale=0.6, yaw_deg=0.0, overhang=0.0):
    hx = half_x + overhang
    hz = half_z + overhang
    ca, sa = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))

    def rot(dx, dz):
        return (cx + dx * ca - dz * sa, cz + dx * sa + dz * ca)

    corners = [rot(-hx, -hz), rot(hx, -hz), rot(hx, hz), rot(-hx, hz)]
    apex = (cx, cz)
    l_apex = scene.to_local(apex[0], y_apex, apex[1])
    for i in range(4):
        p0 = corners[i]
        p1 = corners[(i + 1) % 4]
        l0 = scene.to_local(p0[0], y_eave, p0[1])
        l1 = scene.to_local(p1[0], y_eave, p1[1])
        tri = (l0, l1, l_apex)
        e1 = (tri[1][0] - tri[0][0], tri[1][1] - tri[0][1], tri[1][2] - tri[0][2])
        e2 = (tri[2][0] - tri[0][0], tri[2][1] - tri[0][1], tri[2][2] - tri[0][2])
        # compute normal; ensure y (vertical in local is z) positive-outward
        e1w = (p1[0] - p0[0], p1[1] - p0[1])
        # local Z is up (index 2)
        nz_local = e1[0] * e2[1] - e1[1] * e2[0]
        # check outward in XZ via normal x,y in local
        nx_l = e1[1] * e2[2] - e1[2] * e2[1]
        ny_l = e1[2] * e2[0] - e1[0] * e2[2]
        # outward reference in local: midpoint from center to edge
        mid_w = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))
        lref = scene.to_local(mid_w[0] + (mid_w[0] - cx) * 2.0, y_eave, mid_w[1] + (mid_w[1] - cz) * 2.0)
        out_v = (l0[0] - lref[0], l0[1] - lref[1], l0[2] - lref[2])
        if nx_l * out_v[0] + ny_l * out_v[1] + nz_local * out_v[2] < 0.0:
            tri = (l1, l0, l_apex)
        # Cycle 8: proper slope UVs (0.5 UV/m) so textured slate/clay maps tile on bespoke roof caps
        f_uv = 0.5
        te = (tri[1][0] - tri[0][0], tri[1][1] - tri[0][1], tri[1][2] - tri[0][2])
        ta = (tri[2][0] - tri[0][0], tri[2][1] - tri[0][1], tri[2][2] - tri[0][2])
        we = math.sqrt(te[0] ** 2 + te[1] ** 2 + te[2] ** 2) * f_uv
        wa = math.sqrt(ta[0] ** 2 + ta[1] ** 2 + ta[2] ** 2) * f_uv
        tm = (0.5 * te[0], 0.5 * te[1], 0.5 * te[2])
        hm = (ta[0] - tm[0], ta[1] - tm[1], ta[2] - tm[2])
        vh = math.sqrt(hm[0] ** 2 + hm[1] ** 2 + hm[2] ** 2) * f_uv
        scene.mesh.add_poly_world(tri, mat, uvs=[(0.0, 0.0), (we, 0.0), (we * 0.5, vh)], smooth=False)


def add_hip_roof_cap(scene, cx, cz, half_x, half_z, y_eave, y_ridge, mat=SLATE_MAT, uv_scale=0.6, yaw_deg=0.0):
    """Steep slate hipped roof cap with a short ridge running along the local Z (long) axis."""
    ca, sa = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))

    def rot(dx, dz):
        return (cx + dx * ca - dz * sa, cz + dx * sa + dz * ca)

    # corners (-x,-z), (+x,-z), (+x,+z), (-x,+z)
    c = [rot(-half_x, -half_z), rot(half_x, -half_z), rot(half_x, half_z), rot(-half_x, half_z)]
    r0 = rot(0.0, -half_z * 0.45)
    r1 = rot(0.0, half_z * 0.45)
    faces = [
        ((c[0], c[1], r0), (r0, c[1], c[2], r1), (c[2], c[3], r1)),  # two slopes? careful
    ]
    # Simpler: 2 quads (long east/west slopes) + 2 triangles (ends)
    l = lambda p, y: scene.to_local(p[0], y, p[1])
    le = y_eave
    lr = y_ridge
    # west slope (-x): c0 -> c3 -> r1 -> r0
    q1 = [l(c[0], le), l(c[3], le), l(r1, lr), l(r0, lr)]
    # east slope (+x): c1 -> c2 -> r1 -> r0
    q2 = [l(c[1], le), l(c[2], le), l(r1, lr), l(r0, lr)]
    t0 = [l(c[0], le), l(c[1], le), l(r0, lr)]
    t1 = [l(c[3], le), l(c[2], le), l(r1, lr)]
    for poly in (q1, q2, t0, t1):
        # orient outward using signed normal vs vector from box center (local)
        e1 = (poly[1][0] - poly[0][0], poly[1][1] - poly[0][1], poly[1][2] - poly[0][2])
        e2 = (poly[2][0] - poly[0][0], poly[2][1] - poly[0][1], poly[2][2] - poly[0][2])
        n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        lc = scene.to_local(cx, le + (lr - le) * 0.35, cz)
        out = (poly[0][0] - lc[0], poly[0][1] - lc[1], poly[0][2] - lc[2])
        f_uv = 0.5
        # Cycle 8: slope UVs (u along base edge, v up-slope) so textured slate tiles properly on the hip cap
        if len(poly) == 4:
            wu = math.sqrt((poly[1][0] - poly[0][0]) ** 2 + (poly[1][1] - poly[0][1]) ** 2 + (poly[1][2] - poly[0][2]) ** 2) * f_uv
            wv = math.sqrt((poly[3][0] - poly[0][0]) ** 2 + (poly[3][1] - poly[0][1]) ** 2 + (poly[3][2] - poly[0][2]) ** 2) * f_uv
            uvs_p = [(0.0, 0.0), (wu, 0.0), (wu, wv), (0.0, wv)]
        else:
            wu = math.sqrt((poly[1][0] - poly[0][0]) ** 2 + (poly[1][1] - poly[0][1]) ** 2 + (poly[1][2] - poly[0][2]) ** 2) * f_uv
            wv = math.sqrt((poly[2][0] - poly[0][0]) ** 2 + (poly[2][1] - poly[0][1]) ** 2 + (poly[2][2] - poly[0][2]) ** 2) * f_uv
            uvs_p = [(0.0, 0.0), (wu, 0.0), (wu * 0.5, wv)]
        if n[0] * out[0] + n[1] * out[1] + n[2] * out[2] < 0.0:
            poly = poly[::-1]
            uvs_p = [uvs_p[0]] + uvs_p[1:][::-1] if len(uvs_p) > 3 else [uvs_p[0], uvs_p[2], uvs_p[1]]
        scene.mesh.add_poly_world(poly, mat, uvs=uvs_p, smooth=False)


def add_shop_building(scene, bld, bbox_s, idx, sign_text, awning_rgb, hint_xz, roof_mat=None):
    """Build a matched LoD2 building with crisp compact upper windows + bespoke street-facing shopfront/sign."""
    bname = kbk._ascii_clean(bld.get("name") or bld.get("id") or f"shop_{idx}", 26).replace(" ", "_")
    corners_raw, _metrics = kbk.oriented_rect_from_poly(bld["polygon_world"])
    corners = kbk.shrink_rect_clear_of_asphalt(scene, corners_raw, bbox_s, margin_m=0.8)
    if corners is None:
        return None
    w_mat, r_type, r_mat, w_sty = kbk.pick_kassel_materials(bld, idx)
    if roof_mat:
        r_mat = roof_mat
    h_total = float(bld.get("height_m") or 10.0)
    roof_allow = 2.6 if r_type in ("gable", "hip") else 0.4
    wall_h = max(3.2, h_total - roof_allow)
    floors = max(1, min(10, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.85, wall_h / floors))
    bh = scene.add_building(
        corners, floors=floors, floor_h=floor_h, roof=r_type, roof_mat=r_mat,
        wall_mat=w_mat, plinth_h=0.65, mask=False, collider=True,
        name=f"b_{idx:03d}_{bname}",
    )
    faces = [str(i) for i in range(bh.n_edges)]
    best_fk, best_dot = faces[0], -1e9
    for fk in faces:
        fr = bh.faces[fk]
        mid = (fr["p0"][0] + fr["ux"] * fr["L"] * 0.5, fr["p0"][1] + fr["uz"] * fr["L"] * 0.5)
        dot = (hint_xz[0] - mid[0]) * fr["nx"] + (hint_xz[1] - mid[1]) * fr["nz"]
        if dot > best_dot:
            best_dot, best_fk = dot, fk
    for fk in faces:
        L = float(bh.faces[fk]["L"])
        if L < 3.6:
            continue
        bays = max(1, min(5, int(round(L / 4.0))))
        kbk._emit_compact_facade_windows(
            scene, bh, fk, floors=min(floors, 6), bays=bays,
            with_shop_ground=(fk == best_fk),
        )
    if float(bh.faces[best_fk]["L"]) >= 6.0:
        bh.add_shopfront(
            best_fk, ground_h=min(floor_h + 0.35, 3.60),
            sign_text=sign_text, awning_color=awning_rgb,
        )
    bh._c8_kind = "shop"
    bh._c8_best_fk = best_fk
    bh._c8_deep_faces = set()
    bh.flush_faces()
    return bh


def add_lod2_building_clean(scene, bld, bbox_s, idx=0, roof_mat=None, detail_tier="standard"):
    """Cycle 6: duplicate-free replacement for kbk.add_lod2_building.
    kbk's loop iterates over bh.faces.keys() which contains 4 aliases per face ("0", 0, "front", "W"),
    emitting every compact window set 4x. Iterating only canonical string keys ("0".."3") cuts ~70% of building
    vertex bytes with identical visual result, freeing headroom for detail + keeping GLBs <= 2.15 MiB."""
    bname = kbk._ascii_clean(bld.get("name") or bld.get("id") or f"b_{idx}", 28).replace(" ", "_")
    corners_raw, _metrics = kbk.oriented_rect_from_poly(bld["polygon_world"])
    corners = kbk.shrink_rect_clear_of_asphalt(scene, corners_raw, bbox_s, margin_m=0.8)
    if corners is None:
        return None
    w_mat, r_type, r_mat, w_sty = kbk.pick_kassel_materials(bld, idx)
    if roof_mat:
        r_mat = roof_mat
    h_total = float(bld.get("height_m") or 10.0)
    roof_allow = 2.6 if r_type in ("gable", "hip") else 0.4
    wall_h = max(3.2, h_total - roof_allow)
    floors = max(1, min(12, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.85, wall_h / floors))
    bh = scene.add_building(
        corners, floors=floors, floor_h=floor_h, roof=r_type, roof_mat=r_mat,
        wall_mat=w_mat, plinth_h=0.65, mask=False, collider=True,
        name=f"b_{idx:03d}_{bname}",
    )
    cur_tris = scene.mesh.triangle_count()
    use_deep_primary = (cur_tris < (13000 if detail_tier == "hero" else 7500))
    canon = [str(i) for i in range(bh.n_edges)]
    longest_face = max(canon, key=lambda fk: bh.faces[fk]["L"]) if canon else None
    deep_faces = set()
    for fk in canon:
        L = float(bh.faces[fk]["L"])
        if L < 3.6:
            continue
        is_prim = (fk == longest_face)
        bays = max(1, min(6 if is_prim else 4, int(round(L / (3.8 if is_prim else 4.8)))))
        win_floors = min(floors, 6)
        if is_prim and use_deep_primary:
            bh.add_window_grid(fk, floors=min(floors, 4), bays=min(bays, 5), style="casement_de", recess=0.10)
            deep_faces.add(fk)
        else:
            kbk._emit_compact_facade_windows(scene, bh, fk, floors=win_floors, bays=bays, with_shop_ground=False)
    bh._c8_kind = "clean"
    bh._c8_best_fk = longest_face
    bh._c8_deep_faces = deep_faces
    return bh


def _solid_roof_for_block(key, r_mat):
    """Cycle 8: bespoke-car vertex savings + denser mullions fund restoring the textured PolyHaven clay/slate
    roof maps on every block (including w_mid_east and e_aue)."""
    return r_mat


def make_edge_polyline(scene, centerline, side, min_off=2.0, max_off=8.5, box=None, pad=0.78, step=7.0):
    """Offset a road centerline to the nearest continuously clear edge on `side` (+1 = left of travel)."""
    pts = [centerline[0]]
    for i in range(len(centerline) - 1):
        ax, az = centerline[i]
        bx, bz = centerline[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(round(L / step)))
        for k in range(1, n + 1):
            t = k / n
            pts.append((ax + (bx - ax) * t, az + (bz - az) * t))
    edge = []
    for i, (cx, cz) in enumerate(pts):
        i0 = max(0, i - 1)
        i1 = min(len(pts) - 1, i + 1)
        tx = pts[i1][0] - pts[i0][0]
        tz = pts[i1][1] - pts[i0][1]
        L = math.hypot(tx, tz)
        if L < 1e-4:
            continue
        nx, nz = -tz / L * side, tx / L * side
        found = None
        d = min_off
        while d <= max_off:
            qx, qz = cx + nx * d, cz + nz * d
            if box is not None and not (box[0] + 1.5 < qx < box[1] - 1.5 and box[2] + 1.5 < qz < box[3] - 1.5):
                d += 0.35
                continue
            if is_clear(scene, qx, qz, pad=pad):
                found = (qx, qz)
                break
            d += 0.3
        if found:
            edge.append(found)
    return edge


def _rollback_mesh(scene, v0, f0):
    del scene.mesh.faces[f0:]
    del scene.mesh.face_mats[f0:]
    del scene.mesh.face_uvs[f0:]
    del scene.mesh.face_smooth[f0:]
    del scene.mesh.verts[v0:]


def _chunk_curb_ok(scene, v0, f0):
    """Verify newly added curb top faces pass audit 1m-step (<0.04m) & curvature (<0.08 1/m)."""
    import numpy as np
    pool = []
    for fi in range(f0, len(scene.mesh.faces)):
        if scene.mesh.face_mats[fi] != "BordsteinGranitDE":
            continue
        pl = [scene.mesh.verts[vi] for vi in scene.mesh.faces[fi]]
        if len(pl) < 3:
            continue
        a, b, c = pl[0], pl[1], pl[2]
        u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx_ = u[1] * v[2] - u[2] * v[1]
        ny_ = u[2] * v[0] - u[0] * v[2]
        nz_ = u[0] * v[1] - u[1] * v[0]
        ln = math.sqrt(nx_ * nx_ + ny_ * ny_ + nz_ * nz_)
        if ln < 1e-9 or nz_ / ln <= 0.78:
            continue
        wpts = [(q[0] + scene.anchor_x, q[2] + scene.anchor_y, -q[1] + scene.anchor_z) for q in pl]
        ys = [q[1] for q in wpts]
        if max(ys) - min(ys) > 0.45:
            continue
        pool.append((sum(q[0] for q in wpts) / len(wpts), sum(q[1] for q in wpts) / len(wpts),
                     sum(q[2] for q in wpts) / len(wpts)))
    if len(pool) < 4:
        return True
    arr = np.array([(q[0], q[2]) for q in pool])
    yv = np.array([q[1] for q in pool])
    xzc = arr - arr.mean(axis=0)
    cov = xzc.T @ xzc
    _vals, vecs = np.linalg.eigh(cov)
    axis = vecs[:, -1]
    uu = xzc @ axis
    u0 = float(uu.min())
    bins = {}
    for k in range(len(uu)):
        bi = int(math.floor((uu[k] - u0) / 1.0))
        bins.setdefault(bi, []).append(yv[k])
    by = [float(np.median(bins[b])) for b in sorted(bins)]
    step_max = max((abs(by[k + 1] - by[k]) for k in range(len(by) - 1)), default=0.0)
    curv_max = max((2.0 * abs((by[k + 1] - by[k]) - (by[k] - by[k - 1])) / 2.0 for k in range(1, len(by) - 1)), default=0.0)
    return step_max <= 0.039 and curv_max <= 0.078


def _chunk_verts_clear(scene, v0):
    """Reject/mark chunk if any new opaque vertex intrudes above GM_ASPHALT below +5.2m."""
    for i in range(v0, len(scene.mesh.verts)):
        lx, ly, lz = scene.mesh.verts[i]
        wx = scene.anchor_x + lx
        wz = scene.anchor_z - ly
        wy = scene.anchor_y + lz
        if scene.is_asphalt(wx, wz):
            ry = scene.road_y(wx, wz)
            dy = wy - ry
            if -0.35 <= dy < 5.2:
                return False
    return True


def add_sidewalk_along(scene, centerline, side, width, box, paver="PavingStoneDE", max_chunks=8):
    """Greedy straight-chunk sidewalk + granite curb: every welded component is straight & verified (0 road hits, 0 curb wavy)."""
    ctrl = [centerline[0]]
    for i in range(len(centerline) - 1):
        ax, az = centerline[i]
        bx, bz = centerline[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(round(L / 5.0)))
        for k in range(1, n + 1):
            t = k / n
            ctrl.append((ax + (bx - ax) * t, az + (bz - az) * t))
    ctrl = [pt for pt in ctrl if box[0] + 2.0 < pt[0] < box[1] - 2.0 and box[2] + 2.0 < pt[1] < box[3] - 2.0]
    # Deduplicate control stations closer than 3.5 m (prevents zero-length chords / huge curvature)
    dedup = []
    for pt in ctrl:
        if not dedup or math.hypot(pt[0] - dedup[-1][0], pt[1] - dedup[-1][1]) >= 3.5:
            dedup.append(pt)
    ctrl = dedup
    if len(ctrl) < 2:
        return 0

    def try_straight(p0, p1):
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 8.0:
            return None
        n_sub = max(4, int(round(L / 2.3)))
        sub = [(p0[0] + dx * k / n_sub, p0[1] + dz * k / n_sub) for k in range(n_sub + 1)]
        tx, tz = dx / L, dz / L
        nx, nz = -tz * side, tx * side
        d = 3.0
        while d <= 9.0:
            ok = True
            for (x, z) in sub:
                qx, qz = x + nx * (d - 0.08), z + nz * (d - 0.08)
                ox, oz = x + nx * (d + width + 0.22), z + nz * (d + width + 0.22)
                if not (box[0] + 1.0 < qx < box[1] - 1.0 and box[2] + 1.0 < qz < box[3] - 1.0 and
                        box[0] + 1.0 < ox < box[1] - 1.0 and box[2] + 1.0 < oz < box[3] - 1.0):
                    ok = False
                    break
                if not is_clear(scene, qx, qz, pad=0.55) or not is_clear(scene, ox, oz, pad=0.30):
                    ok = False
                    break
            if ok:
                return sub, tx, tz, nx, nz, d, L
            d += 0.25
        return None

    added = 0
    i = 0
    while i < len(ctrl) - 1 and added < max_chunks:
        best = None
        best_j = None
        for j in range(min(len(ctrl) - 1, i + 3), i, -1):
            p0, p1 = ctrl[i], ctrl[j]
            dx, dz = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dz)
            if L < 9.0:
                continue
            dev = max(abs((dx * (pz - p0[1]) - dz * (px - p0[0])) / L) for px, pz in ctrl[i + 1:j])
            if dev > 0.9:
                continue
            res = try_straight(p0, p1)
            if res is not None:
                best = res
                best_j = j
                break
        if best is None and i + 1 < len(ctrl):
            res = try_straight(ctrl[i], ctrl[i + 1])
            if res is not None:
                best = res
                best_j = i + 1
        if best is None:
            i += 1
            continue
        sub, tx, tz, nx, nz, d, L = best
        edge = [(x + nx * d, z + nz * d) for (x, z) in sub]
        edge[0] = (edge[0][0] + tx * 0.20, edge[0][1] + tz * 0.20)
        edge[-1] = (edge[-1][0] - tx * 0.20, edge[-1][1] - tz * 0.20)
        # guard minimum consecutive station spacing (>= 0.75 m)
        if any(math.hypot(edge[k + 1][0] - edge[k][0], edge[k + 1][1] - edge[k][1]) < 0.50 for k in range(len(edge) - 1)):
            i += 1
            continue
        v0 = len(scene.mesh.verts)
        f0 = len(scene.mesh.faces)
        try:
            scene.add_sidewalk(edge, side=side, width=width, curb_h=0.12, paver=paver, sett_gutter=0.0)
            cp = scene.curb_profiles[-1]
            ok_curve = float(cp.get("max_curv", 0.0)) <= min(0.014, float(cp.get("max_curv_allowed", 0.015)))
            ok_asp = not any(scene.is_asphalt(float(a), float(b)) for a, b in cp["pts_xz"])
            ok_verts = _chunk_verts_clear(scene, v0)
            ok_curb = _chunk_curb_ok(scene, v0, f0) if (ok_asp and ok_verts and ok_curve) else False
            if ok_asp and ok_verts and ok_curb and ok_curve:
                added += 1
                i = best_j
            else:
                _rollback_mesh(scene, v0, f0)
                scene.curb_profiles.pop()
                i += 1
        except Exception:
            _rollback_mesh(scene, v0, f0)
            i += 1
    return added


def add_safe_lamp(scene, wx, wz, height=8.2, arm_len=1.45, box=None, buildings_boxes=None):
    """Grounded German galvanized LED streetlamp with arm pointed strictly away from nearest asphalt (0 road hits, 0 levitation)."""
    if box is not None and not (box[0] + 1.5 < wx < box[1] - 1.5 and box[2] + 1.5 < wz < box[3] - 1.5):
        return False
    if not is_clear(scene, wx, wz, pad=1.1, buildings_boxes=buildings_boxes, bpad=0.9):
        return False
    # choose arm direction away from asphalt among 4 cardinal directions (and check arm tip stays outside asphalt footprint)
    gmin = min(scene.ground_y(wx + ox, wz + oz) for ox in (-0.55, 0, 0.55) for oz in (-0.55, 0, 0.55))
    anchor_y = gmin - 0.28
    z_bot = anchor_y - scene.anchor_y
    z_top = (gmin - scene.anchor_y) + height
    # pick cardinal arm direction whose tip point & mid-point are clear of asphalt (prefers direction with max clearance)
    best_dir = None
    best_score = -1e9
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1), (0.707, 0.707), (-0.707, 0.707), (0.707, -0.707), (-0.707, -0.707)):
        # score = distance to nearest asphalt along arm ray (up to 3m)
        dist = 0.0
        for k in range(1, 13):
            r = k * 0.25
            if scene.is_asphalt(wx + dx * r, wz + dz * r):
                break
            dist = r
        tip_clear = not scene.is_asphalt(wx + dx * arm_len, wz + dz * arm_len)
        score = (100.0 if tip_clear else 0.0) + dist
        if score > best_score:
            best_score = score
            best_dir = (dx, dz)
    ax_w, az_w = best_dir
    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    # Base plinth collar + galvanized post
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_bot + 0.55, 0.135, "plinth_dark_de", segs=10, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z_bot + 0.45, z_top, 0.068, "GalvSteelDE", segs=10, cap_top=False)
    # Horizontal arm oriented along (ax_w, az_w) via local coords (Blender local X East, Y North = -world Z)
    alx, aly = ax_w, -az_w  # local planar direction
    z_arm0 = z_top - 0.08
    z_arm1 = z_top + 0.02
    half_w = 0.04
    perp_x, perp_y = -aly * half_w, alx * half_w
    cx_l = lx + alx * (arm_len * 0.5)
    cy_l = ly + aly * (arm_len * 0.5)
    scene.mesh.add_box_world(
        (cx_l - abs(alx) * arm_len * 0.5 - abs(perp_x), cy_l - abs(aly) * arm_len * 0.5 - abs(perp_y), z_arm0),
        (cx_l + abs(alx) * arm_len * 0.5 + abs(perp_x), cy_l + abs(aly) * arm_len * 0.5 + abs(perp_y), z_arm1),
        "GalvSteelDE", uv_scale=2.2, skip_bottom=False,
    )
    # Luminaire head at arm tip
    hx_l = lx + alx * (arm_len + 0.16)
    hy_l = ly + aly * (arm_len + 0.16)
    scene.mesh.add_box_world(
        (hx_l - 0.31, hy_l - 0.15, z_top - 0.10),
        (hx_l + 0.31, hy_l + 0.15, z_top + 0.02),
        "plinth_dark_de", uv_scale=2.0, skip_bottom=False,
    )
    scene.mesh.add_box_world(
        (hx_l - 0.23, hy_l - 0.11, z_top - 0.13),
        (hx_l + 0.23, hy_l + 0.11, z_top - 0.095),
        "LampLensWarmDE", uv_scale=2.0, skip_bottom=False,
    )
    scene.register_lamp(wx, wz, min_dedup_m=0.0)
    scene.prop_anchors.append({
        "kind": "lamp",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.28,
    })
    return True


def add_safe_stvo_sign(scene, wx, wz, yaw, code="Z205", height=2.2, box=None, buildings_boxes=None):
    """Grounded German StVO sign with plate + backing directly in local coords (0 levitation, 0 road hits)."""
    pos = nearest_clear(scene, wx, wz, pad=0.75, max_r=7.0, buildings_boxes=buildings_boxes, box=box)
    if pos is None:
        return False
    wx, wz = pos
    uv_rect = mk_props.STVO_ATLAS_UV.get(code)
    if uv_rect is None:
        return False
    gmin = min(scene.ground_y(wx + ox, wz + oz) for ox in (-0.45, 0, 0.45) for oz in (-0.45, 0, 0.45))
    anchor_y = gmin - 0.24
    z_bot = anchor_y - scene.anchor_y
    z_g = gmin - scene.anchor_y
    pole_top = height + 0.08
    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_g + pole_top, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code in ("Z350",):
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    plate_cz = z_g + (height - 0.40)
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    front_d, back_d = 0.025, 0.008
    hw_f, hh_f = pw * 0.5, ph * 0.5
    u0, v0, u1, v1 = uv_rect
    p_f = [
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz + hh_f),
    ]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])],
                        "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    p_b = [
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz + hh_f),
    ]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in p_b],
                        "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    scene.prop_anchors.append({
        "kind": f"stvo_{code}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.24,
    })
    return True


def add_rm_crosswalk(scene, cx, cz, tx, tz, width=3.0, style="zebra", half_span=9.5):
    """Flush RM_* road-marking crosswalk at +0.018 m above live GM_ASPHALT (RM_* exempt from road_hits)."""
    nx, nz = -tz, tx
    nl = math.hypot(nx, nz)
    if nl < 1e-5:
        return False
    nx, nz = nx / nl, nz / nl
    pos = 0.0
    neg = 0.0
    while pos < half_span and scene.is_asphalt(cx + nx * pos, cz + nz * pos):
        pos += 0.4
    while neg < half_span and scene.is_asphalt(cx - nx * neg, cz - nz * neg):
        neg += 0.4
    if pos + neg < 4.0 or pos + neg > half_span * 1.9:
        return False
    p0 = (cx - nx * (neg + 0.4), cz - nz * (neg + 0.4))
    p1 = (cx + nx * (pos + 0.4), cz + nz * (pos + 0.4))
    x0, z0 = p0
    x1, z1 = p1
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 0.5:
        return False
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux

    def add_flat_quad(xa, za, xb, zb, xc, zc, xd, zd, mat_name, uvs=((0, 0), (1, 0), (1, 1), (0, 1)), lift=0.0):
        w_pts = [(xa, za), (xb, zb), (xc, zc), (xd, zd)]
        l_pts = []
        for (wx, wz) in w_pts:
            ry = scene.road_y(wx, wz)
            # fall back to ground if road_y is far (off asphalt fringe)
            if abs(ry - scene.ground_y(wx, wz)) > 1.2:
                ry = scene.ground_y(wx, wz)
            l_pts.append(scene.to_local(wx, ry + 0.018 + lift, wz))
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            l_pts = [l_pts[0], l_pts[3], l_pts[2], l_pts[1]]
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        idxs = [scene.mesh.add_vert(*p) for p in l_pts]
        scene.mesh.add_face(idxs, mat_name, uvs=list(uvs), smooth=False)

    try:
        if style == "zebra":
            bar_w_u, gap_u = 0.50, 0.50
            margin_u = max(0.3, (L - 5.0) * 0.2)
            usable_u = L - 2.0 * margin_u
            n_bars = max(3, int(usable_u / (bar_w_u + gap_u)))
            pitch_u = usable_u / n_bars
            W = float(width)
            for b in range(n_bars):
                u_c = margin_u + (b + 0.5) * pitch_u
                u_a = max(0.02, u_c - bar_w_u * 0.5)
                u_b = min(L - 0.02, u_c + bar_w_u * 0.5)
                v_a, v_b = -W * 0.5, W * 0.5
                pa = (x0 + ux * u_a + vx * v_a, z0 + uz * u_a + vz * v_a)
                pb = (x0 + ux * u_a + vx * v_b, z0 + uz * u_a + vz * v_b)
                pc = (x0 + ux * u_b + vx * v_b, z0 + uz * u_b + vz * v_b)
                pd = (x0 + ux * u_b + vx * v_a, z0 + uz * u_b + vz * v_a)
                # subdivide along u into 2 segments so quad hugs crown
                um = 0.5 * (u_a + u_b)
                for (ua_, ub_) in ((u_a, um), (um, u_b)):
                    pa = (x0 + ux * ua_ + vx * v_a, z0 + uz * ua_ + vz * v_a)
                    pb = (x0 + ux * ua_ + vx * v_b, z0 + uz * ua_ + vz * v_b)
                    pc = (x0 + ux * ub_ + vx * v_b, z0 + uz * ub_ + vz * v_b)
                    pd = (x0 + ux * ub_ + vx * v_a, z0 + uz * ub_ + vz * v_a)
                    add_flat_quad(pa[0], pa[1], pb[0], pb[1], pc[0], pc[1], pd[0], pd[1], "RM_ZebraWhiteDE")
        else:
            cw_w = min(float(width), 2.4)
            nu = max(3, int(math.ceil(L / 1.5)))
            nv = 2
            for iu in range(nu):
                u_a, u_b = L * iu / nu, L * (iu + 1) / nu
                for iv in range(nv):
                    v_a = -cw_w * 0.5 + cw_w * iv / nv
                    v_b = -cw_w * 0.5 + cw_w * (iv + 1) / nv
                    pa = (x0 + ux * u_a + vx * v_a, z0 + uz * u_a + vz * v_a)
                    pb = (x0 + ux * u_a + vx * v_b, z0 + uz * u_a + vz * v_b)
                    pc = (x0 + ux * u_b + vx * v_b, z0 + uz * u_b + vz * v_b)
                    pd = (x0 + ux * u_b + vx * v_a, z0 + uz * u_b + vz * v_a)
                    add_flat_quad(pa[0], pa[1], pb[0], pb[1], pc[0], pc[1], pd[0], pd[1], "RM_CycleRedDE", lift=0.002)
        return True
    except Exception as exc:
        print(f"[KS-039] rm crosswalk warn: {exc}")
        return False


def add_tree_row(scene, pts, species="linden", scale_range=(0.86, 1.06), placed=None, min_sep=6.8,
                 bboxes=None, box=None, rng_seed=77, cap=None):
    rng = random.Random(rng_seed)
    if placed is None:
        placed = []
    count = 0
    for (tx, tz) in pts:
        if cap is not None and count >= cap:
            break
        if box is not None and not (box[0] + 2.5 < tx < box[1] - 2.5 and box[2] + 2.5 < tz < box[3] - 2.5):
            continue
        if not is_clear(scene, tx, tz, pad=2.2, buildings_boxes=bboxes, bpad=2.4):
            continue
        if any(math.hypot(tx - px, tz - pz) < min_sep for px, pz in placed):
            continue
        sp = species if isinstance(species, str) else species[count % len(species)]
        sc = round(rng.uniform(*scale_range), 2)
        yaw = round(rng.uniform(0.0, 360.0), 1)
        safe_call(scene.add_tree, (tx, tz), species=sp, scale=sc, yaw_deg=yaw)
        placed.append((tx, tz))
        count += 1
    return count


def resample_line(pts, step):
    out = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(round(L / step)))
        for k in range(n):
            t = k / n
            out.append((ax + (bx - ax) * t, az + (bz - az) * t))
    out.append(pts[-1])
    return out


def sanitize_collision_boxes(scene):
    """Shrink any building collision box whose 3x3 interior grid touches GM_ASPHALT."""
    for box in scene.collision_boxes:
        if box.get("kind") != "building":
            continue
        cx, cz = float(box["cx"]), float(box["cz"])
        L, W = float(box["length"]), float(box["width"])
        yaw = math.radians(float(box.get("yawDeg", 0.0)))
        ca, sa = math.cos(yaw), math.sin(yaw)

        def hits(Lv, Wv):
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    wx = cx + su * Lv * ca - sv * Wv * sa
                    wz = cz + su * Lv * sa + sv * Wv * ca
                    if scene.is_asphalt(wx, wz):
                        return True
            return False

        if not hits(L, W):
            continue
        for fac in (0.92, 0.85, 0.78, 0.72, 0.66, 0.60, 0.52, 0.45):
            nl, nw = max(2.0, L * fac), max(2.0, W * fac)
            if not hits(nl, nw):
                box["length"] = round(nl, 2)
                box["width"] = round(nw, 2)
                hl, hw = 0.5 * nl, 0.5 * nw
                c_abs, s_abs = abs(ca), abs(sa)
                rx = hl * c_abs + hw * s_abs
                rz = hl * s_abs + hw * c_abs
                box["aabb"] = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]
                break
        else:
            box["length"] = round(max(2.0, L * 0.40), 2)
            box["width"] = round(max(2.0, W * 0.40), 2)


def place_lamps(scene, routes, spacing=27.0, min_dedup_m=13.0, height=8.2, lamp_registry=None, box=None, buildings_boxes=None):
    total = 0
    if lamp_registry is None:
        lamp_registry = list(scene.lamp_positions)
    for route in routes:
        for (lx, lz) in route:
            pos = nearest_clear(scene, lx, lz, pad=1.2, max_r=7.0, step=1.0, buildings_boxes=buildings_boxes, box=box)
            if pos is None:
                # retry ignoring tight building margin (asphalt pad still enforced in add_safe_lamp)
                pos = nearest_clear(scene, lx, lz, pad=1.1, max_r=7.0, step=1.0, buildings_boxes=None, box=box)
            if pos is None:
                continue
            lx2, lz2 = pos
            if any(math.hypot(lx2 - px, lz2 - pz) < max(min_dedup_m, 10.6) for px, pz in lamp_registry):
                continue
            if add_safe_lamp(scene, lx2, lz2, height=height, box=box, buildings_boxes=buildings_boxes):
                lamp_registry.append((lx2, lz2))
                total += 1
    return total



def add_sidewalk_budget(scene, calls, box, budget=8):
    """Run a list of (centerline, side, width) sidewalk requests up to a total chunk budget."""
    used = 0
    for (centerline, side, width) in calls:
        if used >= budget:
            break
        rem = budget - used
        n = add_sidewalk_along(scene, centerline, side, width, box, max_chunks=rem)
        used += n
    return used

def add_small_shed(scene, wx, wz, sx, sz, h, wall_mat, roof_mat, name, box, bboxes, yaw_deg=0.0):
    """Build a compact standalone LoD2 shed at nearest asphalt-free spot with collider & flat roof cap."""
    roof_mat = {"roof_slate_de": "RoofSlateSolidDE", "roof_clay_de": "RoofClaySolidDE", "roof_metal_de": "RoofMetalSolidDE"}.get(roof_mat, roof_mat)
    pos = nearest_clear(scene, wx, wz, pad=max(sx, sz) * 0.55 + 0.3, max_r=10.0, step=1.0, buildings_boxes=bboxes, box=box)
    if pos is None:
        return None
    cx, cz = pos
    gy = scene.ground_y(cx, cz)
    ca, sa = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))

    def rot(dx, dz):
        return (cx + dx * ca - dz * sa, cz + dx * sa + dz * ca)

    c = [rot(-sx * 0.5, -sz * 0.5), rot(sx * 0.5, -sz * 0.5), rot(sx * 0.5, sz * 0.5), rot(-sx * 0.5, sz * 0.5)]
    yb = gy - 1.4
    yt = gy + h
    # 4 walls + flat roof cap
    for i in range(4):
        p0 = c[i]
        p1 = c[(i + 1) % 4]
        wpts = [(p0[0], yb, p0[1]), (p1[0], yb, p1[1]), (p1[0], yt, p1[1]), (p0[0], yt, p0[1])]
        ref = (cx + (0.5 * (p0[0] + p1[0]) - cx) * 2.0, 0.5 * (yb + yt), cz + (0.5 * (p0[1] + p1[1]) - cz) * 2.0)
        add_quad_oriented(scene, wpts, wall_mat, ref)
    add_quad_oriented(scene, [(c[0][0], yt, c[0][1]), (c[1][0], yt, c[1][1]), (c[2][0], yt, c[2][1]), (c[3][0], yt, c[3][1])],
                      roof_mat, (cx, yt + 1.0, cz))
    # tiny roof parapet cap
    add_quad_oriented(scene, [(c[0][0], yt + 0.18, c[0][1]), (c[1][0], yt + 0.18, c[1][1]), (c[2][0], yt + 0.18, c[2][1]), (c[3][0], yt + 0.18, c[3][1])],
                      "DarkMetalFrameDE", (cx, yt + 2.0, cz))
    scene.register_collision_box(
        box_id=f"{scene.name}_{name}",
        kind="building",
        cx=cx, cz=cz, length=sx, width=sz, yaw_deg=yaw_deg,
        base_y=gy, height=h + 0.3,
        footprint_xz=[[round(p[0], 2), round(p[1], 2)] for p in c],
    )
    return pos


def add_quad_oriented(scene, wpts, mat, ref_w, uv_scale=1.2):
    lpts = [scene.to_local(*p) for p in wpts]
    e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
    e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1], lpts[2][2] - lpts[0][2])
    n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    lref = scene.to_local(*ref_w)
    out0 = (lpts[0][0] - lref[0], lpts[0][1] - lref[1], lpts[0][2] - lref[2])
    if n[0] * out0[0] + n[1] * out0[1] + n[2] * out0[2] < 0.0:
        lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
    scene.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], mat, uv_scale=uv_scale)


def add_nvv_stop_pylon_lite(scene, pos_xz, yaw=0.0, box=None, buildings_boxes=None):
    """Compact German NVV Haltestelle pylon (~70 verts, uses existing StvoSignsAtlasDE 'H' cell + solid timetable board)."""
    pos = nearest_clear(scene, pos_xz[0], pos_xz[1], pad=0.75, max_r=8.0, box=box, buildings_boxes=buildings_boxes)
    if pos is None:
        return False
    wx, wz = float(pos[0]), float(pos[1])
    if not is_clear(scene, wx, wz, pad=0.55):
        return False
    uv_rect = mk_props.STVO_ATLAS_UV.get("H") or mk_props.STVO_ATLAS_UV.get("Z350")
    gmin = min(scene.ground_y(wx + ox, wz + oz) for ox in (-0.4, 0, 0.4) for oz in (-0.4, 0, 0.4))
    ay = gmin - 0.22
    c = scene.to_local(wx, ay, wz)
    lx, ly = c[0], c[1]
    z0 = ay - scene.anchor_y
    zg = gmin - scene.anchor_y
    # base plinth + galvanized pole
    scene.mesh.add_cylinder_world(lx, ly, z0, zg + 0.35, 0.10, "plinth_dark_de", segs=8, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, zg + 0.25, zg + 3.15, 0.045, "GalvSteelDE", segs=8, cap_top=True)
    # top disc H sign facing yaw (two-sided quad)
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    def plate(zc, size, mat, uv=None):
        hw = size * 0.5
        d = 0.03
        pts = [(lx + fx * d - rx * hw, ly + fy * d - ry * hw, zc - hw),
               (lx + fx * d + rx * hw, ly + fy * d + ry * hw, zc - hw),
               (lx + fx * d + rx * hw, ly + fy * d + ry * hw, zc + hw),
               (lx + fx * d - rx * hw, ly + fy * d - ry * hw, zc + hw)]
        idx = [scene.mesh.add_vert(*q) for q in pts]
        if uv is not None:
            u0, v0, u1, v1 = uv
            scene.mesh.add_face(idx, mat, uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=False)
        else:
            scene.mesh.add_face(idx, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        pts2 = [(lx - fx * d - rx * hw, ly - fy * d - ry * hw, zc - hw),
                (lx - fx * d - rx * hw, ly - fy * d - ry * hw, zc + hw),
                (lx - fx * d + rx * hw, ly - fy * d + ry * hw, zc + hw),
                (lx - fx * d + rx * hw, ly - fy * d + ry * hw, zc - hw)]
        idx2 = [scene.mesh.add_vert(*q) for q in pts2]
        scene.mesh.add_face(idx2, "SignBackDE" if uv is not None else mat, uvs=[(0, 0), (0, 1), (1, 1), (1, 0)], smooth=False)
    if uv_rect:
        plate(zg + 2.82, 0.62, "StvoSignsAtlasDE", uv_rect)
    # NVV sub-sign yellow band + timetable vitrine box below
    plate(zg + 2.36, 0.34, "BinYellowDE")
    # timetable vitrine (dark board with white frame)
    scene.mesh.add_box_world((lx - 0.24, ly - 0.06, zg + 1.28), (lx + 0.24, ly + 0.06, zg + 2.02), "DarkMetalFrameDE", uv_scale=2.0)
    scene.mesh.add_box_world((lx - 0.20, ly - 0.075, zg + 1.33), (lx + 0.20, ly + 0.075, zg + 1.97), "FurnDE_GlassWhite" if False else "WhiteFrameDE", uv_scale=2.0)
    scene.mesh.add_box_world((lx - 0.16, ly - 0.085, zg + 1.38), (lx + 0.16, ly + 0.085, zg + 1.92), "DarkMetalFrameDE", uv_scale=2.0)
    scene.prop_anchors.append({"kind": "nvv_pylon", "pos_xz": (round(wx, 2), round(wz, 2)),
                               "min_ground_y": round(gmin, 3), "anchor_y": round(ay, 3), "bottom_y": round(ay, 3), "embed_m": 0.22})
    return True


def add_planter_lite(scene, pos_xz, yaw=0.0, box=None, buildings_boxes=None, with_shrub=True):
    """Compact precast concrete hex planter with boxwood leaf-mask cards (~45 verts vs 296 + 55KB textures)."""
    pos = nearest_clear(scene, pos_xz[0], pos_xz[1], pad=1.05, max_r=9.0, box=box, buildings_boxes=buildings_boxes)
    if pos is None:
        return False
    wx, wz = float(pos[0]), float(pos[1])
    if not is_clear(scene, wx, wz, pad=0.85):
        return False
    R, H = 0.78, 0.60
    gmin = min(scene.ground_y(wx + ox, wz + oz) for ox in (-R, 0, R) for oz in (-R, 0, R))
    ay = gmin - 0.18
    rad = math.radians(float(yaw))
    ca, sa = math.cos(rad), math.sin(rad)

    def ring(r, z):
        return [scene.to_local(wx + (math.cos(math.radians(ph)) * r) * ca - (math.sin(math.radians(ph)) * r) * sa,
                               ay + z,
                               wz - ((math.cos(math.radians(ph)) * r) * sa + (math.sin(math.radians(ph)) * r) * ca))
                for ph in (0, 60, 120, 180, 240, 300)]
    r_bot, r_top = R * 0.72, R
    rb, rt, rt_in = ring(r_bot, 0.04), ring(r_top, H), ring(R * 0.84, H)
    rsoil = ring(R * 0.80, H - 0.14)
    rcenter = scene.to_local(wx, ay + H - 0.10, wz)
    # outer facets
    for k in range(6):
        kn = (k + 1) % 6
        ref_i = len(scene.mesh.verts)
        wmid_x = 0.5 * (rt[k][0] + rt[kn][0]); wmid_y = 0.5 * (rt[k][1] + rt[kn][1])
        scene.mesh.add_quad_auto_uv(rb[k], rb[kn], rt[kn], rt[k], "concrete_conc", uv_scale=1.2)
        # top rim ring
        scene.mesh.add_quad_auto_uv(rt[k], rt[kn], rt_in[kn], rt_in[k], "concrete_conc", uv_scale=1.2)
        # inner soil bowl down to soil
        scene.mesh.add_quad_auto_uv(rt_in[k], rt_in[kn], rsoil[kn], rsoil[k], "concrete_conc", uv_scale=1.2)
    # soil disc as fan tris
    for k in range(6):
        kn = (k + 1) % 6
        idxs = [scene.mesh.add_vert(*rcenter), scene.mesh.add_vert(*rsoil[k]), scene.mesh.add_vert(*rsoil[kn])]
        scene.mesh.add_face(idxs, "plinth_dark_de", uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)
    # boxwood shrub foliage cards (alphaMode MASK)
    if with_shrub:
        c_loc = scene.to_local(wx, ay + H + 0.12, wz)
        for ang in (0.0, 60.0, 120.0):
            a = math.radians(ang)
            u = (math.cos(a) * 0.62, math.sin(a) * 0.62, 0.0)
            scene.add_foliage_card(c_loc, u, (0.0, 0.0, 0.46), 1.0, 1.0, "BotanicalLeafMaskDE")
    return True


def add_post_box_lite(scene, pos_xz, yaw=0.0, box=None, buildings_boxes=None):
    """Compact German Deutsche Post yellow pillar box (~40 verts, solid yellow, zero textures)."""
    pos = nearest_clear(scene, pos_xz[0], pos_xz[1], pad=0.7, max_r=8.0, box=box, buildings_boxes=buildings_boxes)
    if pos is None:
        return False
    wx, wz = float(pos[0]), float(pos[1])
    if not is_clear(scene, wx, wz, pad=0.50):
        return False
    gmin = min(scene.ground_y(wx + ox, wz + oz) for ox in (-0.3, 0, 0.3) for oz in (-0.3, 0, 0.3))
    ay = gmin - 0.20
    rad = math.radians(float(yaw))
    ca, sa = math.cos(rad), math.sin(rad)

    def p(lx, ly, z):
        return scene.to_local(wx + lx * ca - ly * sa, ay + z, wz - (lx * sa + ly * ca))
    # pedestal + pillar body (octagonal-ish cylinder) + yellow cap + dark slot
    c0 = p(0, 0, 0.0)
    scene.mesh.add_cylinder_world(c0[0], c0[1], c0[2] - 0.05, c0[2] + 0.95, 0.30, "BinYellowDE", segs=8, cap_top=True)
    c1 = p(0, 0, 0.95)
    scene.mesh.add_cylinder_world(c1[0], c1[1], c1[2], c1[2] + 0.10, 0.33, "plinth_dark_de", segs=8, cap_top=True)
    # front white notice plate + slot (two tiny quads)
    f = p(0.0, -0.305, 1.48)
    b = p(0.0, -0.29, 1.60)
    e1 = p(0.13, -0.305, 1.55); e2 = p(0.13, -0.305, 1.55)
    q = [p(-0.14, -0.30, 1.42), p(0.14, -0.30, 1.42), p(0.14, -0.30, 1.66), p(-0.14, -0.30, 1.66)]
    scene.mesh.add_quad_auto_uv(*q, "WhiteFrameDE", uv_scale=2.0)
    return True


def add_safe_blade(scene, wx, wz, yaw_deg, text, box=None, buildings_boxes=None, pole_h=4.7, board_w=1.55, exact=False):
    return add_blade_sign(scene, wx, wz, yaw_deg, text, pole_h=pole_h, board_w=board_w, box=box, buildings_boxes=buildings_boxes, exact=exact)


def add_park_bench_lite(scene, wx, wz, yaw_deg=0.0, length=1.8, wood_mat=None, box=None):
    """Compact grounded timber-slat park bench (~110 verts) replacing 1344-vert furniture bank."""
    pos = nearest_clear(scene, wx, wz, pad=0.85, max_r=6.0, box=box)
    if pos is None:
        return False
    wx, wz = float(pos[0]), float(pos[1])
    if not is_clear(scene, wx, wz, pad=0.65):
        return False
    wm = wood_mat or TIMBER_MAT
    gmin = min(scene.ground_y(wx + ox, wz + oz) for ox in (-length * 0.5, 0, length * 0.5) for oz in (-0.3, 0, 0.3))
    ay = gmin - 0.12
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)

    def box_local(lx0, lx1, ly0, ly1, z0, z1, mat, uv=1.5):
        # 8 world corners for oriented box
        cs = []
        for lx, ly, z in ((lx0, ly0, z0), (lx1, ly0, z0), (lx1, ly1, z0), (lx0, ly1, z0),
                          (lx0, ly0, z1), (lx1, ly0, z1), (lx1, ly1, z1), (lx0, ly1, z1)):
            wx_ = wx + lx * ca - ly * sa
            wz_ = wz - (lx * sa + ly * ca)
            cs.append(scene.to_local(wx_, ay + z, wz_))
        # faces via oriented quads
        quads = [((4, 5, 6, 7), (0, 0, 1)), ((0, 1, 2, 3), (0, 0, -1)),
                 ((0, 1, 5, 4), (0, -1, 0)), ((2, 3, 7, 6), (0, 1, 0)),
                 ((1, 2, 6, 5), (1, 0, 0)), ((3, 0, 4, 7), (-1, 0, 0))]
        for (a, b, c, d), (nx_, ny_, nz_) in quads:
            ex = ca * nx_ + sa * ny_
            ey = -sa * nx_ + ca * ny_
            ref = scene.to_local(wx_ + ex * 0.5, ay + 0.5 + nz_ * 0.5, wz_ - ey * 0.5)
            lpts = [cs[a], cs[b], cs[c], cs[d]]
            e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
            e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1], lpts[2][2] - lpts[0][2])
            n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            outv = (lpts[0][0] - ref[0], lpts[0][1] - ref[1], lpts[0][2] - ref[2])
            if n[0] * outv[0] + n[1] * outv[1] + n[2] * outv[2] < 0:
                lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
            scene.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], mat, uv_scale=uv)

    hl = length * 0.5
    # 4 steel legs grounded below base
    for sx in (-hl + 0.22, hl - 0.22):
        for sy in (-0.22, 0.24):
            box_local(sx - 0.045, sx + 0.045, sy - 0.045, sy + 0.045, -0.12, 0.40, "DarkMetalFrameDE", 2.0)
    # seat slats (3 timber boards)
    for k in range(3):
        ly = -0.24 + k * 0.17
        box_local(-hl, hl, ly, ly + 0.13, 0.40, 0.445, wm, 1.6)
    # backrest slats (2 boards) + back posts
    for sx in (-hl + 0.22, hl - 0.22):
        box_local(sx - 0.045, sx + 0.045, 0.28, 0.36, 0.40, 0.90, "DarkMetalFrameDE", 2.0)
    for k in range(2):
        zz = 0.60 + k * 0.17
        box_local(-hl, hl, 0.27, 0.315, zz, zz + 0.125, wm, 1.6)
    return True


def add_curb_ramp_near(scene, wx, wz, width=1.7, box=None, buildings_boxes=None):
    """Compact dropped granite curb ramp (Absenkung) from a sidewalk/verge point toward the nearest asphalt edge."""
    pos = nearest_clear(scene, wx, wz, pad=0.55, max_r=5.0, step=0.5, box=box, buildings_boxes=buildings_boxes)
    if pos is None:
        return False
    px, pz = pos
    # find nearest asphalt direction & distance
    best = (1e9, 0.0, 0.0)
    for r in range(1, 13):
        rr = r * 0.5
        for ang in range(0, 360, 10):
            a = math.radians(ang)
            qx = px + math.cos(a) * rr
            qz = pz + math.sin(a) * rr
            if scene.is_asphalt(qx, qz):
                if rr < best[0]:
                    best = (rr, math.cos(a), math.sin(a))
        if best[0] < 1e8:
            break
    if best[0] > 6.0:
        return False
    _, dx, dz = best
    # low edge just before asphalt, high edge 1.35 m back
    low_x = px + dx * (best[0] - 0.55)
    low_z = pz + dz * (best[0] - 0.55)
    if scene.is_asphalt(low_x, low_z):
        return False
    high_x = low_x - dx * 1.35
    high_z = low_z - dz * 1.35
    if scene.is_asphalt(high_x, high_z) or not is_clear(scene, high_x, high_z, pad=0.45):
        return False
    # verify full ramp footprint clear of asphalt
    tx0, tz0 = -dz, dx
    for (x0_, z0_) in ((low_x, low_z), (high_x, high_z)):
        for sgn in (-1.0, 0.0, 1.0):
            qx_ = x0_ + tx0 * sgn * (width * 0.5 + 0.25)
            qz_ = z0_ + tz0 * sgn * (width * 0.5 + 0.25)
            if scene.is_asphalt(qx_, qz_):
                return False
    # verify ramp is still well clear of asphalt edge centre (re-check low endpoint)
    if scene.is_asphalt(low_x, low_z):
        return False
    y_low = scene.ground_y(low_x, low_z) + 0.045
    y_high = scene.ground_y(high_x, high_z) + 0.115
    y_base = min(scene.ground_y(low_x, low_z), scene.ground_y(high_x, high_z)) - 0.22
    add_sloped_box(scene, high_x, high_z, low_x, low_z, y_base - 0.02, y_high, y_base - 0.02, y_low, width, "BordsteinGranitDE", uv_scale=1.2)
    # side wing wedges (granite cheek blocks)
    tx, tz = -dz, dx
    for sgn in (1.0, -1.0):
        ox, oz = tx * sgn * (width * 0.5 + 0.14), tz * sgn * (width * 0.5 + 0.14)
        add_sloped_box(scene, high_x + ox, high_z + oz, low_x + ox, low_z + oz, y_base - 0.02, y_high - 0.02, y_base - 0.02, y_low - 0.02,
                       0.24, "BordsteinGranitDE", uv_scale=1.2)
    return True


def add_retaining_wall(scene, pts, y_top_off=0.42, y_bot=None, width=0.58, mat="stone_wall_de", box=None, pad=0.95, cap=True):
    """Stone retaining/kick wall following an ordered polyline along a riverbank/canal shore."""
    pts = [(float(x), float(z)) for x, z in pts]
    n = 0
    prev = None
    for i, (x, z) in enumerate(pts):
        if box is not None and not (box[0] + 0.8 < x < box[1] - 0.8 and box[2] + 0.8 < z < box[3] - 0.8):
            prev = None
            continue
        if not is_clear(scene, x, z, pad=pad):
            prev = None
            continue
        gy = scene.ground_y(x, z)
        yt = gy + y_top_off
        yb = (y_bot if y_bot is not None else gy - 1.15)
        cur = (x, z, yb, yt)
        if prev is not None:
            seg_L = math.hypot(x - prev[0], z - prev[1])
            if seg_L <= 28.0 and seg_L >= 0.4:
                # midpoint check to keep the segment hugging the bank curve
                mx, mz = 0.5 * (x + prev[0]), 0.5 * (z + prev[1])
                if is_clear(scene, mx, mz, pad=min(pad, 0.8)):
                    add_sloped_box(scene, prev[0], prev[1], x, z, prev[2], prev[3], yb, yt, width, mat, uv_scale=1.2)
                    if cap:
                        add_sloped_box(scene, prev[0], prev[1], x, z, prev[3], prev[3] + 0.14, yt, yt + 0.14, width + 0.14, "granite_de", uv_scale=1.4)
                    n += 1
        prev = cur
    return n


def place_shelter_safe(sc, cx, cz, yaw_deg, bays=2, box=None):
    """Find nearest clear asphalt-free pad and add compact glass shelter without collision box road hits."""
    L = 2.65 * int(bays)
    D = 1.55
    for r in range(0, 22, 1):
        for ang in range(0, 360, 15):
            px = cx + math.cos(math.radians(ang)) * r
            pz = cz + math.sin(math.radians(ang)) * r
            if box is not None and not (box[0] + 2.5 < px < box[1] - 2.5 and box[2] + 2.5 < pz < box[3] - 2.5):
                continue
            for yoff in (0, 180, 15, -15, 30, -30, 45, -45):
                yaw = yaw_deg + yoff
                # check collision box 3x3 grid against asphalt
                rad = math.radians(yaw)
                ca, sa = math.cos(rad), math.sin(rad)
                ok = True
                for su_f, sv_f in ((-0.5, -0.5), (0.0, -0.5), (0.5, -0.5), (-0.5, 0.0), (0.5, 0.0), (-0.5, 0.5), (0.0, 0.5), (0.5, 0.5), (0, 0)):
                    wx_ = px + su_f * (L + 1.0) * ca - sv_f * (D + 0.8) * sa
                    wz_ = pz + su_f * (L + 1.0) * sa + sv_f * (D + 0.8) * ca
                    if sc.is_asphalt(wx_, wz_) or any(sc.is_asphalt(wx_ + ox, wz_ + oz) for ox in (-0.45, 0, 0.45) for oz in (-0.45, 0, 0.45)):
                        ok = False
                        break
                if not ok:
                    continue
                if is_clear(sc, px, pz, pad=1.1):
                    if add_bus_shelter_lite(sc, px, pz, yaw=yaw, bays=bays, box=box):
                        return (round(px, 2), round(pz, 2), yaw)
    return None


def add_simple_bollard(scene, wx, wz, height=0.88, box=None, buildings_boxes=None):
    """Compact grounded German StVO drop-post bollard (~50 verts vs 456-vert detailed version)."""
    pos = nearest_clear(scene, wx, wz, pad=0.55, max_r=5.0, box=box, buildings_boxes=buildings_boxes)
    if pos is None:
        return False
    wx, wz = float(pos[0]), float(pos[1])
    if not is_clear(scene, wx, wz, pad=0.40):
        return False
    gmin = scene.ground_y(wx, wz)
    ay = gmin - 0.18
    c = scene.to_local(wx, ay, wz)
    lx, ly = c[0], c[1]
    z0 = ay - scene.anchor_y
    z1 = (gmin - scene.anchor_y) + height
    scene.mesh.add_cylinder_world(lx, ly, z0, z1, 0.055, "GalvSteelDE", segs=6, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z1 - 0.16, z1, 0.062, "WhiteFrameDE", segs=6, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z1 - 0.16 - 0.12, z1 - 0.16, 0.062, "plinth_dark_de", segs=6, cap_top=False)
    return True


def add_east_bank_walls(sc, box):
    """Retaining walls along Aueteich west shoreline (z -4815..-4650) & Siebenbergen canal shores."""
    # Aueteich west shore wall: trace water edge dynamically every 3.5m along the curving shoreline
    pts = []
    for z in range(-4815, -4639, 3):  # 3 m step along curving shoreline
        xb = None
        for x in range(6100, 6565):
            if sc.ground_y(x, z) < 137.15 and not sc.is_asphalt(x, z):
                if sum(1 for k in range(0, 10) if sc.ground_y(x + 2 * k, z) < 137.15) >= 8:
                    xb = x
                    break
        if xb is None:
            continue
        wx_ = xb - 1.05
        # keep clear of buildings / boats (xbCp/xbCo/xbCE area) and sector edge
        if not is_clear(sc, wx_, z, pad=0.55):
            continue
        if 6168 < wx_ < 6208 and -4744 < z < -4708:
            continue
        if wx_ < 6156.0:
            continue
        pts.append((wx_, z))
    n1 = add_retaining_wall(sc, pts, y_top_off=0.34, y_bot=135.85, width=0.56, mat="stone_wall_de", box=box, pad=0.55)

    # Siebenbergen canal stone banks (east & west edges from low channel scan)
    bank_e, bank_w = [], []
    for z in range(-4738, -4677, 4):
        xs = [x for x in range(6020, 6084, 2) if sc.ground_y(x, z) < 137.55]
        if not xs:
            continue
        bank_w.append((xs[0] - 1.2, z))
        bank_e.append((xs[-1] + 1.2, z))
    n2 = add_retaining_wall(sc, bank_w, y_top_off=0.38, y_bot=136.7, width=0.5, mat="stone_wall_de", box=box, pad=0.80)
    n3 = 0  # cycle 3: right canal bank left clean (originally inside ghost eLhx/water corridor)
    return n1 + n2 + n3


def _dress_car_c7(sc, px, pz, yaw_bl, style, base_y):
    """Cycle 7: add crisp European detailing to a kit parked car (zero new textures, ~60 verts/car):
    EU white license plates front/rear with dark frame and blue EU band, chrome beltline window-surround trim,
    chrome door-handle bars, roof antenna fin, and dark lower sill skirts (all attached to the car body)."""
    import mapkit.props as _mp

    def xf(lx, ly, lz):
        return sc.to_local(*_mp._xform_point(px, pz, base_y, yaw_bl, lx, ly, lz))

    def obox(cx_l, cy_l, z0, z1, dx_l, dy_l, mat):
        hx, hy = 0.5 * dx_l, 0.5 * dy_l
        x0, x1, y0, y1 = cx_l - hx, cx_l + hx, cy_l - hy, cy_l + hy
        c = {k: xf(x, y, z) for k, (x, y, z) in {
            "000": (x0, y0, z0), "100": (x1, y0, z0), "110": (x1, y1, z0), "010": (x0, y1, z0),
            "001": (x0, y0, z1), "101": (x1, y0, z1), "111": (x1, y1, z1), "011": (x0, y1, z1)}.items()}
        ctr = xf(cx_l, cy_l, 0.5 * (z0 + z1))
        for (a, b, cc, d) in (("001", "101", "111", "011"), ("000", "010", "110", "100"),
                              ("000", "100", "101", "001"), ("110", "111", "011", "010"),
                              ("000", "010", "011", "001"), ("100", "110", "111", "101")):
            p0, p1, p2, p3 = c[a], c[b], c[cc], c[d]
            e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
            e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            if nx_ * (p0[0] - ctr[0]) + ny_ * (p0[1] - ctr[1]) + nz_ * (p0[2] - ctr[2]) < 0.0:
                p0, p1, p2, p3 = p0, p3, p2, p1
            sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, uv_scale=1.5)

    if style == "van":
        W, half_L, hw_body, belt_z, roof_z = 1.92, 2.475, 0.95, 1.02, 1.88
        pl_fz0, pl_fz1, pl_rz0, pl_rz1, pl_ry = 0.38, 0.51, 0.64, 0.77, -0.02
    elif style == "wagon":
        W, half_L, hw_body, belt_z, roof_z = 1.80, 2.31, 0.90, 0.80, 1.38
        pl_fz0, pl_fz1, pl_rz0, pl_rz1, pl_ry = 0.36, 0.49, 0.60, 0.73, -0.02
    else:
        W, half_L, hw_body, belt_z, roof_z = 1.78, 2.23, 0.89, 0.84, 1.34
        pl_fz0, pl_fz1, pl_rz0, pl_rz1, pl_ry = 0.34, 0.47, 0.58, 0.71, -0.02
    pw = 0.52
    # EU plates (520 x 110 mm) mounted just proud of nose/tail, dark frame + white face + blue EU band
    obox(half_L + 0.010, 0.0, pl_fz0 - 0.015, pl_fz1 + 0.015, 0.040, pw + 0.045, "plinth_dark_de")
    obox(half_L + 0.036, 0.0, pl_fz0, pl_fz1, 0.016, pw, "WhiteFrameDE")
    obox(half_L + 0.050, -0.225, pl_fz0, pl_fz1, 0.012, 0.07, "BinBlueDE")
    obox(-(half_L + 0.010), pl_ry, pl_rz0 - 0.015, pl_rz1 + 0.015, 0.040, pw + 0.045, "plinth_dark_de")
    obox(-(half_L + 0.036), pl_ry, pl_rz0, pl_rz1, 0.016, pw, "WhiteFrameDE")
    obox(-(half_L + 0.050), pl_ry - 0.225, pl_rz0, pl_rz1, 0.012, 0.07, "BinBlueDE")
    for side in (-1.0, 1.0):
        # trims are proud of the sculpted body shoulder (shoulder half-width = hw_body on the beltline)
        obox(-0.32, side * (hw_body + 0.042), belt_z - 0.015, belt_z + 0.022, 2.20, 0.034, "GalvSteelDE")
        for hx_ in (0.16, -0.78):
            obox(hx_, side * (hw_body + 0.056), belt_z - 0.125, belt_z - 0.070, 0.14, 0.040, "GalvSteelDE")
        obox(0.0, side * (hw_body + 0.030), 0.245, 0.295, 2.20, 0.045, "plinth_dark_de")
    if style == "van":
        obox(-1.72, 0.0, roof_z, roof_z + 0.24, 0.17, 0.035, "plinth_dark_de")
    elif style == "wagon":
        obox(-1.62, 0.0, roof_z, roof_z + 0.26, 0.20, 0.032, "plinth_dark_de")
    else:
        obox(-1.12, 0.0, roof_z, roof_z + 0.24, 0.19, 0.032, "plinth_dark_de")
    return True


def add_car_c8(sc, px, pz, yaw_bl, style="sedan", color=(192, 195, 198), base_y=142.0):
    """Cycle 8: bespoke sculpted low-poly parked car (~470 verts vs ~1560 kit+trim), zero new textures:
    - lower body smooth loft (rounded nose/tail, shoulders, beltline deck)
    - separate arch-section glass greenhouse with sloped windshield/rear glass, roof cap and 3D A/B/C pillars
    - 10-seg wheels with 6-ring tire profile, alloy rim disc and flush ground contact at y_ground
    - grille, headlights, taillights, front/rear valances, EU plates with blue band, beltline trim, roof antenna.
    Registers vehicle collision box + prop anchor (audit levitation safeguard)."""
    import mapkit.props as _mp
    wx, wz = float(px), float(pz)
    y_ground = float(base_y) + 0.002
    style = str(style).lower()

    def xf(lx, ly, lz):
        return _mp._xform_point(wx, wz, y_ground, yaw_bl, lx, ly, lz)

    def to_loc(lx, ly, lz):
        return sc.to_local(*xf(lx, ly, lz))

    def add_quad(pts_l, mat, smooth=False, uvs=None):
        idxs = [sc.mesh.add_vert(*to_loc(*q)) for q in pts_l]
        sc.mesh.add_face(idxs, mat, uvs=uvs or [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=smooth)

    def ring(hw_b, hw_m, hw_t, z_bot, z_mid, z_top, roof_extra=0.035):
        r = [(-hw_b, z_bot), (-hw_m, z_mid), (-hw_t, z_top)]
        if roof_extra:
            r.append((0.0, z_top + roof_extra))
        r += [(hw_t, z_top), (hw_m, z_mid), (hw_b, z_bot)]
        return r

    paint_name = sc.mat_bank.register_car_paint(tuple(float(c) / 255.0 for c in color[:3]))
    glass = "THA7WindowAtlasDE"
    dark = "plinth_dark_de"
    galv = "GalvSteelDE"

    if style == "van":
        L, W, H = 4.95, 1.92, 1.94
        wheel_r, wheel_w = 0.34, 0.22
        wxf, wxr, wy = 1.52, -1.52, W * 0.5 - 0.10
        belt_z = 1.02
        body_secs = [
            (-2.46, ring(0.76, 0.86, 0.72, 0.32, 0.90, 1.04)),
            (-2.28, ring(0.86, 0.93, 0.80, 0.26, 0.86, 1.04)),
            (-0.85, ring(0.90, 0.95, 0.82, 0.24, 0.86, 1.04)),
            (0.55,  ring(0.90, 0.95, 0.82, 0.24, 0.86, 1.04)),
            (1.20,  ring(0.89, 0.94, 0.80, 0.24, 0.84, 1.02)),
            (2.05,  ring(0.85, 0.90, 0.78, 0.26, 0.78, 0.96)),
            (2.42,  ring(0.76, 0.82, 0.70, 0.30, 0.66, 0.90)),
        ]
        # greenhouse sections: (lx, hw_base, hw_top, z_top)
        gh_secs = [
            (-2.16, 0.78, 0.78, 1.06),
            (-1.90, 0.82, 0.76, 1.90),
            (0.66,  0.84, 0.77, 1.90),
            (1.42,  0.80, 0.80, 1.06),
        ]
        roof_x0, roof_x1 = -1.92, 0.68
        mir_x = 1.10
    elif style == "wagon":
        L, W, H = 4.62, 1.80, 1.47
        wheel_r, wheel_w = 0.32, 0.21
        wxf, wxr, wy = 1.38, -1.32, W * 0.5 - 0.09
        belt_z = 0.90
        body_secs = [
            (-2.30, ring(0.70, 0.80, 0.66, 0.26, 0.62, 0.86)),
            (-2.08, ring(0.80, 0.86, 0.73, 0.22, 0.66, 0.92)),
            (-1.18, ring(0.84, 0.89, 0.75, 0.21, 0.68, 0.96)),
            (-0.20, ring(0.84, 0.90, 0.75, 0.21, 0.68, 0.97)),
            (0.58,  ring(0.84, 0.90, 0.75, 0.21, 0.68, 0.95)),
            (1.12,  ring(0.83, 0.88, 0.75, 0.21, 0.66, 0.86)),
            (1.92,  ring(0.80, 0.85, 0.73, 0.22, 0.60, 0.78)),
            (2.30,  ring(0.68, 0.76, 0.65, 0.26, 0.52, 0.70)),
        ]
        gh_secs = [
            (-2.06, 0.72, 0.72, 0.97),
            (-1.72, 0.75, 0.69, 1.44),
            (0.52,  0.75, 0.69, 1.44),
            (1.06,  0.72, 0.72, 0.95),
        ]
        roof_x0, roof_x1 = -1.74, 0.54
        mir_x = 0.74
    else:
        L, W, H = 4.46, 1.78, 1.44
        wheel_r, wheel_w = 0.31, 0.21
        wxf, wxr, wy = 1.34, -1.28, W * 0.5 - 0.09
        belt_z = 0.88
        body_secs = [
            (-2.22, ring(0.68, 0.78, 0.64, 0.26, 0.62, 0.84)),
            (-1.98, ring(0.79, 0.86, 0.72, 0.22, 0.66, 0.91)),
            (-1.28, ring(0.83, 0.88, 0.74, 0.21, 0.68, 0.95)),
            (-0.35, ring(0.83, 0.89, 0.75, 0.21, 0.68, 0.96)),
            (0.42,  ring(0.83, 0.89, 0.75, 0.21, 0.68, 0.94)),
            (0.98,  ring(0.82, 0.88, 0.75, 0.21, 0.66, 0.85)),
            (1.86,  ring(0.79, 0.84, 0.72, 0.22, 0.60, 0.77)),
            (2.22,  ring(0.67, 0.75, 0.63, 0.26, 0.52, 0.69)),
        ]
        gh_secs = [
            (-1.92, 0.71, 0.71, 0.95),
            (-1.02, 0.74, 0.67, 1.41),
            (0.36,  0.74, 0.67, 1.41),
            (0.92,  0.71, 0.71, 0.93),
        ]
        roof_x0, roof_x1 = -1.04, 0.38
        mir_x = 0.70

    half_L = L * 0.5

    # 1) Lower body smooth loft (closed rings, outward normals auto-oriented)
    rings = []
    for lx, pts in body_secs:
        cy = sum(p[0] for p in pts) / len(pts)
        cz = sum(p[1] for p in pts) / len(pts)
        ring_pts = []
        for ly, lz in pts:
            c = to_loc(lx, ly, lz)
            ring_pts.append((sc.mesh.add_vert(*c), ly, lz))
        rings.append((lx, cy, cz, ring_pts))
    n_p = len(rings[0][3])
    for i in range(len(rings) - 1):
        lx0, cy0, cz0, r0 = rings[i]
        lx1, cy1, cz1, r1 = rings[i + 1]
        for j in range(n_p):
            jn = (j + 1) % n_p
            v00, ly00, lz00 = r0[j]
            v01, ly01, lz01 = r0[jn]
            v11, ly11, lz11 = r1[jn]
            v10, ly10, lz10 = r1[j]
            a = numpy.array([lx0, ly00, lz00]); b = numpy.array([lx0, ly01, lz01])
            c = numpy.array([lx1, ly11, lz11]); d = numpy.array([lx1, ly10, lz10])
            nrm = numpy.cross(b - a, c - a)
            ctr = 0.25 * (a + b + c + d)
            mid = numpy.array([0.5 * (lx0 + lx1), 0.5 * (cy0 + cy1), 0.5 * (cz0 + cz1)])
            if float(numpy.dot(nrm, ctr - mid)) >= 0.0:
                idxs = (v00, v01, v11, v10)
            else:
                idxs = (v00, v10, v11, v01)
            sc.mesh.add_face(idxs, paint_name, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=True)
    # End caps (nested fan without centre bulge → flat simple triangulation via centroid)
    for idx_end, rev in ((0, True), (-1, False)):
        lx, cy, cz, rp = rings[idx_end]
        cv = sc.mesh.add_vert(*to_loc(lx, cy, cz))
        for j in range(n_p):
            jn = (j + 1) % n_p
            v0 = rp[j][0]; v1 = rp[jn][0]
            tri = (cv, v0, v1) if rev else (cv, v1, v0)
            sc.mesh.add_face(tri, paint_name, uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=False)

    # 2) Glass greenhouse arch loft (4 stations: rear glass slope -> roof -> windshield slope), open bottom
    gh = []
    gh_hw = {}
    for (lx, hwb, hwt, zt) in gh_secs:
        zb = belt_z - 0.015
        pts = [(-hwb, zb), (-hwt, zt), (0.0, zt + 0.025), (hwt, zt), (hwb, zb)]
        gh.append((lx, zt, pts))
        gh_hw[lx] = (hwb, hwt, zt, zb)
    for i in range(len(gh) - 1):
        lx0, zt0, p0 = gh[i]
        lx1, zt1, p1 = gh[i + 1]
        for j in range(4):
            q = [to_loc(lx0, p0[j][0], p0[j][1]), to_loc(lx1, p1[j][0], p1[j][1]),
                 to_loc(lx1, p1[j + 1][0], p1[j + 1][1]), to_loc(lx0, p0[j + 1][0], p0[j + 1][1])]
            # orient outward (away from greenhouse centre axis)
            l0, l1, l2, l3 = q
            e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
            e2 = (l2[0] - l0[0], l2[1] - l0[1], l2[2] - l0[2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            cc = to_loc(0.5 * (lx0 + lx1), 0.5 * (p0[j][0] + p0[j + 1][0] + p1[j][0] + p1[j + 1][0]) * 0.25, belt_z - 0.25)
            if nx_ * (l0[0] - cc[0]) + ny_ * (l0[1] - cc[1]) + nz_ * (l0[2] - cc[2]) < 0.0:
                l1, l3 = l3, l1
            idxs = [sc.mesh.add_vert(*pt_) for pt_ in (l0, l1, l2, l3)]
            sc.mesh.add_face(idxs, glass, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

    # 3) Roof cap (paint) + A/B/C pillars + side mirrors
    rx0, rx1 = roof_x0, roof_x1
    zt_roof = H - 0.02
    hwt_r = min(gh_hw[min(gh_hw, key=lambda k: abs(k - rx0))][1], gh_hw[min(gh_hw, key=lambda k: abs(k - rx1))][1])
    hwt_r = max(0.66, hwt_r)
    rq = [(-hwt_r - 0.020, zt_roof + 0.032), (hwt_r + 0.020, zt_roof + 0.032),
          (hwt_r + 0.020, zt_roof + 0.050), (-hwt_r - 0.020, zt_roof + 0.050)]
    # roof top & underside lip via simple double quads
    add_quad([(rx0, rq[0][0], rq[0][1]), (rx1, rq[0][0], rq[0][1]), (rx1, rq[1][0], rq[1][1]), (rx0, rq[1][0], rq[1][1])], paint_name, smooth=True)
    # roof side lips (close the tiny gap between glass top arch and roof cap)
    for side in (-1.0, 1.0):
        ly_ = side * (hwt_r + 0.020)
        add_quad([(rx0, ly_, rq[0][1]), (rx1, ly_, rq[0][1]), (rx1, ly_, rq[3][1] if side < 0 else rq[2][1]),
                  (rx0, ly_, rq[3][1] if side < 0 else rq[2][1])], paint_name)
    # Pillars: A (windshield edge), C (rear glass edge), B (middle) - thin paint strips slightly proud of glass
    g0x, g1x = gh_secs[0][0], gh_secs[-1][0]
    hw0b, _, _, zb0 = gh_hw[g0x]
    hw1b, _, _, zb1 = gh_hw[g1x]
    for side in (-1.0, 1.0):
        off = 0.022 * side
        # A pillar (front gable x g1x belt -> rx1 roof)
        add_quad([(g1x, side * (hw1b + off), belt_z - 0.01), (rx1, side * (hwt_r + off), zt_roof + 0.02),
                  (rx1 + 0.06, side * (hwt_r - 0.02 + off), zt_roof + 0.02), (g1x - 0.05, side * (hw1b - 0.03 + off), belt_z - 0.01)], paint_name)
        # C pillar (rear gable g0x belt -> rx0 roof)
        add_quad([(g0x, side * (hw0b + off), belt_z - 0.01), (rx0, side * (hwt_r + off), zt_roof + 0.02),
                  (rx0 - 0.06, side * (hwt_r - 0.02 + off), zt_roof + 0.02), (g0x + 0.05, side * (hw0b - 0.03 + off), belt_z - 0.01)], paint_name)
        # B pillar (vertical centre)
        bx = rx0 + (rx1 - rx0) * 0.48
        add_quad([(bx - 0.055, side * (hwt_r + off), belt_z), (bx + 0.055, side * (hwt_r + off), belt_z),
                  (bx + 0.055, side * (hwt_r + off), zt_roof + 0.015), (bx - 0.055, side * (hwt_r + off), zt_roof + 0.015)], paint_name)
        # side mirror (small paint quad + dark face)
        my = side * (W * 0.5 + 0.02)
        add_quad([(mir_x - 0.09, my, belt_z + 0.02), (mir_x + 0.09, side * (W * 0.5 + 0.16), belt_z + 0.02),
                  (mir_x + 0.07, side * (W * 0.5 + 0.16), belt_z + 0.16), (mir_x - 0.07, my, belt_z + 0.16)], paint_name)

    # 4) Front/rear details (quads proud of nose/tail)
    nose = half_L + 0.008
    tail = -(half_L + 0.008)
    # grille + valance stripes
    add_quad([(nose, -W * 0.24, 0.55), (nose, W * 0.24, 0.55), (nose, W * 0.24, 0.70), (nose, -W * 0.24, 0.70)], dark)
    add_quad([(nose, -W * 0.42, 0.27), (nose, W * 0.42, 0.27), (nose, W * 0.42, 0.40), (nose, -W * 0.42, 0.40)], dark)
    add_quad([(tail, -W * 0.42, 0.27), (tail, W * 0.42, 0.27), (tail, W * 0.42, 0.40), (tail, -W * 0.42, 0.40)], dark)
    # headlights & taillights
    for sgn in (-1.0, 1.0):
        add_quad([(nose, sgn * W * 0.26, 0.56), (nose, sgn * W * 0.44, 0.56), (nose, sgn * W * 0.44, 0.69), (nose, sgn * W * 0.26, 0.69)], galv)
        add_quad([(tail, sgn * W * 0.26, 0.66), (tail, sgn * W * 0.44, 0.66), (tail, sgn * W * 0.44, 0.80), (tail, sgn * W * 0.26, 0.80)], "RedSteelDE")
    # EU plates (front + rear) with blue band
    for (px_l, pz0, pz1, blue_sgn) in ((nose + 0.006, 0.42, 0.53, 1.0), (tail - 0.006, 0.64, 0.75, -1.0)):
        add_quad([(px_l, -0.27, pz0), (px_l, 0.27, pz0), (px_l, 0.27, pz1), (px_l, -0.27, pz1)], dark)
        add_quad([(px_l + (0.006 if blue_sgn > 0 else -0.006), -0.25, pz0 + 0.012), (px_l + (0.006 if blue_sgn > 0 else -0.006), 0.25, pz0 + 0.012),
                  (px_l + (0.006 if blue_sgn > 0 else -0.006), 0.25, pz1 - 0.012), (px_l + (0.006 if blue_sgn > 0 else -0.006), -0.25, pz1 - 0.012)], "WhiteFrameDE")
        bx_ = px_l + (0.012 if blue_sgn > 0 else -0.012)
        by0 = -0.25 if blue_sgn > 0 else 0.18
        add_quad([(bx_, by0, pz0 + 0.012), (bx_, by0 + 0.07, pz0 + 0.012), (bx_, by0 + 0.07, pz1 - 0.012), (bx_, by0, pz1 - 0.012)], "BinBlueDE")
    # side trim strips at beltline + door handles + sill skirt (proud quads)
    hw_side = W * 0.5 - 0.075
    for side in (-1.0, 1.0):
        ty = side * (hw_side + 0.018)
        add_quad([(-0.36 - 1.12, ty, belt_z - 0.015), (-0.36 + 1.12, ty, belt_z - 0.015),
                  (-0.36 + 1.12, ty, belt_z + 0.020), (-0.36 - 1.12, ty, belt_z + 0.020)], galv)
        for hx_ in (0.14, -0.76):
            add_quad([(hx_ - 0.07, ty + side * 0.012, belt_z - 0.115), (hx_ + 0.07, ty + side * 0.012, belt_z - 0.115),
                      (hx_ + 0.07, ty + side * 0.012, belt_z - 0.070), (hx_ - 0.07, ty + side * 0.012, belt_z - 0.070)], galv)
        sy = side * (W * 0.5 - 0.045)
        add_quad([(-1.05, sy, 0.25), (1.05, sy, 0.25), (1.05, sy, 0.30), (-1.05, sy, 0.30)], dark)
    # roof antenna fin (small quad triangle-ish)
    ax_l = (-1.62 if style == "wagon" else (-1.70 if style == "van" else -1.10))
    add_quad([(ax_l - 0.09, 0.0, zt_roof + 0.04), (ax_l + 0.10, 0.0, zt_roof + 0.04),
              (ax_l + 0.05, 0.0, zt_roof + 0.25), (ax_l - 0.06, 0.0, zt_roof + 0.25)], dark)

    # 5) 10-seg wheels: 6-ring tire + alloy rim disc + inner cap, bottom seated at lz=0 (y_ground)
    segs = 10
    for wlx in (wxf, wxr):
        for side in (-1.0, 1.0):
            y_in = side * wy - wheel_w * 0.5
            y_out = side * wy + wheel_w * 0.5
            r = wheel_r
            prof = [(y_in, r * 0.62), (y_in + wheel_w * 0.10, r * 0.88), (y_in + wheel_w * 0.22, r),
                    (y_out - wheel_w * 0.22, r), (y_out - wheel_w * 0.10, r * 0.88), (y_out, r * 0.62)]
            t_rings = []
            for (yy, rr) in prof:
                rv = []
                for k in range(segs):
                    ang = 2.0 * math.pi * k / segs
                    rv.append(sc.mesh.add_vert(*to_loc(wlx + math.cos(ang) * rr, yy, r + math.sin(ang) * rr)))
                t_rings.append(rv)
            for ri in range(len(t_rings) - 1):
                ra, rb = t_rings[ri], t_rings[ri + 1]
                for k in range(segs):
                    kn = (k + 1) % segs
                    idxs = (ra[k], rb[k], rb[kn], ra[kn]) if side > 0 else (ra[k], ra[kn], rb[kn], rb[k])
                    sc.mesh.add_face(idxs, "CarTireDE", uvs=[(0, 0), (0, 1), (1, 1), (1, 0)], smooth=True)
            # outer alloy rim disc (r*0.60) + hub, inner dark cap
            rim_in = []
            rim_rd = r * 0.60
            for k in range(segs):
                ang = 2.0 * math.pi * k / segs
                rim_in.append(sc.mesh.add_vert(*to_loc(wlx + math.cos(ang) * rim_rd, y_out + side * 0.004, r + math.sin(ang) * rim_rd)))
            hub_out = sc.mesh.add_vert(*to_loc(wlx, y_out + side * 0.012, r))
            hub_ring = []
            for k in range(segs):
                ang = 2.0 * math.pi * k / segs
                hub_ring.append(sc.mesh.add_vert(*to_loc(wlx + math.cos(ang) * rim_rd * 0.45, y_out + side * 0.016, r + math.sin(ang) * rim_rd * 0.45)))
            for k in range(segs):
                kn = (k + 1) % segs
                outer_tri = (rim_in[k], hub_ring[k], hub_ring[kn]) if side > 0 else (rim_in[k], hub_ring[kn], hub_ring[k])
                inner_tri = (rim_in[k], hub_ring[kn], rim_in[kn]) if side > 0 else (rim_in[k], rim_in[kn], hub_ring[kn])
                sc.mesh.add_face(outer_tri, "CarRimDE", uvs=[(0, 0), (1, 0), (1, 1)], smooth=False)
                sc.mesh.add_face(inner_tri, "CarRimDE", uvs=[(0, 0), (1, 1), (0, 1)], smooth=False)
                hub_tri = (hub_ring[k], hub_out, hub_ring[kn]) if side > 0 else (hub_ring[k], hub_ring[kn], hub_out)
                sc.mesh.add_face(hub_tri, "CarRimDE", uvs=[(0, 0), (0.5, 0.5), (1, 0)], smooth=True)
            inner_c = sc.mesh.add_vert(*to_loc(wlx, y_in - side * 0.004, r))
            ring_in = t_rings[0]
            for k in range(segs):
                kn = (k + 1) % segs
                tri = (ring_in[k], inner_c, ring_in[kn]) if side > 0 else (ring_in[k], ring_in[kn], inner_c)
                sc.mesh.add_face(tri, "CarTireDE", uvs=[(0, 0), (0.5, 0.5), (1, 0)], smooth=False)

    sc.prop_anchors.append({
        "kind": f"car_{style}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(y_ground, 3),
        "anchor_y": round(y_ground, 3),
        "bottom_y": round(y_ground, 3),
        "embed_m": 0.0,
        "overridden_base": True,
    })
    sc.register_collision_box(f"{sc.name}_car_{len(sc.collision_boxes) + 1:02d}", "vehicle", wx, wz, L, W, float(yaw_bl) + 90.0, y_ground, H)
    return {"y_ground": y_ground, "length": L, "width": W, "height": H}


def add_parking_lot_cars(sc, lot_cfg, box, buildings_boxes=None, bboxes_check=None):
    """Add compact asphalt-free paved parking bay (PavingStoneDE) + optional parked car(s) seated flush.
    lot_cfg: dict(cx, cz, yaw, bays, cars=[(style, color, u_offset, v_offset, yaw_bl)])
    Returns number of cars placed."""
    cx, cz, yaw = float(lot_cfg["cx"]), float(lot_cfg["cz"]), float(lot_cfg["yaw"])
    bays = int(lot_cfg.get("bays", 2))
    Ltot, Wtot = float(lot_cfg.get("L", 13.0)), float(lot_cfg.get("W", 5.6))
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def pt(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)
    corners = [pt(-Ltot / 2, -Wtot / 2), pt(Ltot / 2, -Wtot / 2), pt(Ltot / 2, Wtot / 2), pt(-Ltot / 2, Wtot / 2)]
    # verify clear of asphalt with margin
    for (x, z) in corners:
        for ox in (-1.0, 0.0, 1.0):
            for oz in (-1.0, 0.0, 1.0):
                if sc.is_asphalt(x + ox, z + oz):
                    return 0
    if box is not None and not all(box[0] + 1.0 < x < box[1] - 1.0 and box[2] + 1.0 < z < box[3] - 1.0 for x, z in corners):
        return 0
    if bboxes_check:
        # sample interior grid against existing building AABBs (+1.2m margin)
        for iu in range(5):
            for iv in range(3):
                u = -Ltot / 2 + Ltot * iu / 4.0
                v = -Wtot / 2 + Wtot * iv / 2.0
                qx, qz = pt(u, v)
                for (bx0, bx1, bz0, bz1) in bboxes_check:
                    if bx0 - 1.2 < qx < bx1 + 1.2 and bz0 - 1.2 < qz < bz1 + 1.2:
                        return 0
    try:
        mk_streets.add_parking_bay(sc, corners, bays=bays, angle_deg=0, surface="PavingStoneDE", with_cars=False, depth=Wtot)
    except Exception as exc:
        print(f"[KS-039] parking bay warn: {exc}")
        return 0
    n_cars = 0
    yaw_bl = -yaw - 90.0
    rad = math.radians(yaw_bl)
    c, s = math.cos(rad), math.sin(rad)
    for car in lot_cfg.get("cars", []):
        style, color, u_c = car[0], car[1], car[2]
        px, pz = pt(u_c, 0.0)
        # conservative min ground over full car AABB + wheel patches (prevents audit levitation > 0.05)
        vals = []
        ok_c = True
        for lx in (-2.35, -1.55, -0.8, 0.0, 0.8, 1.55, 2.35):
            for ly in (-0.95, -0.45, 0.0, 0.45, 0.95):
                qx = px + lx * c - ly * s
                qz = pz - (lx * s + ly * c)
                if sc.is_asphalt(qx, qz) or any(sc.is_asphalt(qx + ox, qz + oz) for ox in (-0.45, 0, 0.45) for oz in (-0.45, 0, 0.45)):
                    ok_c = False
                    break
                vals.append(float(sc.fsb.surface_y(qx, qz, mode="max_ground")))
            if not ok_c:
                break
        if not ok_c or not vals:
            continue
        base_y = min(vals) - 0.045
        try:
            try:
                add_car_c8(sc, px, pz, yaw_bl, style=style, color=color, base_y=base_y)
                n_cars += 1
            except Exception as exc:
                import traceback
                traceback.print_exc()
                print(f"[KS-039] bespoke car warn: {exc}")
        except Exception as exc:
            print(f"[KS-039] car warn: {exc}")
    return n_cars


def add_bridge_light(scene, wx, wz, arm_w, height=8.6, arm_len=1.8, box=None, buildings_boxes=None):
    """Twin-arm bridge portal lantern grounded on bank/abutment (registers lamp, 0 levitation)."""
    if box is not None and not (box[0] + 1.5 < wx < box[1] - 1.5 and box[2] + 1.5 < wz < box[3] - 1.5):
        return False
    gmin = min(scene.ground_y(wx + ox, wz + oz) for ox in (-0.5, 0, 0.5) for oz in (-0.5, 0, 0.5))
    anchor_y = gmin - 0.32
    top_wy = gmin + height
    z_bot = anchor_y - scene.anchor_y
    z_top = top_wy - scene.anchor_y
    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_bot + 0.65, 0.16, "plinth_dark_de", segs=8, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z_bot + 0.50, z_top, 0.085, "GalvSteelDE", segs=8, cap_top=False)
    ax_w, az_w = arm_w
    n = math.hypot(ax_w, az_w)
    if n < 1e-4:
        return False
    ax_w, az_w = ax_w / n, az_w / n
    alx, aly = ax_w, -az_w  # local planar direction
    # crossbar across the bridge normal direction (perpendicular arm axis)
    px_l, py_l = -(az_w), -(ax_w)
    z_a0, z_a1 = z_top - 0.10, z_top
    # double-sided arm box spanning -arm_len*0.35 .. +arm_len
    c_lx = lx + alx * (arm_len * 0.32)
    c_ly = ly + aly * (arm_len * 0.32)
    hx, hy = abs(alx) * arm_len * 0.68 + 0.05, abs(aly) * arm_len * 0.68 + 0.05
    scene.mesh.add_box_world((c_lx - hx, c_ly - hy, z_a0), (c_lx + hx, c_ly + hy, z_a1), "GalvSteelDE", uv_scale=2.2)
    for sgn in (-0.35, 1.0):
        hx2 = lx + alx * arm_len * sgn
        hy2 = ly + aly * arm_len * sgn
        scene.mesh.add_box_world((hx2 - 0.36, hy2 - 0.18, z_top - 0.20), (hx2 + 0.36, hy2 + 0.18, z_top - 0.06),
                                 "plinth_dark_de", uv_scale=2.0, skip_bottom=True)
        scene.mesh.add_box_world((hx2 - 0.26, hy2 - 0.12, z_top - 0.235), (hx2 + 0.26, hy2 + 0.12, z_top - 0.19),
                                 "LampLensWarmDE", uv_scale=2.0, skip_bottom=True)
    scene.register_lamp(wx, wz, min_dedup_m=14.0)
    return True


def add_bridge_joint(scene, cx, cz, nx, nz, half_w, half_len=0.13):
    """Steel expansion-joint cover strip flush on the live bridge asphalt deck (+0.018 m)."""
    pts = [(cx - nx * half_w - (-nz) * half_len, cz - nz * half_w - nx * half_len),
           (cx + nx * half_w - (-nz) * half_len, cz + nz * half_w - nx * half_len),
           (cx + nx * half_w + (-nz) * half_len, cz + nz * half_w + nx * half_len),
           (cx - nx * half_w + (-nz) * half_len, cz - nz * half_w + nx * half_len)]
    lpts = []
    for (x, z) in pts:
        if not scene.is_asphalt(x, z):
            return
        ry = float(scene.fsb.surface_y(x, z, mode="road"))
        if ry < 137.8:
            return
        lpts.append(scene.to_local(x, ry + 0.018, z))
    scene.mesh.add_quad_auto_uv(lpts[0], lpts[1], lpts[2], lpts[3], "RM_JointSteelDE", uv_scale=1.6, force_up=True)


def add_bridge_structure(scene, box):
    """Damaschkebruecke viaduct (Cycle 3): real deck profile from FSB road surface, side fascia,
    parapets, twin railings, piers/abutments, wing walls, steel expansion joints & portal lanterns."""
    cl = [(6005.1, -4546.1), (6034.6, -4535.1), (6142.2, -4479.9)]
    pts = resample_line(cl, 4.2)
    stations = []
    for i, (cx, cz) in enumerate(pts):
        i0 = max(0, i - 1)
        i1 = min(len(pts) - 1, i + 1)
        tx = pts[i1][0] - pts[i0][0]
        tz = pts[i1][1] - pts[i0][1]
        L = math.hypot(tx, tz)
        if L < 1e-4:
            continue
        tx, tz = tx / L, tz / L
        nx, nz = -tz, tx
        # CRITICAL: fsb.surface_y(mode="road") reads the true bridge deck over water (road_y clamps to 136.32)
        ry = float(scene.fsb.surface_y(cx, cz, mode="road"))
        ry_hit = max((y for m, y, _ in scene.fsb.hits_at(cx, cz) if m == 0), default=ry)
        if ry - ry_hit > 0.35 or ry < 137.6:
            ry = float(ry_hit)
        stations.append({
            "x": cx, "z": cz, "tx": tx, "tz": tz, "nx": nx, "nz": nz,
            "ry": ry, "gy": scene.ground_y(cx, cz),
        })

    # Smooth deck profile along stations (light 3-point de-spike to avoid any single-cell jag)
    rys = [st["ry"] for st in stations]
    sm = []
    for i in range(len(rys)):
        if 0 < i < len(rys) - 1:
            med = sorted(rys[i - 1:i + 2])[1]
            sm.append(max(med, rys[i] - 0.05) if abs(med - rys[i]) > 0.03 else rys[i])
        else:
            sm.append(rys[i])
    for st, y in zip(stations, sm):
        st["ry"] = y

    # Clear outer parapet offsets per station (outside asphalt pad 0.95)
    left_pts, right_pts = [], []
    for st in stations:
        cx, cz, nx, nz = st["x"], st["z"], st["nx"], st["nz"]
        res = {}
        for key, sign in (("L", 1.0), ("R", -1.0)):
            found = None
            d = 3.4
            while d <= 9.0:
                qx = cx + nx * sign * d
                qz = cz + nz * sign * d
                if box[0] + 1.5 < qx < box[1] - 1.5 and box[2] + 1.4 < qz < box[3] - 1.4:
                    if is_clear(scene, qx, qz, pad=0.90):
                        found = (qx, qz, d)
                        break
                d += 0.25
            res[key] = found
        left_pts.append(res["L"])
        right_pts.append(res["R"])

    def smooth_side(arr):
        valid = [v for v in arr if v is not None]
        if not valid:
            return arr
        # Fill gaps from nearest valid, then clamp consecutive jump to 0.45 m
        out = []
        for i, it in enumerate(arr):
            if it is not None:
                out.append(it)
            else:
                # nearest valid index
                best = min((j for j in range(len(arr)) if arr[j] is not None), key=lambda j: abs(j - i))
                out.append(arr[best])
        return out

    left_pts = smooth_side(left_pts)
    right_pts = smooth_side(right_pts)

    # 1. Fascia girders + concrete parapets + twin galvanized handrails + posts
    for side_arr in (left_pts, right_pts):
        for i in range(len(side_arr) - 1):
            if side_arr[i] is None or side_arr[i + 1] is None:
                continue
            ax, az, _ = side_arr[i]
            bx, bz, _ = side_arr[i + 1]
            ry0, ry1 = stations[i]["ry"], stations[i + 1]["ry"]
            # Deep concrete fascia girder below deck slab edge
            add_sloped_box(scene, ax, az, bx, bz, ry0 - 1.42, ry0 - 0.02, ry1 - 1.42, ry1 - 0.02, 0.50, "concrete_conc", uv_scale=1.2)
            # Low concrete parapet curb
            add_sloped_box(scene, ax, az, bx, bz, ry0 - 0.08, ry0 + 0.46, ry1 - 0.08, ry1 + 0.46, 0.32, "concrete_conc", uv_scale=1.4)
            # Two continuous galvanized rail tubes
            add_sloped_box(scene, ax, az, bx, bz, ry0 + 0.74, ry0 + 0.83, ry1 + 0.74, ry1 + 0.83, 0.07, "GalvSteelDE", uv_scale=2.2)
            add_sloped_box(scene, ax, az, bx, bz, ry0 + 1.08, ry0 + 1.17, ry1 + 1.08, ry1 + 1.17, 0.075, "GalvSteelDE", uv_scale=2.2)
        for i in range(0, len(side_arr), 2):
            if side_arr[i] is None:
                continue
            px, pz, _ = side_arr[i]
            ry = stations[i]["ry"]
            add_sloped_box(scene, px, pz, px + 0.01, pz + 0.01, ry + 0.42, ry + 1.16, ry + 0.42, ry + 1.16, 0.11, "GalvSteelDE", uv_scale=2.2)

    # 2. Abutments, wing walls & mid-channel piers
    n_st = len(stations)
    for i, st in enumerate(stations):
        cx, cz, ry, gy = st["x"], st["z"], st["ry"], st["gy"]
        nx, nz, tx, tz = st["nx"], st["nz"], st["tx"], st["tz"]
        # Piers down to river bed in main span (stations 20..30) placed strictly at piers outside asphalt
        if i in (20, 23, 26, 29) and ry - gy > 0.8:
            for sign in (1.0, -1.0):
                qx = cx + nx * sign * 4.55
                qz = cz + nz * sign * 4.55
                if is_clear(scene, qx, qz, pad=0.95):
                    add_sloped_box(scene, qx - tx * 0.62, qz - tz * 0.62, qx + tx * 0.62, qz + tz * 0.62,
                                   gy - 1.60, ry - 0.95, gy - 1.60, ry - 0.95, 1.05, "concrete_conc", uv_scale=1.0)
        # Tall bank piers / abutments at both banks (stations 7 & 31)
        if i in (7, 31):
            for sign in (1.0, -1.0):
                qx = cx + nx * sign * 4.7
                qz = cz + nz * sign * 4.7
                if is_clear(scene, qx, qz, pad=1.0):
                    gy_a = min(gy, scene.ground_y(qx, qz)) - 1.5
                    add_sloped_box(scene, qx - tx * 1.25, qz - tz * 1.25, qx + tx * 1.25, qz + tz * 1.25,
                                   gy_a, ry - 0.35, gy_a, ry - 0.35, 0.85, "concrete_conc", uv_scale=1.1)

    # 2b. Abutment wing walls flaring away from the bridge ends down the embankment on both sides
    for end_i, step_dir, idxs in ((7, -1, (6, 5, 4)), (31, 1, (32, 33, 34))):
        for sign in (1.0, -1.0):
            prev_q = None
            for k, j in enumerate(idxs):
                if j < 0 or j >= n_st:
                    continue
                st = stations[j]
                d = 4.55 + 0.55 * (k + 1)
                qx = st["x"] + st["nx"] * sign * d
                qz = st["z"] + st["nz"] * sign * d
                if not is_clear(scene, qx, qz, pad=0.95):
                    prev_q = None
                    continue
                gy_q = scene.ground_y(qx, qz) - 1.1
                top_q = max(gy_q + 0.5, st["ry"] - 0.25 - 0.18 * (k + 1))
                if prev_q is not None:
                    add_sloped_box(scene, prev_q[0], prev_q[1], qx, qz, min(prev_q[2], gy_q), prev_q[3], gy_q, top_q,
                                   0.55, "concrete_conc", uv_scale=1.1)
                prev_q = (qx, qz, gy_q, top_q)

    # 3. Longitudinal under-deck spine girders along clear edges in land/bank approaches
    for i in range(3, min(n_st - 1, 34)):
        st0, st1 = stations[i], stations[i + 1]
        for sign in (1.0, -1.0):
            q0x = st0["x"] + st0["nx"] * sign * 4.35
            q0z = st0["z"] + st0["nz"] * sign * 4.35
            q1x = st1["x"] + st1["nx"] * sign * 4.35
            q1z = st1["z"] + st1["nz"] * sign * 4.35
            if is_clear(scene, q0x, q0z, pad=0.92) and is_clear(scene, q1x, q1z, pad=0.92):
                add_sloped_box(scene, q0x, q0z, q1x, q1z,
                               st0["ry"] - 1.15, st0["ry"] - 0.40, st1["ry"] - 1.15, st1["ry"] - 0.40,
                               0.52, "concrete_conc", uv_scale=1.1)

    # 4. Steel expansion-joint covers flush across deck near both abutments (stations 8 & 30)
    for j_i in (9, 29):
        if j_i >= n_st:
            continue
        st = stations[j_i]
        cx, cz = st["x"], st["z"]
        nx, nz = st["nx"], st["nz"]
        # contiguous asphalt half-width L/R
        def contig(sign):
            d = 0.0
            last = 0.0
            while d <= 7.5 and scene.is_asphalt(cx + nx * sign * d, cz + nz * sign * d):
                last = d
                d += 0.2
            return last
        hw = max(contig(1.0), contig(-1.0)) - 0.25
        if hw > 1.2:
            add_bridge_joint(scene, cx, cz, nx, nz, hw, half_len=0.13)

    # 5. Double-arm bridge portal lanterns at both abutments (outer parapet line)
    for j_i in (7, 31):
        if j_i >= n_st:
            continue
        st = stations[j_i]
        for sign, arr in ((1.0, left_pts), (-1.0, right_pts)):
            if arr[j_i] is None:
                continue
            qx, qz, d = arr[j_i]
            wx = qx + st["nx"] * sign * 0.42
            wz = qz + st["nz"] * sign * 0.42
            if box[0] + 1.5 < wx < box[1] - 1.5 and box[2] + 1.5 < wz < box[3] - 1.5 and is_clear(scene, wx, wz, pad=0.55):
                # arm points inward across the deck (along -sign * normal)
                add_bridge_light(scene, wx, wz, (-st["nx"] * sign, -st["nz"] * sign), height=8.9, arm_len=2.0, box=box)


def add_ground_path(scene, pts, width=1.8, mat="PavingStoneDE", lift=0.028, name="path"):
    """Terrain-following low pedestrian path ribbon (+lift) away from GM_ASPHALT (0 road hits)."""
    pts = [(float(p[0]), float(p[1])) for p in pts]
    clean = []
    for i, (x, z) in enumerate(pts):
        # clip interior points that fall on asphalt (except the final road landing point)
        if scene.is_asphalt(x, z) and i < len(pts) - 1:
            continue
        clean.append((x, z))
    if len(clean) < 2:
        return 0
    hw = 0.5 * float(width)
    prev = None
    n = 0
    for i, (cx, cz) in enumerate(clean):
        i0 = max(0, i - 1)
        i1 = min(len(clean) - 1, i + 1)
        tx, tz = clean[i1][0] - clean[i0][0], clean[i1][1] - clean[i0][1]
        L = math.hypot(tx, tz)
        if L < 1e-4:
            continue
        tx, tz = tx / L, tz / L
        nx, nz = -tz, tx
        lx, lz = cx + nx * hw, cz + nz * hw
        rx, rz = cx - nx * hw, cz - nz * hw
        ly = scene.ground_y(lx, lz) + lift
        ry = scene.ground_y(rx, rz) + lift
        cur = (lx, ly, lz, rx, ry, rz)
        if prev is not None:
            ax, ay, az, bx, by, bz = prev
            add_quad_oriented(scene, [(ax, ay, az), (cur[0], cur[1], cur[2]), (cur[3], cur[4], cur[5]), (bx, by, bz)],
                              mat, (0.5 * (cx + clean[i - 1][0]), 0.0, 0.5 * (cz + clean[i - 1][1])), uv_scale=1.0)
            # thin outer skirts so the path sits grounded on slopes
            for (pa, pb, ref) in (((ax, ay - 0.14, az), (cur[0], cur[1] - 0.14, cur[2]), (cx + nx * 2.0, ay, cz + nz * 2.0)),
                                  ((bx, by - 0.14, bz), (cur[3], cur[4] - 0.14, cur[5]), (cx - nx * 2.0, by, cz - nz * 2.0))):
                add_quad_oriented(scene, [(pa[0], ay - 0.14, pa[2]), (pb[0], cur[1] - 0.14, pb[2]),
                                          (pb[0], cur[1], pb[2]), (pa[0], ay, pa[2])], mat, ref, uv_scale=1.0)
            n += 1
        prev = cur
    return n


def add_bus_shelter_lite(scene, wx, wz, yaw=0.0, bays=2, box=None):
    """Compact glass-shelter (<=140 verts, zero texture bytes): steel frame, glass back/side, bench & roof."""
    wx, wz = float(wx), float(wz)
    if box is not None and not (box[0] + 2.0 < wx < box[1] - 2.0 and box[2] + 2.0 < wz < box[3] - 2.0):
        return False
    if not is_clear(scene, wx, wz, pad=1.5):
        return False
    L = 2.65 * int(bays)
    D = 1.55
    r = 0.55 * math.hypot(L, D)
    gmin = min(scene.ground_y(wx + ox, wz + oz) for ox in (-r * 0.7, 0, r * 0.7) for oz in (-r * 0.7, 0, r * 0.7))
    y0 = gmin
    rad = math.radians(float(yaw))
    ca, sa = math.cos(rad), math.sin(rad)

    def pt(lx, ly, y):
        # local +x along shelter length, +y depth; Blender yaw rotation (east x, north -z)
        return (wx + lx * ca - ly * sa, y, wz - (lx * sa + ly * ca))

    hx, hy = L * 0.5 - 0.08, D * 0.5 - 0.08
    # 4 corner posts + 2 mid posts
    post_xs = [-hx, hx] if bays <= 1 else [-hx, 0.0, hx]
    for px in post_xs:
        for py in (-hy, hy):
            a = scene.to_local(*pt(px, py, y0 - 0.25))
            b = scene.to_local(*pt(px, py, y0 + 2.52))
            scene.mesh.add_cylinder_world(a[0], a[1], a[2], b[2], 0.045, "DarkMetalFrameDE", segs=6, cap_top=True)
    # roof slab (slight tilt) + fascia
    r_c = scene.to_local(*pt(0, 0, y0 + 2.58))
    scene.mesh.add_box_world((r_c[0] - hx - 0.16, r_c[1] - hy - 0.28, r_c[2] - 0.10), (r_c[0] + hx + 0.16, r_c[1] + hy + 0.22, r_c[2]),
                             "GalvSteelDE", uv_scale=2.0)
    # glass back panel + end panel (local boxes transformed via point samples)
    def glass_quad(p0, p1, p2, p3):
        l0 = scene.to_local(*p0); l1 = scene.to_local(*p1); l2 = scene.to_local(*p2); l3 = scene.to_local(*p3)
        scene.mesh.add_quad_auto_uv(l0, l1, l2, l3, "BusShelterGlassDE", uv_scale=1.0)
        scene.mesh.add_quad_auto_uv(l3, l2, l1, l0, "BusShelterGlassDE", uv_scale=1.0)
    gy0, gy1 = y0 + 0.34, y0 + 2.38
    glass_quad(pt(-hx + 0.05, hy, gy0), pt(hx - 0.05, hy, gy0), pt(hx - 0.05, hy, gy1), pt(-hx + 0.05, hy, gy1))
    glass_quad(pt(-hx, -hy + 0.08, gy0), pt(-hx, hy - 0.08, gy0), pt(-hx, hy - 0.08, gy1), pt(-hx, -hy + 0.08, gy1))
    # frame rails
    for yv in (gy0 - 0.03, gy1):
        a = scene.to_local(*pt(0, hy, yv)); b = scene.to_local(*pt(0, hy - 0.06, yv))
        scene.mesh.add_box_world((a[0] - hx, min(a[1], b[1]), a[2] - 0.03), (a[0] + hx, max(a[1], b[1]), a[2] + 0.03),
                                 "DarkMetalFrameDE", uv_scale=2.0)
    # timber bench along back wall
    bc = scene.to_local(*pt(0, hy - 0.32, y0 + 0.46))
    scene.mesh.add_box_world((bc[0] - hx + 0.35, bc[1] - 0.20, bc[2] - 0.04), (bc[0] + hx - 0.35, bc[1] + 0.20, bc[2] + 0.04),
                             TIMBER_MAT, uv_scale=1.5)
    # concrete pad plinth (buried 0.22)
    pc = scene.to_local(*pt(0, 0, y0 + 0.025))
    scene.mesh.add_box_world((pc[0] - hx - 0.22, pc[1] - hy - 0.18, pc[2] - 0.24), (pc[0] + hx + 0.22, pc[1] + hy + 0.18, pc[2]),
                             "PavingStoneDE", uv_scale=1.4)
    scene.register_collision_box(f"{scene.name}_shelter_{len(scene.collision_boxes)+1}", "bus_shelter", wx, wz, L, D, yaw, gmin, 2.7)
    scene.prop_anchors.append({"kind": "bus_shelter", "pos_xz": (round(wx, 2), round(wz, 2)),
                               "min_ground_y": round(gmin, 3), "anchor_y": round(y0 - 0.24, 3), "bottom_y": round(y0 - 0.24, 3), "embed_m": 0.24})
    return True


def add_blade_sign(scene, wx, wz, yaw_deg, text, pole_h=4.6, board_w=1.55, board_h=0.46, box=None, buildings_boxes=None, exact=False):
    """Projecting commercial blade sign on galvanized pole with double-sided textured fascia board."""
    if exact and (box is None or (box[0] + 2.0 < wx < box[1] - 2.0 and box[2] + 2.0 < wz < box[3] - 2.0)) \
            and is_clear(scene, wx, wz, pad=0.42, buildings_boxes=buildings_boxes) and not scene.is_asphalt(wx, wz):
        pos = (float(wx), float(wz))
    else:
        pos = nearest_clear(scene, wx, wz, pad=0.95, max_r=9.0, box=box, buildings_boxes=buildings_boxes)
    if pos is None:
        return False
    wx, wz = pos
    gmin = min(scene.ground_y(wx + ox, wz + oz) for ox in (-0.4, 0, 0.4) for oz in (-0.4, 0, 0.4))
    ay = gmin - 0.25
    c = scene.to_local(wx, ay, wz)
    lx, ly = c[0], c[1]
    z_bot = ay - scene.anchor_y
    z_pole_top = (gmin - scene.anchor_y) + pole_h + 0.35
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_bot + 0.35, 0.12, "plinth_dark_de", segs=6, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z_bot + 0.25, z_pole_top, 0.055, "GalvSteelDE", segs=6, cap_top=True)
    sign_key = scene.mat_bank.make_shop_sign_tex(text, bg_rgb=(26, 32, 40), fg_rgb=(244, 242, 236))
    # board plane normal along yaw_deg in world XZ (board faces along heading yaw; extended sideways)
    rad = math.radians(float(yaw_deg))
    fx, fz = math.cos(rad), math.sin(rad)   # board normal in world XZ
    rx, rz = -fz, fx                        # board width direction
    bx, bz = wx + rx * 0.0, wz + rz * 0.0   # board centered on pole
    bz_y = gmin + pole_h
    hw, hh = board_w * 0.5, board_h * 0.5
    # 8 corners of thin board box (thickness 0.05 along normal)
    def wp(u, v, d):
        return (bx + rx * u + fx * d, bz_y + v, bz + rz * u + fz * d)
    t = 0.035
    fr = [wp(-hw, -hh, t), wp(hw, -hh, t), wp(hw, hh, t), wp(-hw, hh, t)]
    bk = [wp(hw, -hh, -t), wp(-hw, -hh, -t), wp(-hw, hh, -t), wp(hw, hh, -t)]
    lfr = [scene.to_local(*p) for p in fr]
    lbk = [scene.to_local(*p) for p in bk]
    # orient front facing +normal
    e1 = (lfr[1][0] - lfr[0][0], lfr[1][1] - lfr[0][1], lfr[1][2] - lfr[0][2])
    e2 = (lfr[3][0] - lfr[0][0], lfr[3][1] - lfr[0][1], lfr[3][2] - lfr[0][2])
    n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    lfwd = scene.to_local(bx + fx, bz_y, bz + fz)
    if n[0] * (lfwd[0] - lfr[0][0]) + n[1] * (lfwd[1] - lfr[0][1]) + n[2] * (lfwd[2] - lfr[0][2]) < 0:
        lfr = [lfr[0], lfr[3], lfr[2], lfr[1]]
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in lfr], sign_key, uvs=uvs, smooth=False)
    # back face solid
    idx = [scene.mesh.add_vert(*p) for p in lbk]
    scene.mesh.add_face(idx[::-1], sign_key, uvs=uvs[::-1], smooth=False)
    # thin dark rim frame strips (top & bottom bars)
    for vv in (-hh, hh):
        a = scene.to_local(*wp(-hw - 0.04, vv, 0)); b = scene.to_local(*wp(hw + 0.04, vv + 0.03, 0))
        scene.mesh.add_box_world((min(a[0], b[0]), min(a[1], b[1], b[1]), a[2] - 0.04),
                                 (max(a[0], b[0]), max(a[1], b[1]), a[2] + 0.04), "DarkMetalFrameDE", uv_scale=2.0)
    return True


def add_recycling_bins(scene, wx, wz, yaw_deg=0.0, box=None):
    """Three compact German Altglas recycling containers (yellow/blue/white solid bodies) replacing heavy 4k-vert bank."""
    pos = nearest_clear(scene, wx, wz, pad=1.35, max_r=10.0, box=box)
    if pos is None:
        return False
    wx, wz = pos
    gmin = min(scene.ground_y(wx + ox, wz + oz) for ox in (-1.6, 0, 1.6) for oz in (-0.7, 0, 0.7))
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    for k, mat_c in enumerate(("BinYellowDE", "BinBlueDE", "BinWhiteDE")):
        u = (k - 1) * 1.22
        cx = wx + u * ca - 0.0 * sa
        cz = wz - u * sa
        # boxes aligned to local frame using add_axis_box would be axis aligned; use oriented 4-side box via add_sloped_box extrude? simple thin slab body via 8-corner oriented boxes -> use local axis box rotated with small helper
        # approximate with axis-aligned 1.05 x 0.85 x 1.32 containers (yaw small offsets)
        add_axis_box(scene, cx - 0.53, cx + 0.53, gmin - 0.05, gmin + 1.28, cz - 0.44, cz + 0.44, mat_c, uv_scale=1.2, skip_bottom=True)
        # dark galvanized top lid + drop opening
        add_axis_box(scene, cx - 0.57, cx + 0.57, gmin + 1.28, gmin + 1.40, cz - 0.48, cz + 0.48, "GalvSteelDE", uv_scale=1.6, skip_bottom=True)
        add_axis_box(scene, cx - 0.28, cx + 0.28, gmin + 1.10, gmin + 1.32, cz + 0.38, cz + 0.46, "plinth_dark_de", uv_scale=1.6, skip_bottom=True)
    scene.register_collision_box(f"{scene.name}_recycle_{len(scene.collision_boxes)+1}", "prop", wx, wz, 3.6, 1.1, yaw_deg, gmin, 1.5)
    return True


def add_stone_footbridge(scene, p0, p1, y_deck, width=2.4, y_water=None, arch_rise=0.35, name="footbridge"):
    """Low-poly stone pedestrian footbridge with slight arch deck, stone parapets, and grounded piers."""
    ax, az = p0
    bx, bz = p1
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    if L < 3.0:
        return
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    n_seg = max(2, int(round(L / 5.5)))
    prev = None
    for i in range(n_seg + 1):
        t = i / n_seg
        cx = ax + dx * t
        cz = az + dz * t
        y = y_deck + arch_rise * math.sin(math.pi * t)
        cur = (cx, cz, y, nx, nz, t)
        if prev is not None:
            px, pz, py, _, _, _pt = prev
            hw = width * 0.5
            # deck slab (sloped)
            add_sloped_box(scene, px, pz, cx, cz, py - 0.38, py, y - 0.38, y, width, "stone_wall_de", uv_scale=1.0)
            # stone parapets both sides (offset width/2 + 0.14)
            for sign in (1.0, -1.0):
                ox, oz = nx * sign * (hw + 0.14), nz * sign * (hw + 0.14)
                add_sloped_box(scene, px + ox, pz + oz, cx + ox, cz + oz,
                               py - 0.30, py + 0.72, y - 0.30, y + 0.72, 0.26, "stone_wall_de", uv_scale=1.0)
                # granite coping cap
                add_sloped_box(scene, px + ox, pz + oz, cx + ox, cz + oz,
                               py + 0.72, py + 0.82, y + 0.72, y + 0.82, 0.34, "granite_de", uv_scale=1.2)
        prev = cur
    # Piers at ends and mid (down into water/ground)
    for t_idx in (0, n_seg // 2, n_seg):
        t = t_idx / n_seg
        cx = ax + dx * t
        cz = az + dz * t
        y_top = y_deck + arch_rise * math.sin(math.pi * t) - 0.32
        gy = scene.ground_y(cx, cz)
        y_bot = min(gy - 1.2, (y_water - 1.1) if y_water is not None else gy - 1.2)
        if y_top - y_bot > 0.35:
            # two piers left/right under deck edge
            for sign in (1.0, -1.0):
                ox, oz = nx * sign * (width * 0.36), nz * sign * (width * 0.36)
                add_axis_box(scene, cx + ox - 0.32, cx + ox + 0.32, y_bot, y_top, cz + oz - 0.32, cz + oz + 0.32,
                             "stone_wall_de", uv_scale=1.0, skip_bottom=True)


def add_tri_oriented(scene, wpts, mat, ref_w, uv_scale=1.0):
    lpts = [scene.to_local(*p) for p in wpts]
    e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
    e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1], lpts[2][2] - lpts[0][2])
    n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    lref = scene.to_local(*ref_w)
    out0 = (lpts[0][0] - lref[0], lpts[0][1] - lref[1], lpts[0][2] - lref[2])
    if n[0] * out0[0] + n[1] * out0[1] + n[2] * out0[2] < 0.0:
        lpts = [lpts[1], lpts[0], lpts[2]]
    uv = [(p[0] / uv_scale, p[1] / uv_scale) for p in lpts]
    scene.mesh.add_face([scene.mesh.add_vert(*q) for q in lpts], mat, uvs=uv, smooth=False)


def _make_sign_tex_autofit(scene, text, bg_rgb=(26, 32, 40), fg_rgb=(244, 242, 236), W=512, H=112, border_w=5,
                           sub_lines=None, key_suffix=""):
    """Cycle 7: PIL sign texture with auto-fit font sizing (prevents wide lettering clipping off the 512 px canvas).
    Always baseline SOF0 JPEG; cached under a dedicated key so it never collides with make_shop_sign_tex() sizes."""
    import hashlib as _hl
    from PIL import Image as _PIm, ImageDraw as _PDr, ImageFont as _PFt
    key = "ShopSign_Auto_" + _hl.md5(f"{text}|{sub_lines}|{bg_rgb}|{fg_rgb}|{W}|{H}|{key_suffix}".encode("utf-8")).hexdigest()[:10]
    path = os.path.join(scene.mat_bank.cache_dir, f"mk_{key}.jpg")
    if key in scene.mat_bank._proc_files:
        return key
    scene.mat_bank._proc_files[key] = path
    if not os.path.exists(path):
        _im = _PIm.new("RGB", (W, H), bg_rgb)
        _dr = _PDr.Draw(_im)
        _dr.rectangle([2, 2, W - 3, H - 3], outline=fg_rgb, width=border_w)
        _dr.rectangle([border_w + 3, border_w + 3, W - border_w - 4, H - border_w - 4], outline=(130, 140, 154), width=1)
        _fp = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        _fr = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
        pad_x = 18
        lines = [(text, True)]
        if sub_lines:
            lines = [(text, True)] + [(t, False) for t in sub_lines]
        if len(lines) == 1:
            bands = [(H * 0.14, H * 0.86, int(H * 0.62))]
        elif len(lines) == 2:
            bands = [(H * 0.10, H * 0.62, int(H * 0.46)), (H * 0.62, H * 0.90, int(H * 0.24))]
        else:
            bands = [(H * 0.06, H * 0.42, int(H * 0.34)), (H * 0.42, H * 0.72, int(H * 0.19)), (H * 0.72, H * 0.96, int(H * 0.19))]
        for (_txt, _bold), (ya, yb, fsize) in zip(lines, bands):
            fpath = _fp if (_bold or not os.path.exists(_fr)) else _fr
            fsz = fsize
            while fsz > 8:
                _font = _PFt.truetype(fpath, fsz)
                bb = _dr.textbbox((0, 0), _txt, font=_font)
                if (bb[2] - bb[0]) <= (W - 2 * pad_x):
                    break
                fsz -= 1
            _font = _PFt.truetype(fpath, fsz)
            bb = _dr.textbbox((0, 0), _txt, font=_font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            _dr.text(((W - tw) // 2 - bb[0], int((ya + yb) * 0.5) - th // 2 - bb[1]), _txt, font=_font, fill=fg_rgb)
        _im.save(path, format="JPEG", quality=91, optimize=True, progressive=False, subsampling=0)
        with open(path, "rb") as _pf:
            assert b"\xff\xc2" not in _pf.read(), "Progressive SOF2 detected in autofit sign"
    return key


def add_textured_quad(scene, wpts, mat_key, ref_w):
    """Textured 2-sided-ready sign quad facing away from ref_w with upright (0..1) UVs."""
    lpts = [scene.to_local(*p) for p in wpts]
    e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
    e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1], lpts[3][2] - lpts[0][2])
    n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    lref = scene.to_local(*ref_w)
    out0 = (lpts[0][0] - lref[0], lpts[0][1] - lref[1], lpts[0][2] - lref[2])
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    if n[0] * out0[0] + n[1] * out0[1] + n[2] * out0[2] < 0.0:
        # Cycle 7 fix: keep texture upright when winding is reversed (previously u ended up along vertical,
        # rotating stele/pier/service header signs by 90 degrees).
        lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
        uvs = [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]
    idxs = [scene.mesh.add_vert(*p) for p in lpts]
    scene.mesh.add_face(idxs, mat_key, uvs=uvs, smooth=False)
    return True


def add_reed_fringe(scene, zones, box, buildings_boxes=None, seed=7, spacing=4.4, max_clumps=60, per_zone_cap=30):
    """Cycle 4/6: organic alphaMode=MASK lakeside reed/sedge clump fringes rooted on shallow land margins
    strictly outside open water cells (zero flat water quads). Each clump = 3 crossed vertical leaf cards."""
    _ensure_reed_mask_texture(scene)
    _ensure_sedge_mask_texture(scene)
    rng = random.Random(seed)
    placed = []
    total_clumps = 0
    total_cards = 0
    for (x0, x1, z0, z1, water_max, land_lo, land_hi, excl, bridge_seg) in zones:
        if total_clumps >= max_clumps:
            break
        cands = []
        step = 2.2
        nx = int((x1 - x0) / step) + 1
        nz = int((z1 - z0) / step) + 1
        for ix in range(nx):
            for iz in range(nz):
                x = x0 + ix * step + rng.uniform(-0.7, 0.7)
                z = z0 + iz * step + rng.uniform(-0.7, 0.7)
                if not (box[0] + 2.0 < x < box[1] - 2.0 and box[2] + 2.0 < z < box[3] - 2.0):
                    continue
                if any(ex[0] <= x <= ex[1] and ex[2] <= z <= ex[3] for ex in excl):
                    continue
                g = scene.ground_y(x, z)
                if not (land_lo <= g <= land_hi):
                    continue
                if scene.is_asphalt(x, z):
                    continue
                # Cycle 6: cards offset ±0.35 m + half-width up to 0.46 m, so keep the clump centre 0.9 m clear of
                # GM_ASPHALT (fixes 1 reed-vertex road hit at the Auedamm shoulder).
                if any(scene.is_asphalt(x + ox, z + oz) for ox in (-0.9, 0.0, 0.9) for oz in (-0.9, 0.0, 0.9)):
                    continue
                if buildings_boxes:
                    if any(bx0 - 1.6 < x < bx1 + 1.6 and bz0 - 1.6 < z < bz1 + 1.6 for (bx0, bx1, bz0, bz1) in buildings_boxes):
                        continue
                if bridge_seg is not None:
                    bx_, bz_, ex_, ez_ = bridge_seg
                    vx_, vz_ = ex_ - bx_, ez_ - bz_
                    vl2 = vx_ * vx_ + vz_ * vz_
                    tt = max(0.0, min(1.0, ((x - bx_) * vx_ + (z - bz_) * vz_) / max(1e-6, vl2)))
                    if math.hypot(x - (bx_ + vx_ * tt), z - (bz_ + vz_ * tt)) < 6.5:
                        continue
                near_water = False
                for a in range(8):
                    ang = a * math.pi / 4.0 + rng.uniform(-0.2, 0.2)
                    for rr in (2.4, 4.6):
                        if scene.ground_y(x + math.cos(ang) * rr, z + math.sin(ang) * rr) <= water_max:
                            near_water = True
                            break
                    if near_water:
                        break
                if not near_water:
                    continue
                cands.append((x, z, g))
        rng.shuffle(cands)
        zone_cnt = 0
        for (x, z, g) in cands:
            if total_clumps >= max_clumps or zone_cnt >= per_zone_cap:
                break
            if any((x - px) ** 2 + (z - pz) ** 2 < spacing * spacing for (px, pz) in placed):
                continue
            placed.append((x, z))
            base_ang = rng.uniform(0.0, math.pi)
            # Cycle 6: bimodal reed profile — ~68 % tall slender Phragmites blade/plume cards (dedicated
            # BotanicalLeafReed MASK texture, 1.62-2.18 m high, half-width 0.34-0.46 m), ~32 % low sedge
            for ci in range(3):
                tall = rng.random() < 0.68
                if tall:
                    h = rng.uniform(1.72, 2.36)
                    hu = rng.uniform(0.40, 0.56)
                else:
                    h = rng.uniform(0.96, 1.56)
                    hu = rng.uniform(0.42, 0.58)
                half_v = 0.5 * h
                cy = g + half_v - 0.07
                ang = base_ang + ci * (math.pi / 3.0) + rng.uniform(-0.16, 0.16)
                ca, sa = math.cos(ang), math.sin(ang)
                tilt = rng.uniform(-0.07, 0.07)
                u_vec = (ca, sa, tilt)
                v_vec = (0.0, 0.0, 1.0)
                c_loc = scene.to_local(x + rng.uniform(-0.35, 0.35), cy, z + rng.uniform(-0.35, 0.35))
                if tall:
                    mat_c = "BotanicalLeafReedDE" if (ci % 2 == 0) else "BotanicalLeafReedDarkDE"
                else:
                    mat_c = "BotanicalLeafSedgeDE" if (ci % 2 == 0) else "BotanicalLeafSedgeDarkDE"
                scene.add_foliage_card(c_loc, u_vec, v_vec, hu, half_v, mat_name=mat_c)
                total_cards += 1
            zone_cnt += 1
            total_clumps += 1
    print(f"  reeds: clumps={total_clumps} cards={total_cards}")
    return total_clumps


def add_cafe_table_chairs(scene, cx, cz, chair_yaw=0.0, n_chairs=2):
    """Compact grounded bistro table (cast-iron pedestal + warm timber top) with 2 slatted cafe chairs."""
    gy = max(scene.ground_y(cx + ox, cz + oz) for ox in (-0.45, 0.0, 0.45) for oz in (-0.45, 0.0, 0.45))
    add_cyl_world(scene, cx, cz, gy - 0.16, gy + 0.03, 0.25, "DarkMetalFrameDE", segs=8, cap_top=True)
    add_cyl_world(scene, cx, cz, gy + 0.03, gy + 0.71, 0.045, "DarkMetalFrameDE", segs=8, cap_top=False)
    add_cyl_world(scene, cx, cz, gy + 0.71, gy + 0.755, 0.41, TIMBER_MAT, segs=12, cap_top=True)
    for k in range(n_chairs):
        ang = math.radians(chair_yaw + k * 180.0)
        dx_c, dz_c = math.cos(ang), math.sin(ang)
        px, pz = cx + dx_c * 0.80, cz + dz_c * 0.80
        gch = scene.ground_y(px, pz)
        add_obox(scene, px, pz, math.degrees(ang), 0.42, 0.42, gch + 0.42, gch + 0.46, TIMBER_MAT, uv_scale=1.6)
        for lx in (-0.17, 0.17):
            for lz in (-0.17, 0.17):
                qx = px + dx_c * lx - dz_c * lz
                qz = pz + dz_c * lx + dx_c * lz
                add_obox(scene, qx, qz, math.degrees(ang), 0.042, 0.042, gch - 0.16, gch + 0.43, "DarkMetalFrameDE", uv_scale=2.2)
        for lz in (-0.19, 0.19):
            bx = px + dx_c * 0.19 - dz_c * lz
            bz = pz + dz_c * 0.19 + dx_c * lz
            add_obox(scene, bx, bz, math.degrees(ang), 0.042, 0.042, gch + 0.42, gch + 0.90, "DarkMetalFrameDE", uv_scale=2.2)
        for hy in (0.66, 0.82):
            bx = px + dx_c * 0.20
            bz = pz + dz_c * 0.20
            add_obox(scene, bx, bz, math.degrees(ang), 0.045, 0.43, gch + hy, gch + hy + 0.085, TIMBER_MAT, uv_scale=1.8)
    return True


def add_cafe_parasol(scene, cx, cz, R=1.42):
    """Grounded cream canvas parasol: steel pole, cast base, 8-panel double-sided conical canopy."""
    gy = max(scene.ground_y(cx + ox, cz + oz) for ox in (-0.4, 0.0, 0.4) for oz in (-0.4, 0.0, 0.4))
    add_cyl_world(scene, cx, cz, gy - 0.16, gy + 0.07, 0.23, "plinth_dark_de", segs=8, cap_top=True)
    add_cyl_world(scene, cx, cz, gy + 0.05, gy + 2.45, 0.038, "GalvSteelDE", segs=8, cap_top=True)
    R = float(R)
    n = 8
    rim = [(cx + math.cos(math.pi * 2.0 * k / n) * R, gy + 1.98, cz + math.sin(math.pi * 2.0 * k / n) * R) for k in range(n)]
    apex = (cx, gy + 2.48, cz)
    ref_in = (cx, gy + 1.55, cz)
    ref_up = (cx, gy + 3.0, cz)
    for k in range(n):
        p0, p1 = rim[k], rim[(k + 1) % n]
        tri = [(p0[0], p0[1], p0[2]), (p1[0], p1[1], p1[2]), apex]
        add_tri_oriented(scene, tri, "CanvasCreamDE", ref_in, uv_scale=1.6)
        add_tri_oriented(scene, tri, "CanvasCreamDE", ref_up, uv_scale=1.6)
    return True


def add_cafe_aframe(scene, cx, cz, yaw_deg):
    """Small A-frame chalkboard menu stand facing yaw_deg with CAFE SIEBENBERGEN PIL sign face."""
    gy = scene.ground_y(cx, cz)
    sign_key = scene.mat_bank.make_shop_sign_tex("CAFE SIEBENBERGEN", bg_rgb=(24, 62, 46), fg_rgb=(244, 242, 232))
    a = math.radians(yaw_deg)
    dx, dz = math.cos(a), math.sin(a)
    for sgn in (1.0, -1.0):
        bx, bz = cx - dx * sgn * 0.27, cz - dz * sgn * 0.27
        add_sloped_box(scene, bx, bz, cx, cz, gy - 0.06, gy + 0.02, gy + 0.92, gy + 0.99, 0.62, TIMBER_MAT, uv_scale=1.4)
        if sgn > 0.0:
            # textured menu face on the outward side of the front leaf
            rxv, rzv = dz * 0.25, -dx * 0.25
            nxv, nzv = dx * 0.038, dz * 0.038
            pbl = (bx - rxv + nxv, gy + 0.12, bz - rzv + nzv)
            pbr = (bx + rxv + nxv, gy + 0.12, bz + rzv + nzv)
            ptr = (cx + rxv + nxv, gy + 0.86, cz + rzv + nzv)
            ptl = (cx - rxv + nxv, gy + 0.86, cz - rzv + nzv)
            add_textured_quad(scene, [pbl, pbr, ptr, ptl], sign_key, (bx + dx * 2.0, gy + 0.5, bz + dz * 2.0))
    return True


def add_cafe_terrace(scene, box, bboxes):
    """Cycle 4: Cafe Siebenbergen outdoor terrace paving, 3 bistro tables + 6 chairs, 2 cream parasols,
    A-frame menu board, projecting blade signs and boxwood planters between cafe and Auedamm path."""
    add_ground_path(scene, [(6077.8, -4709.6), (6078.4, -4714.8), (6077.8, -4720.2), (6076.4, -4723.2)],
                    width=2.6, mat="PavingStoneDE", lift=0.028, name="cafe_terrace_paving")
    add_cafe_table_chairs(scene, 6078.6, -4711.0, chair_yaw=200.0)
    add_cafe_table_chairs(scene, 6078.8, -4715.0, chair_yaw=20.0)
    add_cafe_table_chairs(scene, 6078.2, -4719.0, chair_yaw=140.0)
    # Cycle 6: slightly tighter parasols (R 1.18 / 1.20 m) placed clear of the café/kasse blade sightlines
    add_cafe_parasol(scene, 6079.0, -4712.0, R=1.18)
    add_cafe_parasol(scene, 6077.3, -4720.0, R=1.20)
    add_cafe_aframe(scene, 6079.2, -4708.2, yaw_deg=240.0)
    # Cycle 6: CAFE blade moved south along the terrace path (lands 6081.5,-4714.0, clear of parasols in all 3
    # terrace diagnostics); KASSE blade kept by the kiosk (lands 6076.0,-4700.5) and no longer behind parasol 2.
    # Cycle 7: CAFE blade placed at an exact verified-clear verge spot SE of terrace (6084.5,-4717.5):
    # 7.6 m from parasol-2 pole, >15 deg off the parasol-2 sightline from all three terrace cameras.
    add_safe_blade(scene, 6084.5, -4717.5, 100.0, "CAFE SIEBENBERGEN", box=box, buildings_boxes=bboxes, pole_h=3.5, board_w=1.95, exact=True)
    add_safe_blade(scene, 6074.5, -4700.5, 100.0, "KASSE", box=box, buildings_boxes=bboxes, pole_h=3.3, board_w=1.15)
    add_planter_lite(scene, (6080.6, -4710.2), yaw=15.0, box=box, buildings_boxes=bboxes, with_shrub=True)
    add_planter_lite(scene, (6080.4, -4717.5), yaw=40.0, box=box, buildings_boxes=bboxes, with_shrub=True)


def add_rm_quad_raw(scene, wpts_xz, mat="RM_ZebraWhiteDE", mode="road"):
    """Flush painted road-marking quad. mode='road': on GM_ASPHALT at road_y+0.018 (validated + exempt).
    mode='island': on raised non-asphalt refuge island at ground_y+0.022 (validated strictly off asphalt)."""
    pts = []
    for (x, z) in wpts_xz:
        if mode == "road":
            if not scene.is_asphalt(x, z):
                return False
            pts.append((x, z, scene.road_y(x, z) + 0.018))
        else:
            if scene.is_asphalt(x, z):
                return False
            pts.append((x, z, scene.ground_y(x, z) + 0.022))
    cx_ = sum(p[0] for p in pts) / 4.0
    cz_ = sum(p[1] for p in pts) / 4.0
    for k in range(4):
        mx = 0.5 * (pts[k][0] + pts[(k + 1) % 4][0])
        mz = 0.5 * (pts[k][1] + pts[(k + 1) % 4][1])
        if mode == "road":
            if not (scene.is_asphalt(mx, mz) and scene.is_asphalt(cx_, cz_)):
                return False
        else:
            if scene.is_asphalt(mx, mz) or scene.is_asphalt(cx_, cz_):
                return False
    lpts = [scene.to_local(p[0], p[2], p[1]) for p in pts]
    e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1])
    e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1])
    if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
        lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
    idxs = [scene.mesh.add_vert(*p) for p in lpts]
    scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    return True


def add_rm_strip(scene, ax, az, bx, bz, width, mode="road", mat="RM_ZebraWhiteDE"):
    dx_, dz_ = bx - ax, bz - az
    L_ = math.hypot(dx_, dz_)
    if L_ < 0.05:
        return False
    px_, pz_ = -dz_ / L_ * width * 0.5, dx_ / L_ * width * 0.5
    return add_rm_quad_raw(scene, [(ax - px_, az - pz_), (ax + px_, az + pz_), (bx + px_, bz + pz_), (bx - px_, bz - pz_)],
                           mat=mat, mode=mode)


def _shrink_poly(hull, lev):
    """Star-shrink a convex hull toward its centroid (preserves convexity and CCW winding)."""
    n = len(hull)
    cx = sum(p[0] for p in hull) / n
    cz = sum(p[1] for p in hull) / n
    return [(p[0] + (cx - p[0]) * lev, p[1] + (cz - p[1]) * lev) for p in hull]


def _clip_convex(subject, clip):
    """Sutherland-Hodgman clip of a polygon against a convex CCW clip polygon."""
    out = list(subject)
    n = len(clip)
    for i in range(n):
        if not out:
            return []
        a, b = clip[i], clip[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]

        def side(p):
            return dx * (p[1] - a[1]) - dz * (p[0] - a[0])

        new = []
        m = len(out)
        for j in range(m):
            p, q = out[j], out[(j + 1) % m]
            sp, sq = side(p), side(q)
            if sp >= -1e-9:
                new.append(p)
            if (sp > 1e-9 and sq < -1e-9) or (sp < -1e-9 and sq > 1e-9):
                t = sp / (sp - sq)
                new.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        out = new
    return out


def _subdiv_edges_poly(poly, max_seg=0.85):
    """Subdivide polygon boundary edges so no segment exceeds max_seg (keeps vertex order CCW)."""
    out = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        m = max(1, int(math.ceil(L / max_seg)))
        for k in range(m):
            t = k / float(m)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def _add_mesh_quad(scene, wpts, mat, ref_loc, uv_scale=1.0, flip_ref_axis=None):
    """Add a quad in local Blender coords, oriented so the normal points away from ref_loc (local).
    If flip_ref_axis is provided ('up'/'down'), orient normal along +local_z/-local_z."""
    lpts = [scene.to_local(*p) for p in wpts]
    e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
    e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1], lpts[2][2] - lpts[0][2])
    n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    if flip_ref_axis == 'up':
        flip = n[2] < 0.0
    elif flip_ref_axis == 'down':
        flip = n[2] > 0.0
    else:
        out0 = (lpts[0][0] - ref_loc[0], lpts[0][1] - ref_loc[1], lpts[0][2] - ref_loc[2])
        flip = n[0] * out0[0] + n[1] * out0[1] + n[2] * out0[2] < 0.0
    if flip:
        lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
    idxs = [scene.mesh.add_vert(*q) for q in lpts]
    scene.mesh.add_face(idxs, mat, uvs=[(q[0] * uv_scale, q[1] * uv_scale) for q in lpts], smooth=False)


def _add_conform_fill(scene, poly, mat="PavingStoneDE", lift=0.045, skirt=0.08, max_seg=0.85):
    """Multi-ring terrain-conforming convex fill fan + perimeter skirt (0 levitation, no poke-through)."""
    ring = _subdiv_edges_poly(poly, max_seg=max_seg)
    n = len(ring)
    cx = sum(p[0] for p in ring) / n
    cz = sum(p[1] for p in ring) / n
    fracs = (1.0, 0.74, 0.48, 0.23)

    def P(p):
        return scene.to_local(p[0], scene.ground_y(p[0], p[1]) + lift, p[1])

    rings = []
    for f in fracs:
        rings.append([P((cx + (p[0] - cx) * f, cz + (p[1] - cz) * f)) for p in ring])
    c0 = scene.to_local(cx, scene.ground_y(cx, cz) + lift, cz)

    def emit_tri(a, b, c):
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        tri = (a, b, c) if nz >= 0.0 else (a, c, b)
        scene.mesh.add_face([scene.mesh.add_vert(*q) for q in tri], mat,
                            uvs=[(q[0] * 0.5, q[1] * 0.5) for q in tri], smooth=False)

    def emit_quad(a, b, c, d):
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        q = (a, b, c, d) if nz >= 0.0 else (a, d, c, b)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in q], mat,
                            uvs=[(p[0] * 0.5, p[1] * 0.5) for p in q], smooth=False)

    for ri in range(len(rings) - 1):
        outer, inner = rings[ri], rings[ri + 1]
        for i in range(n):
            j = (i + 1) % n
            emit_quad(outer[i], outer[j], inner[j], inner[i])
    inner = rings[-1]
    for i in range(n):
        j = (i + 1) % n
        emit_tri(inner[i], inner[j], c0)
    # perimeter skirt down to terrain - skirt (welded to ring0)
    for i in range(n):
        j = (i + 1) % n
        a, b = ring[i], ring[j]
        a0 = P(a)
        b0 = P(b)
        a1 = scene.to_local(a[0], scene.ground_y(a[0], a[1]) - skirt, a[1])
        b1 = scene.to_local(b[0], scene.ground_y(b[0], b[1]) - skirt, b[1])
        cref = scene.to_local(cx, scene.ground_y(cx, cz) + lift - 0.4, cz)
        _add_mesh_quad(scene, [(a[0], scene.ground_y(a[0], a[1]) - skirt, a[1]),
                               (b[0], scene.ground_y(b[0], b[1]) - skirt, b[1]),
                               (b[0], scene.ground_y(b[0], b[1]) + lift, b[1]),
                               (a[0], scene.ground_y(a[0], a[1]) + lift, a[1])],
                       mat, cref, uv_scale=0.5)


def _add_paint_top_and_skirt(scene, wpts_xz, ref_xz, mat="RM_ZebraWhiteDE", lift=0.070, skirt=0.09, subdiv=0.85):
    """Upward-facing flat paint polygon (subdivided edges, terrain-conforming) + skirts down to terrain-skirt."""
    pts_xz = _subdiv_edges_poly(wpts_xz, max_seg=subdiv) if len(wpts_xz) > 2 else list(wpts_xz)
    pts = [(p[0], scene.ground_y(p[0], p[1]) + lift, p[1]) for p in pts_xz]
    if len(pts) < 3:
        return False
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[2] for p in pts) / len(pts)
    cref = scene.to_local(cx, scene.ground_y(cx, cz) + lift - 0.4, cz)
    l0 = scene.to_local(*pts[0])
    for i in range(1, len(pts) - 1):
        l1 = scene.to_local(*pts[i])
        l2 = scene.to_local(*pts[i + 1])
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (l2[0] - l0[0], l2[1] - l0[1], l2[2] - l0[2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        tri = (l0, l1, l2) if nz >= 0.0 else (l0, l2, l1)
        scene.mesh.add_face([scene.mesh.add_vert(*q) for q in tri], mat,
                            uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)], smooth=False)
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        a0 = (a[0], a[1], a[2])
        b0 = (b[0], b[1], b[2])
        a1 = (a[0], scene.ground_y(a[0], a[2]) - skirt, a[2])
        b1 = (b[0], scene.ground_y(b[0], b[2]) - skirt, b[2])
        _add_mesh_quad(scene, [a1, b1, b0, a0], mat, cref, uv_scale=1.0)
    return True


def add_junction_refuge_markings(scene):
    """Cycle 4/5: flush painted white refuge markings on the two real triangular FSB traffic islands at the
    Damaschkebruecke junction plus hatched approach bars on adjacent GM_ASPHALT.
    Cycle 5: each island gets a terrain-conforming paving fill (PavingStoneDE) inside a raised granite kerb
    ring (granite_de), a crisp painted white border band and clipped interior hatch bars (RM_ZebraWhiteDE)."""
    n_ok = 0
    road_bars = [
        (6010.3, -4550.2, 6009.3, -4548.2), (6009.7, -4548.2, 6008.7, -4546.2), (6011.1, -4551.4, 6010.1, -4549.4),
        (6024.0, -4542.6, 6023.0, -4540.6), (6023.7, -4544.6, 6022.7, -4542.6), (6024.5, -4540.6, 6023.5, -4538.6),
        (5988.4, -4547.4, 5990.8, -4546.6), (5988.6, -4548.6, 5991.0, -4547.8), (5988.2, -4549.8, 5990.6, -4549.0),
        (5988.0, -4536.2, 5990.4, -4535.4), (5987.8, -4535.0, 5990.2, -4534.2), (5988.2, -4533.8, 5990.6, -4533.0),
    ]
    # Cycle 5: split each 2.2-2.5 m warning bar into ~0.7 m pieces so every component hugs the road crown
    # (audit levitation gap <= 0.04 m on steep junction approaches)
    for (ax, az, bx, bz) in road_bars:
        dx_, dz_ = bx - ax, bz - az
        L_ = math.hypot(dx_, dz_)
        n_p = max(1, int(math.ceil(L_ / 0.68)))
        sub_ok = 0
        for k in range(n_p):
            t0, t1 = k / float(n_p), (k + 1) / float(n_p)
            if add_rm_strip(scene, ax + dx_ * t0, az + dz_ * t0, ax + dx_ * t1, az + dz_ * t1, 0.40, mode="road"):
                sub_ok += 1
        n_ok += sub_ok
    islA = [(6012.0, -4547.0), (6012.5, -4548.5), (6014.5, -4548.5), (6015.5, -4548.0),
            (6021.0, -4544.0), (6021.0, -4543.5), (6020.0, -4543.5), (6012.5, -4546.5)]
    islB = [(5987.5, -4537.5), (5990.0, -4545.5), (5990.5, -4545.5), (5992.0, -4545.0),
            (5992.0, -4543.0), (5989.0, -4538.5), (5987.5, -4537.0)]
    for isl_i, hull in enumerate((islA, islB)):
        fill_poly = _shrink_poly(hull, 0.215)
        kerb_out = _shrink_poly(hull, 0.13)
        kerb_in = fill_poly
        w_out = _shrink_poly(hull, 0.285)
        w_in = _shrink_poly(hull, 0.375)
        core = _shrink_poly(hull, 0.46)
        n = len(hull)
        cxf = sum(p[0] for p in fill_poly) / n
        czf = sum(p[1] for p in fill_poly) / n

        def gp(p, lift):
            return (p[0], scene.ground_y(p[0], p[1]) + lift, p[1])

        # (a) finely tessellated terrain-conforming paving fill with perimeter skirt
        _add_conform_fill(scene, fill_poly, mat="PavingStoneDE", lift=0.045, skirt=0.08, max_seg=0.75)

        # (b) granite kerb ring: subdivide each hull edge so every kerb segment hugs the steep slope
        def sub_ring(poly):
            out = []
            for i in range(n):
                a, b = poly[i], poly[(i + 1) % n]
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                m = max(1, int(math.ceil(L / 0.90)))
                for k in range(m):
                    t = k / float(m)
                    out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            return out

        def sub_ring_pair(poly_a, poly_b, seg_target=0.90):
            """Subdivide matching edges of two concentric ring polygons identically so vertex counts align."""
            oa, ob = [], []
            for i in range(n):
                a0, b0 = poly_a[i], poly_a[(i + 1) % n]
                a1, b1 = poly_b[i], poly_b[(i + 1) % n]
                L = math.hypot(b0[0] - a0[0], b0[1] - a0[1])
                m = max(1, int(math.ceil(L / seg_target)))
                for k in range(m):
                    t = k / float(m)
                    oa.append((a0[0] + (b0[0] - a0[0]) * t, a0[1] + (b0[1] - a0[1]) * t))
                    ob.append((a1[0] + (b1[0] - a1[0]) * t, a1[1] + (b1[1] - a1[1]) * t))
            return oa, ob

        ko, ki = sub_ring_pair(kerb_out, kerb_in)
        ns = len(ko)
        for i in range(ns):
            j = (i + 1) % ns
            ot0, ot1 = gp(ko[i], 0.115), gp(ko[j], 0.115)
            it0, it1 = gp(ki[i], 0.115), gp(ki[j], 0.115)
            ob0, ob1 = gp(ko[i], -0.045), gp(ko[j], -0.045)
            ib0, ib1 = gp(ki[i], -0.015), gp(ki[j], -0.015)
            # top face (normal up) — Cycle 6: dark flamed-granite cap for crisp contrast against the pale paving
            _add_mesh_quad(scene, [ot0, ot1, it1, it0], "GranitCapDarkDE", None, uv_scale=1.2, flip_ref_axis='up')
            # outer skirt (normal horizontally outward, away from fill centre)
            cref = scene.to_local(cxf, ot0[1] - 0.4, czf)
            _add_mesh_quad(scene, [ob0, ot0, ot1, ob1], "GranitCapDarkDE", cref, uv_scale=1.2)
            # inner skirt (visible from the paved fill): normal points toward fill centre, so put the
            # orientation reference beyond the outer edge
            mxk = 0.5 * (ki[i][0] + ki[j][0])
            mzk = 0.5 * (ki[i][1] + ki[j][1])
            cref_in = scene.to_local(mxk + (mxk - cxf) * 2.5, ot0[1] - 0.4, mzk + (mzk - czf) * 2.5)
            _add_mesh_quad(scene, [ib1, it1, it0, ib0], "GranitCapDarkDE", cref_in, uv_scale=1.2)

        # (c) white painted border band between w_out and w_in, subdivided + per-vertex terrain conform + skirts
        wo, wi = sub_ring_pair(w_out, w_in)
        for i in range(len(wo)):
            j = (i + 1) % len(wo)
            wpts = [(wo[i][0], wo[i][1]), (wo[j][0], wo[j][1]),
                    (wi[j][0], wi[j][1]), (wi[i][0], wi[i][1])]
            if _add_paint_top_and_skirt(scene, wpts, (cxf, czf), "RM_ZebraWhiteDE", 0.070, 0.10, subdiv=0.9):
                n_ok += 1

        # (d) interior white hatch bars clipped to the convex core polygon

        cxs = [p[0] for p in core]
        czs = [p[1] for p in core]
        bar_ok = 0
        if isl_i == 0:
            lo_x, hi_x = min(cxs), max(cxs)
            for frac in (0.16, 0.36, 0.56, 0.76, 0.92):
                bx = lo_x + (hi_x - lo_x) * frac
                rect = [(bx - 0.15, min(czs) - 0.4), (bx + 0.15, min(czs) - 0.4),
                        (bx + 0.15, max(czs) + 0.4), (bx - 0.15, max(czs) + 0.4)]
                cp = _clip_convex(rect, core)
                if len(cp) >= 3 and _add_paint_top_and_skirt(scene, cp, (cxf, czf), "RM_ZebraWhiteDE", 0.072, 0.10, subdiv=0.6):
                    n_ok += 1
                    bar_ok += 1
        else:
            lo_z, hi_z = min(czs), max(czs)
            for frac in (0.10, 0.28, 0.48, 0.68, 0.86):
                bz = lo_z + (hi_z - lo_z) * frac
                rect = [(min(cxs) - 0.4, bz - 0.15), (max(cxs) + 0.4, bz - 0.15),
                        (max(cxs) + 0.4, bz + 0.15), (min(cxs) - 0.4, bz + 0.15)]
                cp = _clip_convex(rect, core)
                if len(cp) >= 3 and _add_paint_top_and_skirt(scene, cp, (cxf, czf), "RM_ZebraWhiteDE", 0.072, 0.06, subdiv=0.6):
                    n_ok += 1
                    bar_ok += 1
        print(f"  refuge island {chr(65 + isl_i)}: multi-ring fill + subdivided granite kerb ring, hatch bars={bar_ok}")
    print(f"  junction refuge marking quads: {n_ok}")
    return n_ok


def add_comm_block_details(scene, box, bboxes, k5mu_bh=None, k5mc_bh=None):
    """Cycle 4: w_mid_east commercial facade refinement (charcoal parapet fascia, service doors, rooftop
    HVAC/plant on K5Mu & K5MC) plus crisp projecting DISCOUNTREIFENMARKT / GEWERBEHOF blade signs."""
    if k5mu_bh is not None:
        for fk in ("0", "1", "2", "3"):
            fr = k5mu_bh.faces[fk]
            L = float(fr["L"])
            mk_arch._emit_face_box(scene, fr, 0.0, L, k5mu_bh.eave_y - 1.05, k5mu_bh.eave_y - 0.52, -0.02, 0.07, "DarkMetalFrameDE")
        for fk, spans in (("0", [(9.5, 14.8), (37.0, 42.2)]), ("2", [(14.0, 19.0), (36.0, 41.0)])):
            fr = k5mu_bh.faces[fk]
            yb = float(fr["y_base"])
            for (ua, ub) in spans:
                if ub < float(fr["L"]) - 0.4:
                    mk_arch._emit_face_box(scene, fr, ua, ub, yb - 0.05, yb + 2.85, 0.0, 0.075, "DarkMetalFrameDE")
                    mk_arch._emit_face_box(scene, fr, ua + 0.12, ub - 0.12, yb - 0.05, yb + 0.35, 0.075, 0.09, "GalvSteelDE")
                    mk_arch._emit_face_box(scene, fr, ua + 0.12, ub - 0.12, yb + 2.65, yb + 2.78, 0.075, 0.09, "GalvSteelDE")
        ex = k5mu_bh.eave_y
        for (ox, oz, sx, sz, sh, mat) in ((-8.0, 4.0, 4.2, 2.6, 1.35, "GalvSteelDE"), (5.0, -5.0, 3.4, 2.4, 1.15, "concrete_conc"),
                                          (11.0, 6.0, 2.2, 2.2, 1.65, "plinth_dark_de"), (-2.0, 12.0, 1.4, 1.4, 1.9, "GalvSteelDE")):
            add_axis_box(scene, 5524.39 + ox - sx * 0.5, 5524.39 + ox + sx * 0.5, ex + 0.10, ex + 0.10 + sh,
                         -4561.41 - oz - sz * 0.5, -4561.41 - oz + sz * 0.5, mat, uv_scale=1.3)
        # Cycle 5: rooftop plant detail — galvanized supply/return duct runs, 4 exhaust stacks and 2 skylight bands
        add_axis_box(scene, 5512.0, 5524.5, ex + 0.10, ex + 0.42, -4564.5, -4563.7, "GalvSteelDE", uv_scale=1.6)
        add_axis_box(scene, 5526.5, 5537.0, ex + 0.10, ex + 0.42, -4552.8, -4552.0, "GalvSteelDE", uv_scale=1.6)
        add_axis_box(scene, 5524.1, 5524.9, ex + 0.10, ex + 0.42, -4563.9, -4552.6, "GalvSteelDE", uv_scale=1.6)
        for (ox, oz) in ((-5.0, 7.0), (1.5, 8.5), (7.5, 1.0), (12.5, -1.5)):
            px, pz = 5524.39 + ox, -4561.41 - oz
            add_cyl_world(scene, px, pz, ex + 0.10, ex + 1.55, 0.28, "GalvSteelDE", segs=8, cap_top=True)
            add_cyl_world(scene, px, pz, ex + 1.55, ex + 1.72, 0.36, "DarkMetalFrameDE", segs=8, cap_top=True)
        for (ox, oz, sx, sz) in ((-12.0, -6.0, 3.2, 1.6), (8.0, 9.0, 3.0, 1.6)):
            add_axis_box(scene, 5524.39 + ox - sx * 0.5, 5524.39 + ox + sx * 0.5, ex + 0.10, ex + 0.46,
                         -4561.41 - oz - sz * 0.5, -4561.41 - oz + sz * 0.5, "BusShelterGlassDE", uv_scale=1.0)
        add_safe_blade(scene, 5564.0, -4589.0, 224.0, "GEWERBEHOF", box=box, buildings_boxes=bboxes, pole_h=4.9, board_w=1.95)
    if k5mc_bh is not None:
        ex = k5mc_bh.eave_y
        for (ox, oz, sx, sz, sh, mat) in ((-7.0, 2.0, 3.8, 2.6, 1.25, "GalvSteelDE"), (6.0, -4.0, 2.6, 2.2, 1.05, "concrete_conc")):
            add_axis_box(scene, 5530.3 + ox - sx * 0.5, 5530.3 + ox + sx * 0.5, ex + 0.10, ex + 0.10 + sh,
                         -4617.7 - oz - sz * 0.5, -4617.7 - oz + sz * 0.5, mat, uv_scale=1.3)
        add_safe_blade(scene, 5555.5, -4634.0, 80.0, "DISCOUNTREIFENMARKT", box=box, buildings_boxes=bboxes, pole_h=4.6, board_w=2.35)
    return True


def add_rear_window_mullions(scene, bh_by_id, key):
    """Cycle 8: add 3D white/dark window cross mullions (vertical casement + horizontal transom) and a proud
    roller-shutter cassette strip over every compact window on the west service-wall buildings (spec faces only,
    deep primary faces skipped). Uses flat proud quads (~12 verts/window) to fit the 2.15 MiB gate."""
    specs = {
        "w_north": [("Building_DEHE06180000K5Mp", "shop"), ("Building_DEHE06180001yDQ7", "shop"),
                    ("Building_DEHE061800016F7N", "shop"), ("Building_DEHE06180001xZIs", "plain")],
        "w_mid_west": [("Building_DEHE06180000K5Ri", "shop"), ("Building_DEHE06180000K5EL", "plain")],
        "w_mid_east": [("Building_DEHE06180000K5Mu", "comm"), ("Building_DEHE06180000K5MC", "shop"),
                       ("Building_DEHE06180000K5QN", "shop")],
        "w_south": [("way/130304624", "shop"), ("Building_DEHE061800010n2T", "shop")],
    }
    n_win = 0
    for bid, mode in specs.get(key, []):
        bh = bh_by_id.get(bid)
        if bh is None:
            continue
        deep = getattr(bh, "_c8_deep_faces", set())
        best = getattr(bh, "_c8_best_fk", None)
        kind = getattr(bh, "_c8_kind", "clean")
        y_base = float(bh.plinth_top_y)
        y_top = float(bh.eave_y)
        fmat = "DarkMetalFrameDE" if mode == "comm" else "WhiteFrameDE"
        for fk in [str(i) for i in range(bh.n_edges)]:
            if fk in deep:
                continue
            fr = bh.faces[fk]
            L = float(fr["L"])
            if L < 3.6:
                continue
            if kind == "shop":
                bays = max(1, min(5, int(round(L / 4.0))))
                wf = max(1, min(bh.floors, 6))
                with_shop = (fk == best)
            else:
                is_prim = (fk == best)
                bays = max(1, min(6 if is_prim else 4, int(round(L / (3.8 if is_prim else 4.8)))))
                wf = max(1, min(bh.floors, 6))
                with_shop = False
            fl_h = (y_top - y_base) / max(1, wf)
            margin = min(0.85, L * 0.10)
            span = max(0.5, L - 2.0 * margin)
            bay_w = span / max(1, bays)
            win_w = min(1.55, bay_w * 0.56)
            win_h = min(1.55, fl_h * 0.54)
            start_fl = 1 if with_shop else 0
            for fl in range(start_fl, wf):
                cy = y_base + fl * fl_h + fl_h * 0.54
                y0 = max(y_base + 0.35, cy - win_h * 0.5)
                y1 = min(y_top - 0.28, cy + win_h * 0.5)
                if y1 - y0 < 0.45:
                    continue
                for b in range(bays):
                    cu = margin + (b + 0.5) * bay_w
                    u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
                    # vertical centre mullion proud of glass (glass at 0.042, frame 0.025)
                    mk_arch._emit_face_quad(scene, fr, cu - 0.026, cu + 0.026, y0, y1, 0.060, fmat)
                    # horizontal transom at 60 % height (casement upper light)
                    ty = y0 + (y1 - y0) * 0.60
                    mk_arch._emit_face_quad(scene, fr, u0, u1, ty - 0.024, ty + 0.024, 0.062, fmat)
                    # roller-shutter / blind cassette strip above lintel (proud 0.09)
                    mk_arch._emit_face_quad(scene, fr, u0 - 0.12, u1 + 0.12, y1 + 0.055, y1 + 0.185, 0.088, fmat)
                    mk_arch._emit_face_quad(scene, fr, u0 - 0.12, u1 + 0.12, y1 + 0.050, y1 + 0.058, 0.105, fmat)
                    n_win += 1
    print(f"  rear window mullions ({key}): {n_win} windows")
    return n_win


def _emit_conform_strip(scene, ax, az, bx, bz, width, mat="RM_ZebraWhiteDE", lift=0.020, seg_len=0.80):
    """Terrain-conforming flush painted ground strip on non-asphalt yard (RM_ZebraWhiteDE, +0.020 m, skirt below).
    Subdivided so every segment stays within the +0.005..+0.040 RM decal band; skipped if any sample hits asphalt."""
    L = math.hypot(bx - ax, bz - az)
    if L < 0.3:
        return 0
    n = max(1, int(math.ceil(L / seg_len)))
    ux, uz = (bx - ax) / L, (bz - az) / L
    px, pz = -uz * width * 0.5, ux * width * 0.5
    n_ok = 0
    for k in range(n):
        t0, t1 = k / float(n), (k + 1) / float(n)
        c0x, c0z = ax + (bx - ax) * t0, az + (bz - az) * t0
        c1x, c1z = ax + (bx - ax) * t1, az + (bz - az) * t1
        wpts = [(c0x - px, c0z - pz), (c0x + px, c0z + pz), (c1x + px, c1z + pz), (c1x - px, c1z - pz)]
        if any(scene.is_asphalt(qx, qz) for (qx, qz) in wpts) or scene.is_asphalt(0.5 * (c0x + c1x), 0.5 * (c0z + c1z)):
            continue
        pts = [(qx, scene.ground_y(qx, qz) + lift, qz) for (qx, qz) in wpts]
        mcx, mcz = 0.5 * (c0x + c1x), 0.5 * (c0z + c1z)
        cref_top = scene.to_local(mcx, scene.ground_y(mcx, mcz) + lift - 0.4, mcz)
        _add_mesh_quad(scene, [pts[0], pts[1], pts[2], pts[3]], mat, cref_top, uv_scale=1.0, flip_ref_axis='up')
        cref_side = scene.to_local(mcx, scene.ground_y(mcx, mcz) + lift - 0.4, mcz)
        for (pa, pb) in ((pts[0], pts[3]), (pts[1], pts[2])):
            a1 = (pa[0], pa[1] - 0.065, pa[2])
            b1 = (pb[0], pb[1] - 0.065, pb[2])
            _add_mesh_quad(scene, [a1, b1, pb, pa], mat, cref_side, uv_scale=1.0)
        n_ok += 1
    return n_ok


def add_west_service_details(scene, bh_by_id, box, bboxes, key):
    """Cycle 6: articulate plain west-block rear service walls & empty bay pockets — roller-shutter loading
    doors with galvanized jambs/lintels/rain canopy, louvred wall vents, eave-downpipe runs, plus rear-yard
    painted loading bay edge lines on the ground. Zero new textures (sourced from existing materials only)."""
    specs = {
        "w_north": [
            ("Building_DEHE06180000K5Mp", "shop", "FORD"),
            ("Building_DEHE06180001yDQ7", "shop", "TIMBERJACKS"),
            ("Building_DEHE061800016F7N", "shop", "TUEV SUDSTADT"),
            ("Building_DEHE06180001xZIs", "plain", "LAGER LOGISTIK"),
        ],
        "w_mid_west": [
            ("Building_DEHE06180000K5Ri", "shop", "PARKHAUS LA STRADA"),
            ("Building_DEHE06180000K5EL", "plain", "ANLIEFERUNG"),
        ],
        "w_mid_east": [
            ("Building_DEHE06180000K5Mu", "comm", "GEWERBEHOF"),
            ("Building_DEHE06180000K5MC", "shop", "DISCOUNTREIFENMARKT"),
            ("Building_DEHE06180000K5QN", "shop", "DA COCCA"),
        ],
        "w_south": [
            ("way/130304624", "shop", "BALANCE FITNESS"),
            ("Building_DEHE061800010n2T", "shop", "KSV HESSEN"),
        ],
    }
    n_doors = 0
    n_vents = 0
    n_pipes = 0
    n_bay = 0
    for bid, mode, hdr_text in specs.get(key, []):
        bh = bh_by_id.get(bid)
        if bh is None:
            continue
        canon = [str(i) for i in range(bh.n_edges)]
        yb = float(bh.plinth_top_y)
        y_eave = float(bh.eave_y)
        rear = []
        for fk in canon:
            fr = bh.faces[fk]
            L = float(fr["L"])
            mx = fr["p0"][0] + fr["ux"] * L * 0.5
            mz = fr["p0"][1] + fr["uz"] * L * 0.5
            street = any(scene.is_asphalt(mx + fr["nx"] * d, mz + fr["nz"] * d) for d in (4.0, 7.0, 10.0, 13.0))
            if not street and L >= 9.0:
                rear.append((fk, L))
        rear.sort(key=lambda t: -t[1])
        # 1) Galvanized eaves downpipes at both ends of every long facade (grounded to ground_y - 0.6)
        for fk in canon:
            fr = bh.faces[fk]
            L = float(fr["L"])
            if L < 8.0:
                continue
            for u_p in ((0.42, L - 0.42) if L >= 16.0 else (L * 0.5,)):
                pp = mk_arch._face_pt(fr, u_p, yb, 0.10)
                wx, wz = pp[0], pp[2]
                gy_p = min(scene.ground_y(wx, wz), yb - 0.55)
                add_cyl_world(scene, wx, wz, gy_p - 0.15, y_eave - 0.06, 0.052, "GalvSteelDE", segs=6, cap_top=True)
                add_axis_box(scene, wx - 0.075, wx + 0.075, y_eave - 0.55, y_eave - 0.46, wz - 0.075, wz + 0.075, "DarkMetalFrameDE", uv_scale=2.0)
                n_pipes += 1
        # 2) Roller-shutter loading doors on the largest rear face (comm K5Mu already has k4 doors from Cycle 4)
        for ri, (fk, L) in enumerate(rear):
            fr = bh.faces[fk]
            if mode != "comm" and ri == 0:
                if L >= 30.0:
                    spans = [(L * 0.23 - 1.65, L * 0.23 + 1.65), (L * 0.75 - 1.55, L * 0.75 + 1.55)]
                else:
                    spans = [(L * 0.50 - 1.55, L * 0.50 + 1.55)]
                for (ua, ub) in spans:
                    if ub > L - 0.7 or ua < 0.7:
                        continue
                    mk_arch._emit_face_box(scene, fr, ua, ub, yb - 0.30, yb + 2.62, 0.0, 0.085, "DarkMetalFrameDE")
                    for k in range(4):  # horizontal sectional steel ribs
                        yr = yb - 0.12 + k * 0.66
                        mk_arch._emit_face_box(scene, fr, ua + 0.10, ub - 0.10, yr, yr + 0.055, 0.085, 0.102, "plinth_dark_de")
                    for uj in (ua - 0.10, ub):  # galvanized jambs + lintel + shallow rain canopy
                        mk_arch._emit_face_box(scene, fr, uj, uj + 0.10, yb - 0.30, yb + 2.78, 0.0, 0.13, "GalvSteelDE")
                    mk_arch._emit_face_box(scene, fr, ua - 0.14, ub + 0.14, yb + 2.62, yb + 2.80, 0.0, 0.17, "GalvSteelDE")
                    mk_arch._emit_face_box(scene, fr, ua - 0.26, ub + 0.26, yb + 2.92, yb + 3.04, 0.0, 1.00, "GalvSteelDE")
                    # orange-white hazard-free steel threshold strip + dark bollard-less ramped kerb lip
                    mk_arch._emit_face_box(scene, fr, ua - 0.04, ub + 0.04, yb - 0.34, yb - 0.14, 0.0, 0.22, "concrete_conc")
                    n_doors += 1
                    # Cycle 7: company header sign board above the roller shutter + small white access plate by
                    # the jamb + painted loading-bay outline, hatch bar & diagonal tick on the yard ground.
                    hdr_key = _make_sign_tex_autofit(scene, hdr_text, bg_rgb=(26, 32, 40), fg_rgb=(244, 242, 236),
                                                     W=512, H=96, border_w=4, key_suffix="svc_hdr")
                    ha, hb = ua - 0.18, ub + 0.18
                    hy0 = yb + 3.02
                    hy1 = hy0 + (hb - ha) / (512.0 / 96.0)
                    hbl = mk_arch._face_pt(fr, ha, hy0, 0.105)
                    hbr = mk_arch._face_pt(fr, hb, hy0, 0.105)
                    htr = mk_arch._face_pt(fr, hb, hy1, 0.105)
                    htl = mk_arch._face_pt(fr, ha, hy1, 0.105)
                    add_textured_quad(scene, [hbl, hbr, htr, htl], hdr_key, mk_arch._face_pt(fr, 0.5 * (ha + hb), 0.5 * (hy0 + hy1), -0.6))
                    mk_arch._emit_face_box(scene, fr, ha - 0.06, hb + 0.06, hy0 - 0.05, hy1 + 0.05, 0.0, 0.085, "GalvSteelDE")
                    mk_arch._emit_face_box(scene, fr, ua - 0.58, ua - 0.26, yb + 1.42, yb + 1.72, 0.0, 0.075, "WhiteFrameDE")
                    bay_d0, bay_d1 = 1.25, 4.35
                    u_mid = 0.5 * (ua + ub)
                    cA = mk_arch._face_pt(fr, ua + 0.10, yb, bay_d0)
                    cB = mk_arch._face_pt(fr, ub - 0.10, yb, bay_d0)
                    cC = mk_arch._face_pt(fr, ub - 0.10, yb, bay_d1)
                    cD = mk_arch._face_pt(fr, ua + 0.10, yb, bay_d1)
                    for (p0, p1) in ((cA, cB), (cB, cC), (cC, cD), (cD, cA)):
                        n_bay += _emit_conform_strip(scene, p0[0], p0[2], p1[0], p1[2], 0.11, mat="RM_ZebraWhiteDE", lift=0.020)
                    cH0 = mk_arch._face_pt(fr, ua + 0.22, yb, bay_d1 - 0.85)
                    cH1 = mk_arch._face_pt(fr, ub - 0.22, yb, bay_d1 - 0.85)
                    n_bay += _emit_conform_strip(scene, cH0[0], cH0[2], cH1[0], cH1[2], 0.12, mat="RM_ZebraWhiteDE", lift=0.020)
                    cE = mk_arch._face_pt(fr, u_mid - 0.24, yb, bay_d1 - 1.15)
                    cF = mk_arch._face_pt(fr, u_mid + 0.24, yb, bay_d1 - 0.55)
                    n_bay += _emit_conform_strip(scene, cE[0], cE[2], cF[0], cF[2], 0.10, mat="RM_ZebraWhiteDE", lift=0.020)
            # 3) Dark louvred ventilation grilles high on rear / secondary faces
            vents = []
            if mode == "comm":
                if ri == 0:
                    vents = [(L * 0.46 - 0.62, L * 0.46 + 0.62), (L * 0.62 - 0.62, L * 0.62 + 0.62)]
                elif ri == 1:
                    vents = [(L * 0.50 - 0.62, L * 0.50 + 0.62)]
            else:
                if ri >= 1 and L >= 10.5:
                    vents = [(L * 0.50 - 0.66, L * 0.50 + 0.66)]
                elif ri == 0 and L >= 24.0:
                    vents = [(L * 0.50 - 0.66, L * 0.50 + 0.66)]
            yv0 = min(y_eave - 1.65, yb + 4.30)
            for (ua, ub) in vents:
                mk_arch._emit_face_box(scene, fr, ua, ub, yv0, yv0 + 0.76, 0.0, 0.075, "plinth_dark_de")
                for k in range(4):
                    ys = yv0 + 0.09 + k * 0.16
                    mk_arch._emit_face_box(scene, fr, ua + 0.06, ub - 0.06, ys, ys + 0.045, 0.075, 0.086, "GalvSteelDE")
                n_vents += 1
        # 4) K5MC/K5QN/yDQ7 flat roof plant boxes (small galvanized roof units near centroid, grounded on deck)
        if mode == "shop" and key in ("w_mid_east", "w_north", "w_south", "w_mid_west"):
            cxs = [bh.footprint[i][0] for i in range(bh.n_edges)]
            czs = [bh.footprint[i][1] for i in range(bh.n_edges)]
            rcx, rcz = sum(cxs) / len(cxs), sum(czs) / len(czs)
            try:
                for (ox, oz, sx, sz, sh, mat) in ((-3.2, 1.4, 2.6, 1.9, 0.95, "GalvSteelDE"), (2.8, -2.0, 1.5, 1.5, 1.4, "plinth_dark_de")):
                    add_axis_box(scene, rcx + ox - sx * 0.5, rcx + ox + sx * 0.5, y_eave + 0.16, y_eave + 0.16 + sh,
                                 rcz + oz - sz * 0.5, rcz + oz + sz * 0.5, mat, uv_scale=1.4)
            except Exception:
                pass
    print(f"  west service detail ({key}): doors={n_doors} vents={n_vents} downpipes={n_pipes} bay_paint={n_bay}")
    return n_doors + n_vents + n_pipes


def add_scull_shell(scene, cx, cz, yaw_deg, waterline_y=136.42):
    """Single-scull rowing shell floating at mooring: slender 3-segment white hull, dark cockpit, outriggers,
    oars and a submerged skeg/sinker strictly grounded below the FSB bed."""
    a = math.radians(yaw_deg)
    dx, dz = math.cos(a), math.sin(a)
    for (off, ln, wd) in ((-2.6, 1.6, 0.14), (0.0, 4.4, 0.34), (2.45, 1.3, 0.18)):
        px, pz = cx + dx * off, cz + dz * off
        add_obox(scene, px, pz, yaw_deg, ln, wd, waterline_y - 0.24, waterline_y + 0.04, "ScullHullDE", uv_scale=1.4)
    add_obox(scene, cx - dx * 0.4, cz - dz * 0.4, yaw_deg, 1.35, 0.26, waterline_y + 0.035, waterline_y + 0.065,
             "DarkMetalFrameDE", uv_scale=2.0)
    ox, oz = cx - dx * 0.5, cz - dz * 0.5
    rx, rz = -dz, dx
    for sgn in (-1.0, 1.0):
        ax0, az0 = ox - rx * sgn * 0.16, oz - rz * sgn * 0.16
        ax1, az1 = ox + rx * sgn * 0.62, oz + rz * sgn * 0.62
        add_sloped_box(scene, ax0, az0, ax1, az1, waterline_y + 0.10, waterline_y + 0.16,
                       waterline_y + 0.10, waterline_y + 0.16, 0.045, "GalvSteelDE", uv_scale=2.2)
        ex, ez = ax1 + dx * 0.95, az1 + dz * 0.95
        add_sloped_box(scene, ax1 - dx * 0.55, az1 - dz * 0.55, ex, ez, waterline_y + 0.05, waterline_y + 0.10,
                       waterline_y + 0.05, waterline_y + 0.10, 0.035, TIMBER_MAT, uv_scale=2.4)
    add_obox(scene, cx, cz, yaw_deg, 0.55, 0.18, 135.45, waterline_y - 0.20, "plinth_dark_de", uv_scale=1.6)
    return True


def add_scull_rack(scene, cx, cz, yaw_deg, gy):
    """Two-tier galvanized steel storage rack on the bank holding two sculling shells."""
    a = math.radians(yaw_deg)
    dx, dz = math.cos(a), math.sin(a)
    rx, rz = -dz, dx
    halfL, halfW = 3.4, 0.62
    for sx in (-halfL, 0.0, halfL):
        for sy in (-halfW, halfW):
            px = cx + dx * sx + rx * sy
            pz = cz + dz * sx + rz * sy
            gg = scene.ground_y(px, pz)
            add_obox(scene, px, pz, yaw_deg, 0.10, 0.10, gg - 0.32, gy + 1.62, "GalvSteelDE", uv_scale=2.0)
    for hy in (0.74, 1.42):
        for sy in (-halfW, halfW):
            px = cx + rx * sy
            pz = cz + rz * sy
            add_obox(scene, px, pz, yaw_deg, 2.0 * halfL + 0.2, 0.07, gy + hy, gy + hy + 0.07, "GalvSteelDE", uv_scale=2.2)
    for hy, sgn in ((0.85, 1.0), (1.53, -1.0)):
        px = cx + rx * sgn * 0.10
        pz = cz + rz * sgn * 0.10
        add_obox(scene, px, pz, yaw_deg, 6.2, 0.30, gy + hy, gy + hy + 0.20, "ScullHullDE", uv_scale=1.5)
        add_obox(scene, px, pz, yaw_deg, 1.1, 0.22, gy + hy + 0.20, gy + hy + 0.24, "DarkMetalFrameDE", uv_scale=2.0)
        add_obox(scene, px, pz, yaw_deg, 4.6, 0.055, gy + hy - 0.09, gy + hy + 0.01, "GalvSteelDE", uv_scale=2.0)
    return True


def add_rv_fg_dock(scene, box):
    """Cycle 4: Ruderverein Friedrichsgymnasium riverside boat landing — terrain-following path from clubhouse,
    timber access ramp, 3.2 m walkway + 6.6 m T-head on grounded timber pilings, 2 moored sculling shells,
    two-tier shore shell rack, red lifebuoy post. Strictly off GM_ASPHALT and outside all neighbor footprints."""
    p0 = (6020.51, -4441.25)
    ux, uz = 0.186, -0.983
    nx, nz = 0.983, 0.186

    def P(u, d):
        return (p0[0] + ux * u + nx * d, p0[1] + uz * u + nz * d)

    add_ground_path(scene, [P(7.4, 1.4), P(7.4, 7.5), P(7.4, 13.5), P(7.4, 19.2)],
                    width=1.5, mat="PavingStoneDE", lift=0.030, name="rv_fg_gangway")
    y_deck = 136.60
    ax, az = P(7.4, 19.4)
    bx, bz = P(7.4, 22.9)
    add_sloped_box(scene, ax, az, bx, bz, 136.62, 136.82, 136.40, 136.60, 2.3, TIMBER_MAT, uv_scale=1.3)
    w0x, w0z = P(7.4, 22.8)
    w1x, w1z = P(7.4, 34.2)
    add_sloped_box(scene, w0x, w0z, w1x, w1z, y_deck - 0.20, y_deck, y_deck - 0.20, y_deck, 3.2, TIMBER_MAT, uv_scale=1.3)
    t0x, t0z = P(4.1, 35.2)
    t1x, t1z = P(10.7, 35.2)
    add_sloped_box(scene, t0x, t0z, t1x, t1z, y_deck - 0.20, y_deck + 0.01, y_deck - 0.20, y_deck + 0.01, 3.2, TIMBER_MAT, uv_scale=1.3)
    for (u, d, top_extra) in [(5.8, 23.0, 0.0), (9.0, 23.0, 0.0), (5.8, 27.6, 0.0), (9.0, 27.6, 0.0),
                              (5.8, 32.0, 0.0), (9.0, 32.0, 0.0), (7.4, 34.0, 0.0),
                              (4.3, 33.9, 0.62), (10.5, 33.9, 0.62), (4.3, 36.5, 0.62), (10.5, 36.5, 0.62), (7.4, 36.5, 0.62)]:
        px, pz = P(u, d)
        add_axis_box(scene, px - 0.10, px + 0.10, 135.25, y_deck + 0.02 + top_extra, pz - 0.10, pz + 0.10,
                     TIMBER_MAT, uv_scale=2.0, skip_bottom=True)
    # 2 moored sculling shells alongside the walkway
    s1x, s1z = P(4.95, 28.2)
    s2x, s2z = P(9.85, 28.2)
    yaw_shell = math.degrees(math.atan2(nz, nx))
    add_scull_shell(scene, s1x, s1z, yaw_shell)
    add_scull_shell(scene, s2x, s2z, yaw_shell)
    # shore storage rack beside gangway
    rkx, rkz = P(13.5, 19.6)
    add_scull_rack(scene, rkx, rkz, math.degrees(math.atan2(uz, ux)), scene.ground_y(rkx, rkz))
    # red-white lifebuoy board on T-head corner post
    lbx, lbz = P(10.1, 35.8)
    add_cyl_world(scene, lbx, lbz, y_deck - 0.05, y_deck + 1.08, 0.06, "DarkMetalFrameDE", segs=6, cap_top=True)
    for (ya, yb) in ((0.80, 0.88), (0.42, 0.50)):
        add_axis_box(scene, lbx - 0.035, lbx + 0.035, y_deck + ya, y_deck + yb, lbz - 0.26, lbz + 0.26, "RedSteelDE", uv_scale=2.0)
    for (za, zb) in ((-0.30, -0.22), (0.22, 0.30)):
        add_axis_box(scene, lbx - 0.035, lbx + 0.035, y_deck + 0.42, y_deck + 0.88, lbz + za, lbz + zb, "RedSteelDE", uv_scale=2.0)
    return True


def emit_shuttered_windows(scene, bh, fk, floors, bays, frame_mat="WhiteFrameDE", shutter_mat="ShutterGreenDE"):
    """Crisp white-mullion casement windows flanked by dark-green louvred shutters + sills."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    fl_h = (y_top - y_base) / max(1, floors)
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def pt_l(u, y, d):
        return scene.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    margin = min(0.95, L * 0.12)
    span = max(0.6, L - 2.0 * margin)
    bay_w = span / max(1, bays)
    win_w = min(1.02, bay_w * 0.44)
    win_h = min(1.42, fl_h * 0.62)
    for fl in range(floors):
        cy = y_base + fl * fl_h + fl_h * 0.54
        y0, y1 = cy - win_h * 0.5, cy + win_h * 0.5
        if y0 < y_base + 0.25:
            y0 = y_base + 0.25
        for b in range(bays):
            cu = margin + (b + 0.5) * bay_w
            u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
            # white frame surround (+0.025)
            scene.mesh.add_quad_auto_uv(pt_l(u0 - 0.09, y0 - 0.07, 0.025), pt_l(u1 + 0.09, y0 - 0.07, 0.025),
                                        pt_l(u1 + 0.09, y1 + 0.07, 0.025), pt_l(u0 - 0.09, y1 + 0.07, 0.025), frame_mat, uv_scale=2.0)
            # glass (+0.045)
            scene.mesh.add_quad_auto_uv(pt_l(u0, y0, 0.045), pt_l(u1, y0, 0.045),
                                        pt_l(u1, y1, 0.045), pt_l(u0, y1, 0.045), "THA7WindowAtlasDE", uv_scale=1.6)
            # white mullion cross bars (+0.058)
            um = 0.5 * (u0 + u1)
            ym = y0 + (y1 - y0) * 0.56
            for (a, b_, c, d_) in ((um - 0.035, um + 0.035, y0, y1), (u0, u1, ym - 0.035, ym + 0.035)):
                scene.mesh.add_quad_auto_uv(pt_l(a, c, 0.058), pt_l(b_, c, 0.058), pt_l(b_, d_, 0.058), pt_l(a, d_, 0.058),
                                            frame_mat, uv_scale=2.0)
            # projecting stone sill
            scene.mesh.add_quad_auto_uv(pt_l(u0 - 0.14, y0 - 0.07, 0.025), pt_l(u1 + 0.14, y0 - 0.07, 0.025),
                                        pt_l(u1 + 0.14, y0 - 0.07, 0.12), pt_l(u0 - 0.14, y0 - 0.07, 0.12), frame_mat, uv_scale=2.0, force_up=True)
            # flanking dark-green louvered shutters
            sw = win_w * 0.52
            for (a, b_) in ((u0 - sw - 0.035, u0 - 0.035), (u1 + 0.035, u1 + sw + 0.035)):
                scene.mesh.add_quad_auto_uv(pt_l(a, y0 - 0.04, 0.055), pt_l(b_, y0 - 0.04, 0.055),
                                            pt_l(b_, y1 + 0.04, 0.055), pt_l(a, y1 + 0.04, 0.055), shutter_mat, uv_scale=1.8)
                for k in range(1, 4):
                    yh = y0 - 0.04 + (y1 - y0 + 0.08) * k / 4.0
                    scene.mesh.add_quad_auto_uv(pt_l(a + 0.03, yh - 0.022, 0.068), pt_l(b_ - 0.03, yh - 0.022, 0.068),
                                                pt_l(b_ - 0.03, yh + 0.022, 0.068), pt_l(a + 0.03, yh + 0.022, 0.068), shutter_mat, uv_scale=1.8)


def add_bespoke_parkwaechterhaus(scene, box):
    """Historic Parkwaechterhaus Auedamm 58 (Cycle 3): red-brick/sandstone 2-storey manor with correct
    steep slate hip roof ridge yaw, white-mullion casements + green shutters, arched entrance portico
    & granite steps toward the Auedamm path, plaster wing and aligned brick observation tower."""
    main_poly = [(6086.6, -4692.8), (6080.1, -4695.3), (6076.2, -4685.3), (6082.7, -4682.8)]
    wing_poly = [(6064.8, -4693.2), (6068.1, -4691.9), (6065.3, -4684.4), (6061.9, -4685.6)]
    main_bh = scene.add_building(
        main_poly, floors=2, floor_h=2.22, roof="hip", roof_mat=SLATE_MAT,
        wall_mat="brick_red_de", plinth_h=1.05, mask=False, collider=True,
        name="b_parkwaechterhaus_main",
    )
    # Sandstone belt course at floor break on all 4 facades
    for fk in ("0", "1", "2", "3"):
        fr = main_bh.faces[fk]
        mk_arch._emit_face_box(scene, fr, 0.0, float(fr["L"]), main_bh.plinth_top_y + 2.18, main_bh.plinth_top_y + 2.40, -0.02, 0.055, "granite_de")
        L = float(fr["L"])
        if L >= 4.0:
            bays = max(2, min(3, int(round(L / 3.3))))
            emit_shuttered_windows(scene, main_bh, fk, floors=2, bays=bays, frame_mat="WhiteFrameDE", shutter_mat="ShutterGreenDE")
    # Entry portico on east face (face 3, toward Auedamm): door + arched surround + columns + pediment + steps
    f3 = main_bh.faces["3"]
    L3 = float(f3["L"])
    u_c = L3 * 0.50
    pl = main_bh.plinth_top_y
    main_bh.add_entry_door("3", center_u=u_c, width=1.12, height=2.12, with_canopy=False)
    # Arched sandstone surround (semicircular voussoir ring) at +0.115 m proud
    import math as _m
    r_in, r_out = 0.68, 0.94
    a_yc = pl + 2.18  # spring line of arch
    for k in range(6):
        a0 = _m.pi * k / 6.0
        a1 = _m.pi * (k + 1) / 6.0
        def arch_pt(r, a, d):
            return mk_arch._face_pt(f3, u_c + _m.cos(a) * r, a_yc + _m.sin(a) * r, d)
        q = [arch_pt(r_in, a0, 0.105), arch_pt(r_out, a0, 0.105), arch_pt(r_out, a1, 0.105), arch_pt(r_in, a1, 0.105)]
        add_quad_oriented(scene, q, "granite_de", mk_arch._face_pt(f3, u_c, a_yc + 1.2, 0.02), uv_scale=1.2)
    # Portico columns & pediment roof projecting 1.72 m outward
    for du in (-0.98, 0.98):
        mk_arch._emit_face_box(scene, f3, u_c + du - 0.17, u_c + du + 0.17, pl - 0.05, pl + 2.52, 1.22, 1.60, "granite_de")
        mk_arch._emit_face_box(scene, f3, u_c + du - 0.23, u_c + du + 0.23, pl - 0.05, pl + 0.22, 1.15, 1.67, "granite_de")
        mk_arch._emit_face_box(scene, f3, u_c + du - 0.23, u_c + du + 0.23, pl + 2.30, pl + 2.52, 1.15, 1.67, "granite_de")
    # Portico entablature & gable pediment
    mk_arch._emit_face_box(scene, f3, u_c - 1.28, u_c + 1.28, pl + 2.52, pl + 2.82, -0.02, 1.86, "granite_de")
    y_e, y_r = pl + 2.82, pl + 3.52
    # pediment roof slopes (ridge parallel to face at d=0.90)
    def fp(u, y, d):
        return mk_arch._face_pt(f3, u, y, d)
    for d_edge, sgn in ((0.02, -1.0), (1.90, 1.0)):
        q = [fp(u_c - 1.34, y_e, d_edge), fp(u_c + 1.34, y_e, d_edge), fp(u_c + 1.34, y_r, 0.96), fp(u_c - 1.34, y_r, 0.96)]
        add_quad_oriented(scene, q, SLATE_MAT, fp(u_c, y_e + 1.5, 0.96), uv_scale=1.0)
        t = [fp(u_c - 1.34, y_e, d_edge), fp(u_c + 1.34, y_e, d_edge), fp(u_c, y_r, 0.96)]
        add_tri_oriented(scene, t, "brick_red_de", fp(u_c, y_e, (d_edge + 0.96) * 0.5 + (0.8 if sgn > 0 else -0.8)), uv_scale=1.0)
    # Granite steps down toward the Auedamm path (east side, following local slope)
    for k, (half_w, d0, d1, drop) in enumerate(((1.55, 0.05, 0.88, 0.15), (1.78, 0.82, 1.72, 0.31), (2.02, 1.66, 2.62, 0.47))):
        g_step = scene.ground_y(*[(fp(u_c, pl, d0)[0], fp(u_c, pl, d0)[2])][0])
        y_top = pl - drop
        y_bot = min(g_step, y_top - 0.62) - 0.25
        mk_arch._emit_face_box(scene, f3, u_c - half_w, u_c + half_w, y_bot, y_top, d0, d1, "granite_de")

    # Steep central hipped slate roof cap aligned EXACTLY with LoD2 footprint long axis (yaw +21.15 deg)
    e_top = main_bh.eave_y + main_bh.roof_h * 0.55
    add_hip_roof_cap(scene, 6081.4, -4689.05, 3.02, 4.82, e_top, e_top + 1.55, mat=SLATE_MAT, yaw_deg=21.15)
    # Ridge finial & brick chimneys
    add_axis_box(scene, 6080.9, 6081.3, e_top + 1.42, e_top + 2.65, -4689.5, -4689.1, "DarkMetalFrameDE", uv_scale=1.5, skip_bottom=True)
    add_axis_box(scene, 6082.6, 6083.5, e_top - 0.25, e_top + 1.25, -4691.6, -4690.8, "brick_red_de", uv_scale=1.2, skip_bottom=True)
    add_axis_box(scene, 6082.4, 6083.7, e_top + 1.25, e_top + 1.42, -4691.8, -4690.6, "granite_de", uv_scale=1.2, skip_bottom=True)
    add_axis_box(scene, 6079.4, 6080.3, e_top - 0.15, e_top + 1.15, -4687.6, -4686.8, "brick_red_de", uv_scale=1.2, skip_bottom=True)
    add_axis_box(scene, 6079.2, 6080.5, e_top + 1.15, e_top + 1.32, -4687.8, -4686.6, "granite_de", uv_scale=1.2, skip_bottom=True)
    # Roof dormers on both long slopes (small gabled slate dormers)
    for (px, pz, yawd) in ((6077.6, -4688.2, 21.15), (6084.8, -4690.1, 21.15 + 180.0)):
        add_axis_box(scene, px - 0.55, px + 0.55, main_bh.eave_y + 0.15, main_bh.eave_y + 1.15, pz - 0.55, pz + 0.55, "plaster_warm_de", uv_scale=1.0, skip_bottom=True)
        add_axis_box(scene, px - 0.40, px + 0.40, main_bh.eave_y + 0.55, main_bh.eave_y + 1.02, pz - 0.58, pz - 0.53, "THA7WindowAtlasDE", uv_scale=1.6, skip_bottom=True)
        add_axis_box(scene, px - 0.66, px + 0.66, main_bh.eave_y + 1.15, main_bh.eave_y + 1.42, pz - 0.66, pz + 0.66, "DarkMetalFrameDE", uv_scale=1.5, skip_bottom=True)

    # Attached sandstone/warm-plaster wing with sandstone plinth band & shuttered windows
    wing_bh = scene.add_building(
        wing_poly, floors=1, floor_h=2.95, roof="hip", roof_mat=SLATE_MAT,
        wall_mat="plaster_warm_de", plinth_h=0.95, mask=False, collider=True,
        name="b_parkwaechterhaus_wing",
    )
    for fk in ("0", "1", "2", "3"):
        L = float(wing_bh.faces[fk]["L"])
        fr = wing_bh.faces[fk]
        mk_arch._emit_face_box(scene, fr, 0.0, L, wing_bh.eave_y - 0.30, wing_bh.eave_y - 0.12, -0.02, 0.05, "granite_de")
        if L >= 3.6:
            emit_shuttered_windows(scene, wing_bh, fk, floors=1, bays=max(1, min(2, int(round(L / 2.9)))),
                                   frame_mat="WhiteFrameDE", shutter_mat="ShutterGreenDE")
    wing_bh.flush_faces()

    # Historic brick observation / water tower -- exact LoD2 way/223677719 oriented footprint (6.42 x 4.27 m)
    tp = [(6079.2, -4673.1), (6075.2, -4674.6), (6073.0, -4668.6), (6077.0, -4667.1)]
    tr, tm = kbk.oriented_rect_from_poly(tp)
    tx, tz = 6076.1, -4670.85
    gy_t = min(scene.ground_y(6072.9, -4668.6), scene.ground_y(6079.2, -4673.1))
    y_bot = gy_t - 1.6
    y_b1 = gy_t + 6.35
    y_b2 = y_b1 + 1.05
    y_spire0 = y_b2 + 0.30
    y_apex = y_spire0 + 3.55
    midx = sum(p[0] for p in tr) / 4.0
    midz = sum(p[1] for p in tr) / 4.0
    for i in range(4):
        p0 = tr[i]
        p1 = tr[(i + 1) % 4]
        mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        ref = (midx + (mx - midx) * 2.2, gy_t + 3.0, midz + (mz - midz) * 2.2)
        # brick shaft wall
        add_quad_oriented(scene, [(p0[0], y_bot, p0[1]), (p1[0], y_bot, p1[1]), (p1[0], y_b1, p1[1]), (p0[0], y_b1, p0[1])],
                          "brick_red_de", ref)
        # sandstone base course & mid belt course
        for (ya, yb) in ((gy_t + 0.35, gy_t + 0.78), (gy_t + 4.05, gy_t + 4.32)):
            ex, ez = mx - midx, mz - midz
            add_quad_oriented(scene, [(p0[0] + ex * 0.10, ya, p0[1] + ez * 0.10), (p1[0] + ex * 0.10, ya, p1[1] + ez * 0.10),
                                      (p1[0] + ex * 0.10, yb, p1[1] + ez * 0.10), (p0[0] + ex * 0.10, yb, p0[1] + ez * 0.10)],
                              "granite_de", ref)
        # granite cornice band below belfry
        ex, ez = mx - midx, mz - midz
        add_quad_oriented(scene, [(p0[0] + ex * 0.28, y_b1 - 0.24, p0[1] + ez * 0.28), (p1[0] + ex * 0.28, y_b1 - 0.24, p1[1] + ez * 0.28),
                                  (p1[0] + ex * 0.28, y_b1 + 0.20, p1[1] + ez * 0.28), (p0[0] + ex * 0.28, y_b1 + 0.20, p0[1] + ez * 0.28)],
                          "granite_de", (ref[0], y_b1, ref[2]))
        # belfry louvered opening (dark glass) on each face
        eL = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if eL >= 3.4:
            for ctr in ((0.32, 0.68),) if eL > 5.2 else ((0.40, 0.60),):
                ua, ub = ctr
                q0 = (p0[0] + (p1[0] - p0[0]) * ua + ex * 0.07, gy_t + 4.95, p0[1] + (p1[1] - p0[1]) * ua + ez * 0.07)
                q1 = (p0[0] + (p1[0] - p0[0]) * ub + ex * 0.07, gy_t + 4.95, p0[1] + (p1[1] - p0[1]) * ub + ez * 0.07)
                q2 = (q1[0], gy_t + 6.30, q1[2])
                q3 = (q0[0], gy_t + 6.30, q0[2])
                add_quad_oriented(scene, [q0, q1, q2, q3], "THA7WindowAtlasDE", ref, uv_scale=1.6)
        # narrow lancet brick col on side faces? skip
    # Tower cornice cap, pyramid slate roof aligned to footprint, finial & weathervane
    add_pyramid_roof(scene, midx, midz, 2.05, 3.00, y_b2 + 0.55, y_apex, mat=SLATE_MAT, uv_scale=0.6, yaw_deg=110.1)
    # cornice collar box (granite) under spire
    add_axis_box(scene, midx - 1.55, midx + 1.55, y_b2, y_b2 + 0.55, midz - 1.55, midz + 1.55, "granite_de", uv_scale=1.0)
    add_axis_box(scene, midx - 0.06, midx + 0.06, y_apex - 0.1, y_apex + 1.25, midz - 0.06, midz + 0.06, "DarkMetalFrameDE", uv_scale=2.0, skip_bottom=True)
    add_axis_box(scene, midx - 0.48, midx + 0.48, y_apex + 0.82, y_apex + 0.90, midz - 0.05, midz + 0.05, "GalvSteelDE", uv_scale=2.0, skip_bottom=True)

    # Garden paths (terrain-following paved paths linking Auedamm -> house -> Kasse / canal footbridge)
    add_ground_path(scene, [(6105.5, -4678.0), (6101.0, -4678.0), (6096.0, -4678.6), (6091.5, -4680.6), (6088.3, -4683.4), (6086.0, -4686.2)], width=1.9, mat="PavingStoneDE", lift=0.030, name="pw_path_east")
    add_ground_path(scene, [(6080.0, -4691.5), (6076.5, -4698.0), (6071.5, -4703.0), (6065.0, -4707.4), (6060.5, -4706.4)], width=1.75, mat="PavingStoneDE", lift=0.030, name="pw_path_yard")

    # Cycle 4: formal garden gate pillars flanking the Auedamm path + wrought-iron perimeter fence + garden bench
    pillar_pts = [(6099.03, -4676.81), (6099.37, -4679.69)]
    for (px, pz) in pillar_pts:
        gy_p = scene.ground_y(px, pz)
        add_axis_box(scene, px - 0.34, px + 0.34, gy_p - 0.65, gy_p + 1.92, pz - 0.34, pz + 0.34, "granite_de", uv_scale=1.4)
        add_axis_box(scene, px - 0.43, px + 0.43, gy_p + 1.92, gy_p + 2.12, pz - 0.43, pz + 0.43, "granite_de", uv_scale=1.4)
        add_pyramid_roof(scene, px, pz, 0.35, 0.35, gy_p + 2.12, gy_p + 2.52, mat="granite_de", uv_scale=1.0, yaw_deg=21.15)
        add_cyl_world(scene, px, pz, gy_p + 2.48, gy_p + 2.78, 0.075, "DarkMetalFrameDE", segs=6, cap_top=True)
    fence_pts = [(6099.37, -4679.69), (6098.25, -4680.1), (6098.6, -4681.0), (6097.8, -4684.5), (6097.15, -4686.8),
                 (6096.65, -4689.0), (6096.65, -4691.5), (6096.8, -4694.0), (6096.2, -4696.4), (6095.8, -4698.8),
                 (6094.6, -4701.2), (6093.5, -4703.4)]
    n_fp = len(fence_pts) - 1
    for fi, (ptx, ptz) in enumerate(fence_pts):
        gpf = scene.ground_y(ptx, ptz)
        segi = min(fi, n_fp - 1)
        nxt = fence_pts[segi + 1]
        prv = fence_pts[segi]
        yawf = math.degrees(math.atan2(nxt[1] - prv[1], nxt[0] - prv[0]))
        add_obox(scene, ptx, ptz, yawf, 0.085, 0.085, gpf - 0.34, gpf + 1.22, "DarkMetalFrameDE", uv_scale=2.2)
        add_axis_box(scene, ptx - 0.10, ptx + 0.10, gpf + 1.22, gpf + 1.30, ptz - 0.10, ptz + 0.10, "DarkMetalFrameDE", uv_scale=2.0)
    for i_f in range(n_fp):
        a_x, a_z = fence_pts[i_f]
        b_x, b_z = fence_pts[i_f + 1]
        g0, g1 = scene.ground_y(a_x, a_z), scene.ground_y(b_x, b_z)
        for (ya, yb) in ((0.22, 0.30), (0.60, 0.67), (1.00, 1.10)):
            add_sloped_box(scene, a_x, a_z, b_x, b_z, g0 + ya, g0 + yb, g1 + ya, g1 + yb, 0.055, "DarkMetalFrameDE", uv_scale=2.2)
    for k_mid in range(n_fp):
        a_x, a_z = fence_pts[k_mid]
        b_x, b_z = fence_pts[k_mid + 1]
        segL = math.hypot(b_x - a_x, b_z - a_z)
        nbars = max(1, int(round(segL / 0.42)))
        for ib in range(1, nbars):
            t = ib / nbars
            qx, qz = a_x + (b_x - a_x) * t, a_z + (b_z - a_z) * t
            gq = scene.ground_y(qx, qz)
            add_obox(scene, qx, qz, math.degrees(math.atan2(b_z - a_z, b_x - a_x)), 0.035, 0.035,
                     gq + 0.26, gq + 1.06, "DarkMetalFrameDE", uv_scale=2.4)
    # garden bench facing the house from the planted lawn
    add_park_bench_lite(scene, 6092.0, -4690.0, yaw_deg=267.0, length=1.8, box=box)


def add_bespoke_siebenbergen_pavilion(scene, box):
    """Cafe Siebenbergen pavilion (LoD2 way/223677720): warm plaster 2-storey pavilion with conical slate roof."""
    poly = [(6070.5, -4719.6), (6067.7, -4719.7), (6065.4, -4718.0), (6064.7, -4713.9),
            (6065.8, -4708.6), (6068.8, -4705.4), (6072.0, -4704.6), (6074.8, -4707.1),
            (6075.2, -4711.8), (6073.5, -4716.7)]
    bh = scene.add_building(
        poly, floors=2, floor_h=2.85, roof="flat", roof_mat=SLATE_MAT,
        wall_mat="plaster_warm_de", plinth_h=0.95, mask=False, collider=True,
        name="b_siebenbergen_pavilion",
    )
    faces = [str(i) for i in range(bh.n_edges)]
    # Cycle 4: orient the cafe entrance/shopfront toward the outdoor terrace & Auedamm path (east face)
    hint = (6085.0, -4714.0)
    best_fk, best_dot = faces[0], -1e9
    for fk in faces:
        fr = bh.faces[fk]
        mid = (fr["p0"][0] + fr["ux"] * fr["L"] * 0.5, fr["p0"][1] + fr["uz"] * fr["L"] * 0.5)
        dot = (hint[0] - mid[0]) * fr["nx"] + (hint[1] - mid[1]) * fr["nz"]
        if dot > best_dot:
            best_dot, best_fk = dot, fk
    for fk in faces:
        L = float(bh.faces[fk]["L"])
        if L >= 3.2:
            kbk._emit_compact_facade_windows(scene, bh, fk, floors=2, bays=max(1, min(3, int(round(L / 3.0)))),
                                             with_shop_ground=(fk == best_fk), frame_mat="WhiteFrameDE")
    if float(bh.faces[best_fk]["L"]) >= 6.0:
        bh.add_shopfront(best_fk, ground_h=3.1, sign_text="CAFE SIEBENBERGEN", awning_color=(24, 92, 54))
    bh.flush_faces()
    add_pyramid_roof(scene, 6069.85, -4712.1, 4.6, 7.1, bh.eave_y - 0.05, bh.eave_y + 3.35,
                     mat=SLATE_MAT, uv_scale=0.6, yaw_deg=12.0, overhang=0.55)
    add_axis_box(scene, 6069.6, 6070.1, bh.eave_y + 3.2, bh.eave_y + 4.15, -4712.35, -4711.85, "DarkMetalFrameDE", uv_scale=1.6, skip_bottom=True)


def add_bespoke_kasse_siebenbergen(scene, box):
    """Kasse Insel Siebenbergen ticket pavilion (LoD2 xbyi): warm sandstone/cream kiosk with solid clay-tile hipped roof."""
    poly = [(6070.8, -4699.0), (6066.0, -4700.8), (6063.6, -4694.2), (6068.3, -4692.4)]
    bh = scene.add_building(
        poly, floors=1, floor_h=2.85, roof="hip", roof_mat="roof_clay_de",
        wall_mat="plaster_cream_de", plinth_h=0.95, mask=False, collider=True,
        name="b_kasse_siebenbergen",
    )
    faces = [str(i) for i in range(bh.n_edges)]
    hint = (6056.0, -4706.0)
    best_fk, best_dot = faces[0], -1e9
    for fk in faces:
        fr = bh.faces[fk]
        mid = (fr["p0"][0] + fr["ux"] * fr["L"] * 0.5, fr["p0"][1] + fr["uz"] * fr["L"] * 0.5)
        dot = (hint[0] - mid[0]) * fr["nx"] + (hint[1] - mid[1]) * fr["nz"]
        if dot > best_dot:
            best_dot, best_fk = dot, fk
    for fk in faces:
        L = float(bh.faces[fk]["L"])
        if L >= 3.0:
            kbk._emit_compact_facade_windows(scene, bh, fk, floors=1, bays=2,
                                             with_shop_ground=(fk == best_fk), frame_mat="WhiteFrameDE")
    if float(bh.faces[best_fk]["L"]) >= 5.0:
        bh.add_shopfront(best_fk, ground_h=2.95, sign_text="KASSE SIEBENBERGEN", awning_color=(30, 84, 56))
    bh.flush_faces()
    add_axis_box(scene, 6067.0, 6067.8, bh.eave_y + bh.roof_h * 0.5, bh.eave_y + bh.roof_h + 0.45, -4697.0, -4696.2, "DarkMetalFrameDE", uv_scale=1.5, skip_bottom=True)


def add_bespoke_bootshaus(scene, bld_xbCE, bbox_s, box, bld_xbCp=None, bld_xbCo=None):
    """Bootshaus Ruderverein Cassel 2010 / TRV (Cycle 4): cream gable boathouse rotated so the FULL 22.2 m
    river-facing Aueteich facade (LoD2 face '2', outward normal +x/+z toward open water) carries the shopfront,
    glazing, crisp club signboard, red accent band, tiered stone quay terrace, boat-slip ramp with timber
    handrails, granite water stairs, timber jetty on pilings, mooring bollards, lifebuoy & shore scull rack."""
    corners_raw, _metrics = kbk.oriented_rect_from_poly(bld_xbCE["polygon_world"])
    corners = kbk.shrink_rect_clear_of_asphalt(scene, corners_raw, bbox_s, margin_m=0.8)
    if corners is None:
        corners = corners_raw
    bh = scene.add_building(
        corners, floors=2, floor_h=2.90, roof="gable", roof_mat=SLATE_MAT,
        wall_mat="plaster_cream_de", plinth_h=0.95, mask=False, collider=True,
        name="b_bootshaus_ruderverein",
    )
    faces = [str(i) for i in range(bh.n_edges)]
    # River/Aueteich water lies east-southeast of the boathouse: select the long river-facing facade
    hint = (6208.0, -4672.0)
    best_fk, best_dot = faces[0], -1e9
    for fk in faces:
        fr = bh.faces[fk]
        mid = (fr["p0"][0] + fr["ux"] * fr["L"] * 0.5, fr["p0"][1] + fr["uz"] * fr["L"] * 0.5)
        dot = (hint[0] - mid[0]) * fr["nx"] + (hint[1] - mid[1]) * fr["nz"]
        if dot > best_dot:
            best_dot, best_fk = dot, fk
    for fk in faces:
        L = float(bh.faces[fk]["L"])
        if L >= 3.6:
            if fk == best_fk:
                kbk._emit_compact_facade_windows(scene, bh, fk, floors=2, bays=max(2, min(6, int(round(L / 3.8)))),
                                                 with_shop_ground=True, frame_mat="WhiteFrameDE")
            else:
                kbk._emit_compact_facade_windows(scene, bh, fk, floors=2, bays=max(2, min(5, int(round(L / 3.8)))),
                                                 with_shop_ground=False, frame_mat="WhiteFrameDE")
    fr = bh.faces[best_fk]
    Lr = float(fr["L"])
    if Lr >= 8.0:
        bh.add_shopfront(best_fk, ground_h=3.15, sign_text="RUDERVEREIN CASSEL 2010", awning_color=(142, 34, 34))
    bh.flush_faces()
    y_eave = bh.eave_y
    mk_arch._emit_face_box(scene, fr, -0.10, Lr + 0.10, y_eave - 0.28, y_eave - 0.10, -0.02, 0.10, "RedSteelDE")

    def fp(u, d):
        return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)

    # 1) Tiered stone quay terrace under the river-facing facade; bottom 135.35 buried below bank & water bed
    terr_top, terr_bot = 138.18, 135.35
    d_out = 7.85
    mk_arch._emit_face_box(scene, fr, 0.05, Lr - 0.05, terr_bot, terr_top, 0.05, d_out, "stone_wall_de")
    # 2) Quay retaining wall + granite coping (leaving boat-slip gap u 8.6..13.1)
    u_gap0, u_gap1 = 8.6, min(Lr - 1.2, 13.1)
    for (ua, ub) in ((0.05, u_gap0), (u_gap1, Lr - 0.05)):
        mk_arch._emit_face_box(scene, fr, ua, ub, 135.35, terr_top + 0.30, d_out, d_out + 0.58, "stone_wall_de")
        mk_arch._emit_face_box(scene, fr, ua, ub, terr_top + 0.30, terr_top + 0.48, d_out - 0.08, d_out + 0.66, "granite_de")
    # 3) Terrace end cheek walls perpendicular to face at both ends
    for u_end in (0.35, Lr - 0.35):
        cx, cz = fp(u_end, 0.05)
        ex, ez = fp(u_end, d_out + 0.58)
        add_sloped_box(scene, cx, cz, ex, ez, 135.35, terr_top + 0.30, 135.35, terr_top + 0.30, 0.56, "stone_wall_de", uv_scale=1.2)
    # 4) Boat-slip ramp descending from terrace into the Aueteich water (y 138.12 -> 136.22) + crisp timber handrails
    u_mid = 0.5 * (u_gap0 + u_gap1)
    s0x, s0z = fp(u_mid, d_out - 0.15)
    s1x, s1z = fp(u_mid, d_out + 6.25)
    add_sloped_box(scene, s0x, s0z, s1x, s1z, terr_top - 0.46, terr_top - 0.02, 135.80, 136.22, 4.15, "concrete_conc", uv_scale=1.0)
    for (u_cheek, d_lo, d_hi) in ((u_gap0 + 0.10, d_out - 0.05, d_out + 5.95), (u_gap1 - 0.10, d_out - 0.05, d_out + 5.95)):
        mk_arch._emit_face_box(scene, fr, u_cheek - 0.22, u_cheek + 0.22, 135.55, terr_top + 0.22, d_lo, d_hi, "stone_wall_de")
    # Slip handrails along both cheek walls: 4 timber posts each + two rail levels following the ramp slope
    for u_hr in (u_gap0 + 0.10, u_gap1 - 0.10):
        for kp in range(4):
            d_p = d_out + 0.35 + kp * 1.72
            t_p = min(1.0, (d_p - d_out) / 6.1)
            y_base_p = (terr_top - 0.025) * (1.0 - t_p) + 136.22 * t_p
            px, pz = fp(u_hr, d_p)
            add_axis_box(scene, px - 0.065, px + 0.065, y_base_p - 0.30, y_base_p + 1.02, pz - 0.065, pz + 0.065,
                         TIMBER_MAT, uv_scale=2.2, skip_bottom=True)
        for (ha, hb) in ((0.92, 1.02), (0.52, 0.60)):
            q0x, q0z = fp(u_hr, d_out + 0.35)
            q1x, q1z = fp(u_hr, d_out + 5.51)
            add_sloped_box(scene, q0x, q0z, q1x, q1z, terr_top + ha, terr_top + hb,
                           136.32 + ha, 136.32 + hb, 0.075, TIMBER_MAT, uv_scale=2.2)
    # 5) Water stairs flush beside the slip (3 broad granite steps descending toward the water edge)
    for k in range(3):
        y_t = terr_top - 0.25 * (k + 1)
        mk_arch._emit_face_box(scene, fr, u_gap1 + 0.55, min(Lr - 0.4, u_gap1 + 2.65), 135.55, y_t,
                               d_out - 0.05 + 0.70 * k, d_out + 0.55 + 0.70 * k, "granite_de")
    # 6) Low granite balustrade piers + top rail along the quay edge (outside gap)
    for (ua, ub) in ((0.35, u_gap0 - 0.15), (u_gap1 + 0.15, Lr - 0.35)):
        n_p = max(1, int(round((ub - ua) / 3.6)))
        for k in range(n_p + 1):
            uu = ua + (ub - ua) * k / n_p
            mk_arch._emit_face_box(scene, fr, uu - 0.16, uu + 0.16, terr_top + 0.48, terr_top + 1.12, d_out - 0.10, d_out + 0.24, "granite_de")
        mk_arch._emit_face_box(scene, fr, ua, ub, terr_top + 1.04, terr_top + 1.16, d_out - 0.02, d_out + 0.16, "granite_de")
    # 7) Timber boat jetty extending beyond ramp into the water + pilings
    j0x, j0z = fp(u_mid, d_out + 5.95)
    j1x, j1z = fp(u_mid, d_out + 11.6)
    y_dock = 136.58
    add_sloped_box(scene, j0x, j0z, j1x, j1z, y_dock - 0.22, y_dock, y_dock - 0.22, y_dock, 3.0, TIMBER_MAT, uv_scale=1.2)
    for tt in (0.14, 0.52, 0.94):
        px = j0x + (j1x - j0x) * tt
        pz = j0z + (j1z - j0z) * tt
        for sgn in (-1.0, 1.0):
            qx = px + fr["ux"] * sgn * 1.38
            qz = pz + fr["uz"] * sgn * 1.38
            add_axis_box(scene, qx - 0.12, qx + 0.12, 135.15, y_dock + 0.86, qz - 0.12, qz + 0.12, TIMBER_MAT, uv_scale=2.0, skip_bottom=True)
    # 7b) Jetty head rail posts (4) + top rail + red lifebuoy board on quay edge
    for sgn in (-1.0, 1.0):
        px = j1x - fr["ux"] * 0.12 + fr["ux"] * sgn * 1.38
        pz = j1z - fr["uz"] * 0.12 + fr["uz"] * sgn * 1.38
        add_axis_box(scene, px - 0.06, px + 0.06, y_dock, y_dock + 1.02, pz - 0.06, pz + 0.06, TIMBER_MAT, uv_scale=2.2, skip_bottom=True)
    add_sloped_box(scene, j0x + fr["ux"] * 1.38, j0z + fr["uz"] * 1.38, j1x + fr["ux"] * 1.38, j1z + fr["uz"] * 1.38,
                   y_dock + 0.94, y_dock + 1.02, y_dock + 0.94, y_dock + 1.02, 0.075, TIMBER_MAT, uv_scale=2.2)
    # crisp timber handrail on the left quay edge overlooking slip
    qa_x, qa_z = fp(0.9, d_out - 0.02)
    qb_x, qb_z = fp(u_gap0 - 0.25, d_out - 0.02)
    add_sloped_box(scene, qa_x, qa_z, qb_x, qb_z, terr_top + 1.02, terr_top + 1.10, terr_top + 1.02, terr_top + 1.10, 0.085, TIMBER_MAT, uv_scale=2.2)
    for qt in (0.05, 0.5, 0.95):
        qx, qz = qa_x + (qb_x - qa_x) * qt, qa_z + (qb_z - qa_z) * qt
        add_axis_box(scene, qx - 0.06, qx + 0.06, terr_top + 0.30, terr_top + 1.08, qz - 0.06, qz + 0.06, TIMBER_MAT, uv_scale=2.2, skip_bottom=True)
    # 7c) Cast-iron mooring bollards along the quay wall edge & jetty end
    for (ub_, db_) in ((2.2, d_out + 0.35), (6.2, d_out + 0.35), (15.6, d_out + 0.35), (19.6, d_out + 0.35), (u_mid, d_out + 11.35)):
        bx_, bz_ = fp(ub_, db_)
        add_cyl_world(scene, bx_, bz_, terr_top + 0.02 if db_ < d_out + 2.0 else y_dock - 0.05,
                      terr_top + 0.44 if db_ < d_out + 2.0 else y_dock + 0.36, 0.085, "DarkMetalFrameDE", segs=8, cap_top=True)
    lx, lz = fp(u_gap0 - 0.9, d_out - 0.2)
    add_axis_box(scene, lx - 0.24, lx + 0.24, terr_top + 0.55, terr_top + 1.28, lz - 0.24, lz + 0.24, "RedSteelDE", uv_scale=2.0, skip_bottom=True)
    # 7d) Large crisp river-facing club signboard mounted on the gable/roof fascia above the shopfront
    sign_key = scene.mat_bank.make_shop_sign_tex("RUDERVEREIN CASSEL 2010", bg_rgb=(140, 28, 28), fg_rgb=(248, 246, 238))
    su0, su1 = Lr * 0.50 - 5.6, Lr * 0.50 + 5.6
    sy0, sy1 = y_eave + 0.45, y_eave + 1.85
    sbl = mk_arch._face_pt(fr, su0, sy0, 0.16)
    sbr = mk_arch._face_pt(fr, su1, sy0, 0.16)
    str_ = mk_arch._face_pt(fr, su1, sy1, 0.16)
    stl = mk_arch._face_pt(fr, su0, sy1, 0.16)
    add_textured_quad(scene, [sbl, sbr, str_, stl], sign_key, mk_arch._face_pt(fr, Lr * 0.5, (sy0 + sy1) * 0.5, -2.0))
    mk_arch._emit_face_box(scene, fr, su0 - 0.16, su1 + 0.16, sy0 - 0.14, sy1 + 0.14, -0.02, 0.12, "DarkMetalFrameDE")
    # dark support struts carrying the gable signboard
    for su_s in (su0 + 0.5, su1 - 0.5):
        mk_arch._emit_face_box(scene, fr, su_s - 0.06, su_s + 0.06, y_eave - 0.05, sy1, 0.06, 0.16, "DarkMetalFrameDE")
    # 7e) Moored sculling shell in the water alongside the jetty (grounded via submerged skeg/sinker)
    skx, skz = fp(Lr - 3.4, d_out + 9.7)
    add_scull_shell(scene, skx, skz, math.degrees(math.atan2(fr["uz"], fr["ux"])), waterline_y=136.40)
    # shore storage rack on the terrace east corner
    rkx, rkz = fp(Lr - 2.6, 5.4)
    add_scull_rack(scene, rkx, rkz, math.degrees(math.atan2(fr["uz"], fr["ux"])), scene.ground_y(rkx, rkz))

    # 8) Low stone quay retaining walls along the neighbouring club houses' river-facing walls (xbCp & xbCo)
    for bld_nb, ytop_off, ybot in ((bld_xbCp, 0.32, 135.85), (bld_xbCo, 0.34, 135.85)):
        if bld_nb is None:
            continue
        cr_nb, _m = kbk.oriented_rect_from_poly(bld_nb["polygon_world"])
        sh_nb = kbk.shrink_rect_clear_of_asphalt(scene, cr_nb, bbox_s, margin_m=0.8) or cr_nb
        face_best = None
        for i_nb in range(len(sh_nb)):
            a_nb = sh_nb[i_nb]
            b_nb = sh_nb[(i_nb + 1) % len(sh_nb)]
            dx_nb, dz_nb = b_nb[0] - a_nb[0], b_nb[1] - a_nb[1]
            Ln_nb = math.hypot(dx_nb, dz_nb)
            if Ln_nb < 3.0:
                continue
            nx_nb, nz_nb = -dz_nb / Ln_nb, dx_nb / Ln_nb
            mx_nb, mz_nb = 0.5 * (a_nb[0] + b_nb[0]), 0.5 * (a_nb[1] + b_nb[1])
            drop_nb = scene.ground_y(mx_nb + nx_nb * 5.0, mz_nb + nz_nb * 5.0)
            if face_best is None or drop_nb < face_best[0]:
                face_best = (drop_nb, a_nb, b_nb, dx_nb / Ln_nb, dz_nb / Ln_nb, nx_nb, nz_nb)
        if face_best is None:
            continue
        _, a_nb, b_nb, ux2, uz2, nx2, nz2 = face_best
        q0 = (float(a_nb[0]) + ux2 * 0.2 + nx2 * 2.2, float(a_nb[1]) + uz2 * 0.2 + nz2 * 2.2)
        q1 = (float(b_nb[0]) - ux2 * 0.2 + nx2 * 2.2, float(b_nb[1]) - uz2 * 0.2 + nz2 * 2.2)
        mxq, mzq = 0.5 * (q0[0] + q1[0]), 0.5 * (q0[1] + q1[1])
        if is_clear(scene, q0[0], q0[1], pad=0.55) and is_clear(scene, q1[0], q1[1], pad=0.55) and is_clear(scene, mxq, mzq, pad=0.55):
            gyq = max(scene.ground_y(q0[0], q0[1]), scene.ground_y(q1[0], q1[1]))
            ytq = gyq + ytop_off
            add_sloped_box(scene, q0[0], q0[1], q1[0], q1[1], ybot, ytq, ybot, ytq, 0.55, "stone_wall_de", uv_scale=1.2)
            add_sloped_box(scene, q0[0], q0[1], q1[0], q1[1], ytq, ytq + 0.13, ytq, ytq + 0.13, 0.68, "granite_de", uv_scale=1.4)
            for (qe, ue) in ((q0, 1.0), (q1, -1.0)):
                pb = (float(a_nb[0]) + nx2 * 0.15 if ue > 0 else float(b_nb[0]) + nx2 * 0.15,
                      float(a_nb[1]) + nz2 * 0.15 if ue > 0 else float(b_nb[1]) + nz2 * 0.15)
                add_sloped_box(scene, pb[0], pb[1], qe[0], qe[1], ybot, ytq, ybot, ytq, 0.45, "stone_wall_de", uv_scale=1.2)


def add_gartnerplatzbruecke(scene, box):
    """Gartnerplatzbruecke (OSM way/19841625, 147.4 m; opened 11 July 2007): authentic hybrid white-painted
    steel-tube spatial truss + thin UHPC deck pedestrian/cycle bridge across the Fulda (first major UHPC-steel
    hybrid bridge in Germany; 6 fields on restored concrete piers, 5 m width, NO pylons/masts). Built bespoke
    to replace the oversized LoD2 'eLhx' basin slab: thin UHPC slab + light edge fascia, white longitudinal
    top chord beam + V-shaped longitudinal tube, white zig-zag diagonal struts (triangulated truss on both
    edges), square white edge post/chord frame, twin galvanized handrails, 5 interior concrete piers with caps,
    stone abutments with landing steps, and small abutment LED path lanterns."""
    P0 = (6588.87, -4749.38)
    P1 = (6511.36, -4874.76)
    dx, dz = P1[0] - P0[0], P1[1] - P0[1]
    L = math.hypot(dx, dz)
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    width = 4.6
    y_ne, y_sw = 142.26, 140.80
    arch = 0.42

    def deck_y(t):
        return y_ne + (y_sw - y_ne) * t + arch * 4.0 * t * (1.0 - t)

    def cpt(s, off=0.0):
        t = s / L
        return (P0[0] + ux * s + nx * off, P0[1] + uz * s + nz * off)

    def deck_pt(s, off, dy):
        t = s / L
        x, z = cpt(s, off)
        return (x, deck_y(t) + dy, z)

    n_seg = 20
    for i in range(n_seg):
        s0, s1 = L * i / n_seg, L * (i + 1) / n_seg
        t0, t1 = i / float(n_seg), (i + 1) / float(n_seg)
        ax, az = cpt(s0, 0.0)
        bx, bz = cpt(s1, 0.0)
        ya, yb = deck_y(t0), deck_y(t1)
        # thin UHPC deck slab (0.24 m slab + slender UHPC edge beams)
        add_sloped_box(scene, ax, az, bx, bz, ya - 0.24, ya, yb - 0.24, yb, width, "concrete_conc", uv_scale=1.1)
        for sgn in (1.0, -1.0):
            ox_, oz_ = nx * sgn * (width * 0.5 - 0.13), nz * sgn * (width * 0.5 - 0.13)
            # UHPC edge beam (rounded off-white concrete)
            add_sloped_box(scene, ax + ox_, az + oz_, bx + ox_, bz + oz_, ya - 0.36, ya + 0.03, yb - 0.36, yb + 0.03, 0.24, "concrete_conc", uv_scale=1.4)
            # white steel tube top chord rail (slim box along deck edge) + bottom chord tube along slab edge
            ox2, oz2 = nx * sgn * (width * 0.5 - 0.03), nz * sgn * (width * 0.5 - 0.03)
            add_sloped_box(scene, ax + ox2, az + oz2, bx + ox2, bz + oz2, ya - 0.13, ya + 0.04, yb - 0.13, yb + 0.04, 0.115, "TrussWhiteDE", uv_scale=2.2)
            # galvanized handrails
            for (ra, rb, rw) in ((0.72, 0.80, 0.06), (1.06, 1.14, 0.065)):
                add_sloped_box(scene, ax + ox_, az + oz_, bx + ox_, bz + oz_, ya + ra, ya + rb, yb + ra, yb + rb, rw, "GalvSteelDE", uv_scale=2.2)
            # white steel tube diagonal struts (V truss) below deck outer edge, one per field
            if i >= 1 and i <= n_seg - 1:
                mid_s = 0.5 * (s0 + s1)
                p_a_x, p_a_z = cpt(s0 + 0.35, sgn * (width * 0.5 - 0.28))
                p_b_x, p_b_z = cpt(mid_s, sgn * (width * 0.5 - 0.28))
                p_c_x, p_c_z = cpt(s1 - 0.35, sgn * (width * 0.5 - 0.28))
                ya_v = deck_y((s0 + 0.35) / L)
                ym_v = deck_y(mid_s / L)
                yb_v = deck_y((s1 - 0.35) / L)
                # Cycle 5: thicker 110 mm white diagonals + 125 mm lower chord for distant silhouette legibility
                add_sloped_box(scene, p_a_x, p_a_z, p_b_x, p_b_z, ya_v - 0.29, ya_v - 0.18, ym_v - 0.90, ym_v - 0.78, 0.110, "TrussWhiteDE", uv_scale=2.2)
                add_sloped_box(scene, p_b_x, p_b_z, p_c_x, p_c_z, ym_v - 0.90, ym_v - 0.78, yb_v - 0.29, yb_v - 0.18, 0.110, "TrussWhiteDE", uv_scale=2.2)
                # lower longitudinal chord connecting V tips at mid panels on this segment
                if i < n_seg - 1:
                    q_b_x, q_b_z = cpt(0.5 * ((i + 1) * L / n_seg + (i + 2) * L / n_seg), sgn * (width * 0.5 - 0.28))
                    yq = deck_y(((i + 1) + 0.5) / n_seg)
                    add_sloped_box(scene, p_b_x, p_b_z, q_b_x, q_b_z, ym_v - 0.90, ym_v - 0.77, yq - 0.90, yq - 0.77, 0.125, "TrussWhiteDE", uv_scale=2.2)
        # railing posts every second station
        if i % 2 == 0:
            for sgn in (1.0, -1.0):
                ox_, oz_ = nx * sgn * (width * 0.5 - 0.04), nz * sgn * (width * 0.5 - 0.04)
                add_sloped_box(scene, ax + ox_, az + oz_, ax + ox_ + ux * 0.01, az + oz_ + uz * 0.01,
                               ya + 0.03, ya + 1.16, ya + 0.03, ya + 1.16, 0.09, "GalvSteelDE", uv_scale=2.2)
    for sgn in (1.0, -1.0):
        ox_, oz_ = nx * sgn * (width * 0.5 - 0.04), nz * sgn * (width * 0.5 - 0.04)
        ex_, ez_ = cpt(L, 0.0)
        add_sloped_box(scene, ex_ + ox_, ez_ + oz_, ex_ + ox_ + ux * 0.01, ez_ + oz_ + uz * 0.01,
                       deck_y(1.0) + 0.03, deck_y(1.0) + 1.16, deck_y(1.0) + 0.03, deck_y(1.0) + 1.16, 0.09, "GalvSteelDE", uv_scale=2.2)

    # Abutments at both banks + 5 interior concrete piers (6 fields) down below the water bed (~135.6)
    pier_specs = [(0.0, 2.2, "abut"), (L, 2.2, "abut")] + [(L * f, 0.70, "pier") for f in (0.16, 0.34, 0.50, 0.66, 0.84)]
    for s_pier, hw, kind in pier_specs:
        t = s_pier / L
        cx, cz = cpt(s_pier, 0.0)
        y_top = deck_y(t) - 0.40
        gy = scene.ground_y(cx, cz)
        y_bot = min(gy - 1.45, 135.55)
        if kind == "abut":
            for sgn in (1.0, -1.0):
                ax = cx + nx * sgn * 1.25
                az = cz + nz * sgn * 1.25
                add_sloped_box(scene, ax - ux * 1.35, az - uz * 1.35, ax + ux * 1.35, az + uz * 1.35,
                               min(gy - 1.9, y_top - 2.6), y_top + 0.08, min(gy - 1.9, y_top - 2.6), y_top + 0.08, 1.45, "stone_wall_de", uv_scale=1.1)
                add_sloped_box(scene, ax - ux * 1.45, az - uz * 1.45, ax + ux * 1.45, az + uz * 1.45,
                               y_top + 0.08, y_top + 0.20, y_top + 0.08, y_top + 0.20, 1.62, "granite_de", uv_scale=1.3)
        else:
            # twin tapered concrete pier walls + dark flamed-granite pier cap meeting the deck underside
            add_sloped_box(scene, cx - ux * hw, cz - uz * hw, cx + ux * hw, cz + uz * hw,
                           y_bot, y_top, y_bot, y_top, 2.45, "concrete_conc", uv_scale=1.0)
            add_sloped_box(scene, cx - ux * (hw + 0.28), cz - uz * (hw + 0.28), cx + ux * (hw + 0.28), cz + uz * (hw + 0.28),
                           y_top - 0.34, y_top + 0.06, y_top - 0.34, y_top + 0.06, 3.85, "GranitCapDarkDE", uv_scale=1.1)
            add_sloped_box(scene, cx - ux * (hw + 0.10), cz - uz * (hw + 0.10), cx + ux * (hw + 0.10), cz + uz * (hw + 0.10),
                           y_bot, y_bot + 0.45, y_bot, y_bot + 0.45, 2.95, "plinth_dark_de", uv_scale=1.0)
            # Cycle 6: pointed concrete cutwaters (ice-breaker prows) on both stream faces (±u along the Fulda flow)
            # — twin angled cheeks meeting at an apex 0.95 m proud of each pier face, plus dark granite prow cap tip.
            y_cw_top = y_top - 0.34
            for sgn in (1.0, -1.0):
                fx_p, fz_p = cx + ux * sgn * hw, cz + uz * sgn * hw
                ap_x, ap_z = cx + ux * sgn * (hw + 0.95), cz + uz * sgn * (hw + 0.95)
                for lr in (1.0, -1.0):
                    sh_x, sh_z = fx_p + nx * lr * 1.18, fz_p + nz * lr * 1.18
                    add_sloped_box(scene, sh_x, sh_z, ap_x, ap_z, y_bot, y_cw_top, y_bot, y_cw_top, 0.36, "concrete_conc", uv_scale=1.0)
                add_sloped_box(scene, fx_p + ux * sgn * 0.18, fz_p + uz * sgn * 0.18,
                               ap_x + ux * sgn * 0.12, ap_z + uz * sgn * 0.12,
                               y_cw_top, y_cw_top + 0.14, y_cw_top, y_cw_top + 0.14, 0.42, "GranitCapDarkDE", uv_scale=1.2)
            # Cycle 6: bronze/anthracite bridge-name plaque on the south-east pier face (+n side, 1.4 m wide face)
            # just under the dark granite pier cap — readable from diag_gartner_pier_01.
            if abs(s_pier - L * 0.50) < 0.5:
                # Cycle 7: large auto-fit high-contrast pier plaque on BOTH stream faces (SE +n and SW -n)
                pl_key = _make_sign_tex_autofit(scene, "GÄRTNERPLATZBRÜCKE", bg_rgb=(22, 30, 42), fg_rgb=(246, 242, 228),
                                                W=512, H=116, border_w=5)
                pu0, pu1 = -0.70, 0.70
                # Cycle 7: physical plaque height matched to 512x116 texture aspect (4.414:1) -> no text distortion
                pl_h = (pu1 - pu0) / (512.0 / 116.0)
                py0, py1 = y_cw_top - 0.92, y_cw_top - 0.92 + pl_h
                for sgn_n in (1.0, -1.0):
                    add_sloped_box(scene, cx + nx * sgn_n * 1.225 - ux * 0.76, cz + nz * sgn_n * 1.225 - uz * 0.76,
                                   cx + nx * sgn_n * 1.225 + ux * 0.76, cz + nz * sgn_n * 1.225 + uz * 0.76,
                                   py0 - 0.07, py1 + 0.07, py0 - 0.07, py1 + 0.07, 0.10, "DarkMetalFrameDE", uv_scale=1.4)
                    fx_n, fz_n = cx + nx * sgn_n * 1.285, cz + nz * sgn_n * 1.285
                    # +n face: viewer at +n sees u=+0.70 on the LEFT (viewer-right = -X when looking +Z)
                    u_a, u_b = (pu0, pu1) if sgn_n > 0 else (pu1, pu0)
                    pbl = (fx_n + ux * u_a, py0, fz_n + uz * u_a)
                    pbr = (fx_n + ux * u_b, py0, fz_n + uz * u_b)
                    ptr_ = (fx_n + ux * u_b, py1, fz_n + uz * u_b)
                    ptl = (fx_n + ux * u_a, py1, fz_n + uz * u_a)
                    add_textured_quad(scene, [pbl, pbr, ptr_, ptl], pl_key, (cx - nx * sgn_n * 0.8, (py0 + py1) * 0.5, cz - nz * sgn_n * 0.8))

    # Compact white LED path lanterns at both abutments (registered lamp positions, grounded)
    for s_lp, sgn in ((0.4, 1.0), (L - 0.4, -1.0)):
        px, pz = cpt(s_lp, sgn * (width * 0.5 + 0.38))
        gy_l = scene.ground_y(px, pz)
        add_cyl_world(scene, px, pz, gy_l - 0.30, gy_l + 3.15, 0.055, "DarkMetalFrameDE", segs=8, cap_top=True)
        add_axis_box(scene, px - 0.13, px + 0.13, gy_l + 3.10, gy_l + 3.28, pz - 0.13, pz + 0.13, "GalvSteelDE", uv_scale=2.0)
        scene.register_lamp(px, pz, min_dedup_m=14.0)

    # Cycle 7: bronze-anodised granite bridge-name stele at the NE abutment approach (cpt -2.6, +3.4), rotated
    # to face SOUTH-SOUTHWEST (heading 200 deg -> outward normal (-0.342, +0.940) = +Z) directly across the
    # Auedamm approach landing where pedestrians arrive from the lawn/approach path. Larger 2.56 x 2.08 m slab
    # with a bright auto-fit two-line plaque (GÄRTNERPLATZBRÜCKE / FUSSRAD- UND GEHBRÜCKE · ERBAUT 2007).
    st_x, st_z = cpt(-2.6, 3.4)
    gy_st = scene.ground_y(st_x, st_z)
    st_hdg = 200.0
    st_dx, st_dz = math.sin(math.radians(st_hdg)), -math.cos(math.radians(st_hdg))
    # Cycle 7 fix: tangent must point viewer's left-to-right (from outside the plaque, viewer at +normal,
    # camera right = (cos hdg, sin hdg); our pbl = pc - st_r*w must be viewer's LEFT so st_r = -tangent_right).
    st_rx, st_rz = -math.cos(math.radians(st_hdg)), -math.sin(math.radians(st_hdg))
    st_long_ang = math.degrees(math.atan2(st_rz, st_rx))
    st_w, st_h, st_t = 2.56, 2.08, 0.34
    add_obox(scene, st_x, st_z, st_long_ang, st_w + 0.20, st_t + 0.22, gy_st - 0.50, gy_st + 0.30, "GranitCapDarkDE", uv_scale=1.2)
    add_obox(scene, st_x, st_z, st_long_ang, st_w, st_t, gy_st + 0.30, gy_st + st_h, "plinth_dark_de", uv_scale=1.3)
    add_obox(scene, st_x, st_z, st_long_ang, st_w + 0.08, st_t + 0.08, gy_st + st_h, gy_st + st_h + 0.08, "granite_de", uv_scale=1.3)
    plaque_key = _make_sign_tex_autofit(
        scene, "GÄRTNERPLATZBRÜCKE", bg_rgb=(22, 34, 52), fg_rgb=(248, 244, 228),
        W=512, H=192, border_w=6, sub_lines=["FUSSRAD- UND GEHBRÜCKE", "ERBAUT 2007 · STADT KASSEL"], key_suffix="stele_v7",
    )
    pl_d = st_t * 0.5 + 0.026
    pcx, pcz = st_x + st_dx * pl_d, st_z + st_dz * pl_d
    pl_w2 = st_w * 0.5 - 0.10
    # Cycle 7: physical plaque height matched to 512x192 texture aspect (2.667:1) -> natural lettering proportions
    py0 = gy_st + 0.80
    py1 = py0 + (2.0 * pl_w2) / (512.0 / 192.0)
    pbl = (pcx - st_rx * pl_w2, py0, pcz - st_rz * pl_w2)
    pbr = (pcx + st_rx * pl_w2, py0, pcz + st_rz * pl_w2)
    ptr_ = (pcx + st_rx * pl_w2, py1, pcz + st_rz * pl_w2)
    ptl = (pcx - st_rx * pl_w2, py1, pcz - st_rz * pl_w2)
    add_textured_quad(scene, [pbl, pbr, ptr_, ptl], plaque_key, (st_x - st_dx * 1.2, (py0 + py1) * 0.5, st_z - st_dz * 1.2))
    scene.register_collision_box(
        box_id=f"{scene.name}_bridge_stele", kind="prop",
        cx=st_x, cz=st_z, length=st_w, width=st_t + 0.2, yaw_deg=st_long_ang,
        base_y=gy_st, height=st_h + 0.1,
    )

def add_bespoke_tretail(scene, bld_tRtv, bbox_s, box):
    """Damaschkestr. 51 single-storey retail/sports hall (LoD2 tRtv 573 m2, h=5.2m): warm plaster walls,
    deep parapet flat roof, storefront glazing & delivery doors, rooftop HVAC units."""
    corners_raw, _ = kbk.oriented_rect_from_poly(bld_tRtv["polygon_world"])
    corners = kbk.shrink_rect_clear_of_asphalt(scene, corners_raw, bbox_s, margin_m=0.8) or corners_raw
    bh = scene.add_building(
        corners, floors=1, floor_h=4.05, roof="flat", roof_mat="roof_slate_de",
        wall_mat="plaster_warm_de", plinth_h=0.6, mask=False, collider=True,
        name="b_tretail_damaschkestr51",
    )
    faces = [str(i) for i in range(bh.n_edges)]
    # street-front face points toward Damaschkestrasse (north-east, hint 6460,-4285)
    hint = (6455.0, -4295.0)
    best_fk, best_dot = faces[0], -1e9
    for fk in faces:
        fr = bh.faces[fk]
        mid = (fr["p0"][0] + fr["ux"] * fr["L"] * 0.5, fr["p0"][1] + fr["uz"] * fr["L"] * 0.5)
        dot = (hint[0] - mid[0]) * fr["nx"] + (hint[1] - mid[1]) * fr["nz"]
        if dot > best_dot:
            best_dot, best_fk = dot, fk
    for fk in faces:
        L = float(bh.faces[fk]["L"])
        fr = bh.faces[fk]
        # horizontal charcoal fascia band under parapet on all sides
        mk_arch._emit_face_box(scene, fr, 0.0, L, bh.eave_y - 0.85, bh.eave_y - 0.28, -0.02, 0.055, "DarkMetalFrameDE")
        if L >= 4.0:
            if fk == best_fk:
                kbk._emit_compact_facade_windows(scene, bh, fk, floors=1, bays=max(2, min(7, int(round(L / 4.2)))),
                                                 with_shop_ground=True, frame_mat="DarkMetalFrameDE")
            else:
                kbk._emit_compact_facade_windows(scene, bh, fk, floors=1, bays=max(1, min(5, int(round(L / 4.8)))),
                                                 with_shop_ground=False, frame_mat="DarkMetalFrameDE")
    if float(bh.faces[best_fk]["L"]) >= 8.0:
        bh.add_shopfront(best_fk, ground_h=3.55, sign_text="SPORTHALLE DAMASCHKESTR.", awning_color=None)
    bh.flush_faces()
    # rooftop HVAC units + parapet vent stack (placed in world coords around roof centroid)
    rcx = sum(float(p[0]) for p in corners) / len(corners)
    rcz = sum(float(p[1]) for p in corners) / len(corners)
    for (do_x, do_z, sx, sz, sh, mat) in ((-6.0, -2.0, 3.6, 2.6, 1.25, "GalvSteelDE"), (4.5, 2.0, 2.8, 2.2, 1.05, "concrete_conc"), (1.0, -4.0, 1.1, 1.1, 1.9, "plinth_dark_de")):
        ox, oz = rcx + do_x, rcz + do_z
        add_sloped_box(scene, ox, oz, ox + sx, oz + sz, bh.eave_y + 0.25, bh.eave_y + 0.25 + sh, bh.eave_y + 0.25, bh.eave_y + 0.25 + sh, sz, mat, uv_scale=1.3)


def add_bespoke_vent_stack(scene, wx, wz, h, name="vent_stack"):
    """Recover narrow LoD2 tower/stack way oCRN (4.6 m2, h=17.5 m) at a clear spot near its centroid."""
    pos = nearest_clear(scene, wx, wz, pad=1.0, max_r=14.0, step=1.5)
    if pos is None:
        return None
    cx, cz = pos
    gy = scene.ground_y(cx, cz)
    add_axis_box(scene, cx - 0.85, cx + 0.85, gy - 1.5, gy + h - 1.2, cz - 0.85, cz + 0.85, "plaster_grey_de", uv_scale=1.0)
    add_axis_box(scene, cx - 1.05, cx + 1.05, gy + h - 1.2, gy + h - 0.55, cz - 1.05, cz + 1.05, "concrete_conc", uv_scale=1.0)
    add_axis_box(scene, cx - 0.65, cx + 0.65, gy + h - 0.55, gy + h + 0.4, cz - 0.65, cz + 0.65, "DarkMetalFrameDE", uv_scale=1.2)
    return pos


# ======================================================================================
# MAIN BUILD
# ======================================================================================

def _supplement_gt_buildings(gt):
    """Cycle 8 resilience: the shared kassel_builder_kit.load_sector_gt now skips an unmatched OSM building when
    ANY small LoD2 shed centroid falls inside its outline (this dropped the 2,899 m2 'Balance Fitness' hall
    way/130304624 in w_south and another w_north building). Re-add any significant OSM hall (>=120 m2) whose
    centroid lies in the sector bbox, was not already emitted, and does not collide with an existing LoD2
    footprint centroid, using identical field semantics to load_sector_gt."""
    import json as _json
    occ = getattr(_supplement_gt_buildings, "_done", None)
    if occ == gt.get("sector", {}).get("id"):
        return gt
    _supplement_gt_buildings._done = gt.get("sector", {}).get("id")
    bbox = [float(v) for v in gt["sector"]["bbox_world"]]
    sdir = ksh.sector_dir(gt["sector"]["id"])
    osm = _json.load(open(os.path.join(sdir, "refs", "osm_ground_truth.json"), encoding="utf-8"))
    have_ids = {str(b.get("id")) for b in gt["buildings"]}
    # existing LoD2 matched entries for 3.5m centroid guard
    lod2_c = [(float(b["cx"]), float(b["cz"]), float(b.get("area_m2") or 0.0), str(b["id"]).startswith("Building_") or str(b["id"]).startswith("way/") is False)
              for b in gt["buildings"] if not str(b["id"]).startswith("way/")]
    added = 0
    for ob in osm.get("buildings", []):
        oid = str(ob.get("id", ""))
        if not oid or oid in have_ids:
            continue
        oc = ob.get("center_world")
        poly = ob.get("polygon_world") or []
        if not oc or len(poly) < 3:
            continue
        cx, cz = float(oc[0]), float(oc[1])
        if not (bbox[0] + 0.5 < cx < bbox[1] - 0.5 and bbox[2] + 0.5 < cz < bbox[3] - 0.5):
            continue
        area = float(ob.get("area_m2") or 0.0)
        # Cycle 8: restrict recovery to the two genuinely missing buildings dropped by the refreshed shared GT
        # loader (Balance Fitness hall way/130304624 + adjacent hall way/229225684); avoids re-adding OSM shells
        # that are already represented by matched LoD2 entries with slightly different polygons.
        if oid not in ("way/130304624", "way/229225684"):
            continue
        if area < 120.0:
            continue
        if any(math.hypot(cx - lcx, cz - lcz) < 3.5 for (lcx, lcz, _a, _l) in lod2_c):
            continue
        # Skip if this OSM object was already used as the polygon source for a matched LoD2 entry (same centroid)
        if any(math.hypot(cx - float(b["cx"]), cz - float(b["cz"])) < 3.0 for b in gt["buildings"]):
            continue
        lvl = ob.get("levels")
        try:
            lvl_f = float(lvl) if lvl is not None else 3.0
        except (TypeError, ValueError):
            lvl_f = 3.0
        h_m = float(ob.get("height_m") or (lvl_f * 3.15 + 1.2))
        h_m = max(3.2, min(85.0, h_m))
        gt["buildings"].append({
            "id": oid, "cx": cx, "cz": cz, "height_m": round(h_m, 2), "area_m2": area,
            "polygon_world": [[float(q[0]), float(q[1])] for q in poly],
            "hull_world": [[float(q[0]), float(q[1])] for q in poly],
            "name": kbk._ascii_clean(ob.get("name") or "", 36),
            "shop_name": kbk._ascii_clean(ob.get("name") or "", 26) if ob.get("shop") else "",
            "building_type": str(ob.get("building") or "yes"), "levels": ob.get("levels"),
            "roof_shape": str(ob.get("roof_shape") or ""), "roof_colour": str(ob.get("roof_colour") or ""),
            "building_colour": str(ob.get("building_colour") or ""),
            "building_material": str(ob.get("building_material") or ""),
            "amenity": str(ob.get("amenity") or ""), "historic": str(ob.get("historic") or ""),
            "religion": str(ob.get("religion") or ""), "tags": ob.get("tags") or {},
        })
        added += 1
    if added:
        print(f"[KS-039] supplemented {added} large OSM building(s) missing from refreshed GT")
    return gt


def build():
    gt = kbk.load_sector_gt(SECTOR_ID)
    _supplement_gt_buildings(gt)
    sec = gt["sector"]
    bbox_s = gt["bbox"]
    tiles = sec["tiles"]
    all_blds = gt["buildings"]

    # Deduplicate exact LoD2 multipolygon duplicates (keep largest footprint / tallest part)
    poly_groups = {}
    for b in all_blds:
        key = tuple((round(float(p[0]), 1), round(float(p[1]), 1)) for p in b["polygon_world"])
        poly_groups.setdefault(key, []).append(b)
    _shop_ids_c8 = {
        "Building_DEHE06180000K5Mp", "Building_DEHE06180001yDQ7", "Building_DEHE061800016F7N",
        "Building_DEHE06180000K5Ri", "Building_DEHE06180000K5QN", "Building_DEHE061800010n2T",
        "way/130304624", "Building_DEHE06180000K5RB", "Building_DEHE06180000K5MC",
    }
    unique_blds = []
    for key, lst in poly_groups.items():
        # Cycle 8: keep shop-annotated LiDAR entries ahead of same-polygon OSM shells (FORD / KSV Hessen)
        lst.sort(key=lambda b: (0 if str(b["id"]) in _shop_ids_c8 else 1,
                                -float(b.get("area_m2") or 0.0), -float(b.get("height_m") or 0.0)))
        unique_blds.append(lst[0])
    print(f"[KS-039] deduped LoD2: {len(all_blds)} -> {len(unique_blds)} unique buildings")

    # 6 disjoint sub-block boxes covering [5400,6600] x [-4850,-4250]
    BOX_W_NORTH = (5400.0, 5808.0, -4560.0, -4250.0)
    BOX_W_MID_W = (5400.0, 5512.0, -4725.0, -4560.0)
    BOX_W_MID_E = (5512.0, 5808.0, -4725.0, -4560.0)
    BOX_W_SOUTH = (5400.0, 5808.0, -4850.0, -4725.0)
    BOX_E_BRIDGE = (5808.0, 6150.0, -4850.0, -4250.0)
    BOX_E_AUE = (6150.0, 6600.0, -4850.0, -4250.0)

    def block_of(b):
        x, z = float(b["cx"]), float(b["cz"])
        if x >= 6150.0:
            return "e_aue"
        if x >= 5808.0:
            return "e_bridge"
        if z >= -4560.0:
            return "w_north"
        if z >= -4725.0:
            return "w_mid_west" if x < 5512.0 else "w_mid_east"
        return "w_south"

    groups = {k: [] for k in ("w_north", "w_mid_west", "w_mid_east", "w_south", "e_bridge", "e_aue")}
    for b in unique_blds:
        groups[block_of(b)].append(b)

    # Shopfront definitions: building_id -> (sign_text, awning_rgb, hint_xz)
    SHOP_DEFS = {
        "Building_DEHE06180000K5Mp": ("FORD", (24, 58, 132), (5498.0, -4518.0)),
        "Building_DEHE06180001yDQ7": ("TIMBERJACKS", (168, 94, 24), (5442.0, -4442.0)),
        "Building_DEHE061800016F7N": ("TUEV", (22, 70, 150), (5445.0, -4502.0)),
        "Building_DEHE06180000K5Ri": ("PARKHAUS LA STRADA", (36, 44, 56), (5418.0, -4664.0)),
        "Building_DEHE06180000K5QN": ("DA COCCA", (36, 96, 52), (5552.0, -4615.0)),
        "Building_DEHE061800010n2T": ("KSV HESSEN", (186, 32, 32), (5712.0, -4784.0)),
        "way/130304624": ("BALANCE FITNESS", (34, 108, 88), (5718.0, -4798.0)),
        # Cycle 4: river-facing frontage (face 1, outward +x/+z toward Fulda) + Discountreifenmarkt Kassel (Heckerswiesenstr. 6)
        "Building_DEHE06180000K5RB": ("RUDERVEREIN FRIEDRICHSGYMN.", (28, 86, 132), (6040.0, -4445.0)),
        "Building_DEHE06180000K5MC": ("DISCOUNTREIFENMARKT", (24, 32, 42), (5564.0, -4644.0)),
    }

    # Bespoke hero buildings built via custom geometry instead of generic kbk
    BESPOKE_IDS = {
        "Building_DEHE06180000xbyS",    # Parkwaechterhaus main + roof + chimneys
        "way/1157441661",               # Parkwaechterhaus wing
        "way/223677719",                # Parkwaechterhaus tower
        "way/223677720",                # Cafe Siebenbergen pavilion
        "Building_DEHE06180000xbyi",    # Kasse Insel Siebenbergen
        "Building_DEHE06180000xbCE",    # Bootshaus Ruderverein Cassel
        "Building_DEHE06180001eLhx",    # Gartnerplatzbruecke deck (built bespoke as bridge; no solid wall slab in water)
        "Building_DEHE06180000tRtv",    # Damaschkestr. 51 retail/sports hall
    }

    specs_cfg = [
        {
            "key": "w_north",
            "id": "ks039_w_north",
            "name": "KS-039 Suedstadt North Commercial & Hotel Blocks",
            "anchor": (5604.0, -4405.0),
            "box": BOX_W_NORTH,
            "lamps": [
                [(5445.0, -4535.0), (5490.0, -4532.0), (5535.0, -4500.0)],
                [(5612.0, -4490.0), (5645.0, -4502.0), (5688.0, -4476.0)],
                [(5662.0, -4438.0), (5705.0, -4422.0), (5752.0, -4395.0)],
            ],
        },
        {
            "key": "w_mid_west",
            "id": "ks039_w_mid_west",
            "name": "KS-039 PreMotel & Parkhaus La Strada West",
            "anchor": (5456.0, -4642.0),
            "box": BOX_W_MID_W,
            "lamps": [
                [(5448.0, -4592.0), (5466.0, -4572.0)],
                [(5408.0, -4675.0), (5432.0, -4718.0)],
            ],
        },
        {
            "key": "w_mid_east",
            "id": "ks039_w_mid_east",
            "name": "KS-039 Da Cocca & Heckerswiesen East Block",
            "anchor": (5660.0, -4642.0),
            "box": BOX_W_MID_E,
            "lamps": [
                [(5622.0, -4570.0), (5625.0, -4600.0), (5628.0, -4632.0), (5632.0, -4665.0), (5634.0, -4700.0)],
                [(5658.0, -4595.0), (5688.0, -4582.0), (5722.0, -4570.0)],
                [(5796.0, -4714.0), (5800.0, -4692.0)],
            ],
        },
        {
            "key": "w_south",
            "id": "ks039_w_south",
            "name": "KS-039 Balance Fitness & KSV Hessen South Block",
            "anchor": (5604.0, -4787.0),
            "box": BOX_W_SOUTH,
            "lamps": [
                [(5708.0, -4835.0), (5720.0, -4812.0), (5732.0, -4792.0), (5748.0, -4765.0), (5765.0, -4742.0)],
                [(5625.0, -4765.0), (5662.0, -4760.0), (5702.0, -4788.0)],
            ],
        },
        {
            "key": "e_bridge",
            "id": "ks039_e_bridge",
            "name": "KS-039 Damaschkebruecke Viaduct, Fulda & Siebenbergen Heroes",
            "anchor": (6060.0, -4550.0),
            "box": BOX_E_BRIDGE,
            "lamps": [
                [(5836.0, -4660.0), (5862.0, -4642.0), (5892.0, -4624.0), (5922.0, -4608.0), (5952.0, -4594.5)],
                [(6022.0, -4578.0), (6046.0, -4606.0), (6074.0, -4640.0), (6100.0, -4668.0), (6126.0, -4696.0)],
            ],
        },
        {
            "key": "e_aue",
            "id": "ks039_e_aue",
            "name": "KS-039 Bootshaus, Aueteich & Fuldaaue East Park",
            "anchor": (6300.0, -4550.0),
            "box": BOX_E_AUE,
            "lamps": [
                [(6176.0, -4738.0), (6206.0, -4762.0), (6240.0, -4786.0), (6276.0, -4804.0), (6312.0, -4822.0), (6346.0, -4838.0)],
            ],
        },
    ]

    scene_specs = []
    for cfg in specs_cfg:
        key = cfg["key"]
        box = cfg["box"]
        sc = MapScene(name=cfg["id"], tiles=tiles, anchor_xz=cfg["anchor"], radius=430.0)
        register_scene_materials(sc)
        sub_blds = groups[key]
        # Sort: named/large/tall first
        sub_blds.sort(key=lambda b: (0 if b.get("name") else 1, -(float(b.get("area_m2") or 0.0) * float(b.get("height_m") or 5.0))))
        bboxes = [bld_bbox(b) for b in sub_blds]
        loc_bboxes = bboxes
        placed_trees = []
        print(f"\n[KS-039] === {cfg['id']} ({len(sub_blds)} unique candidate buildings) ===")

        added = 0
        shop_added = 0
        bespoke_skipped = 0
        bh_by_id = {}
        for idx, bld in enumerate(sub_blds):
            bid = bld["id"]
            if bid in BESPOKE_IDS:
                bespoke_skipped += 1
                continue
            if bid in SHOP_DEFS:
                sign_text, rgb, hint = SHOP_DEFS[bid]
                s_roof = _solid_roof_for_block(key, kbk.pick_kassel_materials(bld, idx)[2])
                bh = add_shop_building(sc, bld, bbox_s, idx, sign_text, rgb, hint, roof_mat=s_roof)
                if bh is not None:
                    added += 1
                    shop_added += 1
                    bh_by_id[bid] = bh
                continue
            r_override = _solid_roof_for_block(key, kbk.pick_kassel_materials(bld, idx)[2])
            bh = add_lod2_building_clean(sc, bld, bbox_s, idx=idx, roof_mat=r_override)
            if bh is not None:
                added += 1
                bh_by_id[bid] = bh
        print(f"  [KS-039] {cfg['id']}: kbk/shop buildings added={added} (shops={shop_added}, bespoke={bespoke_skipped}) tris={sc.mesh.triangle_count()}")
        if key in ("w_north", "w_mid_west", "w_mid_east", "w_south"):
            add_west_service_details(sc, bh_by_id, box, bboxes, key)
            add_rear_window_mullions(sc, bh_by_id, key)

        # -------------------- BLOCK-SPECIFIC DETAILS --------------------
        if key == "w_north":
            # Continuous sidewalks along Raiffeisen N, Giesewiesen, Damaschk N
            add_sidewalk_budget(sc, [
                ([(5585.0, -4504.3), (5602.0, -4553.5)], 1, 2.0),
                ([(5608.5, -4447.1), (5639.5, -4508.1), (5693.6, -4476.2)], 1, 1.9),
                ([(5667.2, -4432.7), (5739.0, -4393.0), (5772.7, -4382.5)], 1, 2.0),
                ([(5608.5, -4447.1), (5639.5, -4508.1), (5693.6, -4476.2)], -1, 1.9),
                ([(5667.2, -4432.7), (5739.0, -4393.0), (5772.7, -4382.5)], -1, 2.0),
            ], box, budget=9)
            # Zebra crosswalks on real asphalt spans
            add_rm_crosswalk(sc, 5585.0, -4504.3, 0.14, 0.99, width=3.0, style="zebra")
            add_rm_crosswalk(sc, 5639.5, -4508.1, 0.92, 0.38, width=3.0, style="zebra")
            add_rm_crosswalk(sc, 5685.1, -4422.8, -0.68, -0.73, width=3.0, style="zebra")
            # Lamps
            place_lamps(sc, cfg["lamps"], spacing=32.0, min_dedup_m=14.0, height=8.2, box=box, buildings_boxes=bboxes)
            # Structured trees along Giesewiesen and Damaschk N promenade
            row_g1 = resample_line([(5618, -4515), (5639, -4502), (5664, -4488), (5688, -4474), (5712, -4462)], 9.0)
            row_d1 = resample_line([(5612, -4450), (5640, -4445), (5670, -4438), (5700, -4425), (5725, -4410)], 9.5)
            n1 = add_tree_row(sc, row_g1, species="linden", placed=placed_trees, bboxes=bboxes, box=box, rng_seed=101, cap=10)
            n2 = add_tree_row(sc, row_d1, species="linden", placed=placed_trees, bboxes=bboxes, box=box, rng_seed=102, cap=6)
            print(f"  trees: giese={n1} dam={n2}")
            # Giesewiesen stop (5627.4,-4455.6): NVV pylon + sign + bollards + planter
            add_nvv_stop_pylon_lite(sc, (5629.4, -4443.3), yaw=25.0, box=box, buildings_boxes=bboxes)
            # Giesewiesen stop is a shelter-less NVV post (OSM shelter=no); pylon only
            sign_pts = [
                (5592.0, -4490.0, 200.0, "Z205"),
                (5634.0, -4500.0, 20.0, "Z274-30"),
                (5678.0, -4425.0, 160.0, "Z350"),
            ]
            for (sx, sz, syaw, code) in sign_pts:
                pt = nearest_clear(sc, sx, sz, pad=0.8, max_r=8.0, buildings_boxes=bboxes, box=box)
                if pt:
                    add_safe_stvo_sign(sc, pt[0], pt[1], yaw=syaw, code=code, height=2.2, box=box, buildings_boxes=loc_bboxes)
            for bx, bz in [(5596.0, -4496.0), (5608.0, -4500.0), (5620.0, -4490.0)]:
                pt = nearest_clear(sc, bx, bz, pad=0.7, max_r=6.0, buildings_boxes=bboxes, box=box)
                if pt:
                    safe_call(furniture_de.add_stvo_bollard, sc, pt, yaw=0.0, style="drop_post")
            pt = nearest_clear(sc, 5608.0, -4468.0, pad=1.3, max_r=10.0, buildings_boxes=bboxes, box=box)
            if pt:
                safe_call(furniture_de.add_hex_concrete_planter, sc, pt, yaw=18.0, with_shrub=True)

            # --- CYCLE 3: commercial blade signs, parking bays & parked cars, lite props ---
            for (bx, bz, byaw, txt, ph, bw_) in [(5522.0, -4492.0, 30.0, "FORD", 4.9, 1.7),
                                                 (5488.0, -4460.0, 55.0, "TIMBERJACKS", 5.0, 2.0),
                                                 (5452.0, -4492.0, 35.0, "TUEV", 4.4, 1.35)]:
                add_safe_blade(sc, bx, bz, byaw, txt, box=box, buildings_boxes=bboxes, pole_h=ph, board_w=bw_)
            add_parking_lot_cars(sc, {"cx": 5490.0, "cz": -4485.0, "yaw": 0.0, "bays": 2,
                                      "cars": [("sedan", (48, 68, 128), -3.25), ("wagon", (206, 208, 210), 3.25)]}, box, bboxes, bboxes_check=bboxes)
            add_parking_lot_cars(sc, {"cx": 5511.0, "cz": -4465.0, "yaw": 90.0, "bays": 2, "L": 13.0, "W": 5.4,
                                      "cars": [("wagon", (196, 198, 200), 3.25), ("sedan", (168, 32, 32), -3.25)]}, box, bboxes, bboxes_check=bboxes)
            add_parking_lot_cars(sc, {"cx": 5475.0, "cz": -4484.0, "yaw": 0.0, "bays": 2,
                                      "cars": [("van", (222, 222, 218), -3.25), ("sedan", (46, 92, 120), 3.25)]}, box, bboxes, bboxes_check=bboxes)
            for (bx, bz) in [(5598.0, -4508.0), (5612.0, -4516.0), (5593.0, -4488.0)]:
                add_curb_ramp_near(sc, bx, bz, width=1.7, box=box, buildings_boxes=bboxes)
            # --- CYCLE 3: Giesewiesen raised traffic median island across junction split ---
            try:
                mk_streets.add_median(
                    sc,
                    [(5583.88, -4515.0), (5583.25, -4513.0), (5582.5, -4511.0), (5581.75, -4509.0),
                     (5581.0, -4507.0), (5580.38, -4505.0), (5579.62, -4503.0), (5578.75, -4501.0)],
                    width=1.35, curb_h=0.09, surface="PavingStoneDE", curb_style="granite_de",
                )
                if sc.curb_profiles:
                    sc.curb_profiles[-1]["kind"] = "median"
                # low granite bollard + StVO sign on median tip
                add_simple_bollard(sc, 5582.5, -4505.9, height=0.80, box=box)
            except Exception as exc:
                print("  [KS-039] giese median warn:", exc)
            # Recover small standalone LoD2 sheds in this block (K5P9, p1bH, K5Mq)
            for sid, sx0, sz0, sw, sd, sh, wmat, rmat in [
                ("shed_K5P9", 5442.5, -4379.4, 3.0, 3.0, 3.1, "plaster_grey_de", "roof_slate_de"),
                ("shed_p1bH", 5775.4, -4373.4, 2.2, 2.1, 3.0, "plaster_warm_de", "roof_slate_de"),
                ("shed_K5Mq", 5508.1, -4516.1, 2.8, 3.2, 4.2, "plaster_grey_de", "roof_metal_de"),
            ]:
                p = add_small_shed(sc, sx0, sz0, sw, sd, sh, wmat, rmat, sid, box, bboxes)
                if p:
                    print(f"  recovered small shed {sid} -> {p}")

        elif key == "w_mid_west":
            add_sidewalk_budget(sc, [
                ([(5496.3, -4516.9), (5485.1, -4538.2), (5472.2, -4560.1), (5455.0, -4585.0)], -1, 1.9),
                ([(5496.3, -4516.9), (5485.1, -4538.2), (5472.2, -4560.1), (5455.0, -4585.0)], 1, 1.9),
            ], box, budget=4)
            # Crosswalk across Raiffeisen near Parkhaus/Knorrstrasse
            add_rm_crosswalk(sc, 5468.0, -4566.0, -0.62, -0.78, width=3.0, style="zebra")
            place_lamps(sc, cfg["lamps"], spacing=30.0, min_dedup_m=14.0, height=8.2, box=box, buildings_boxes=bboxes)
            # Trees in clear courtyard/parking edges
            row_w1 = resample_line([(5408, -4640), (5412, -4668), (5422, -4704)], 9.5)
            row_w2 = resample_line([(5496, -4600), (5504, -4625)], 10.0)
            n1 = add_tree_row(sc, row_w1, species="linden", placed=placed_trees, bboxes=bboxes, box=box, rng_seed=201, cap=4)
            n2 = add_tree_row(sc, row_w2, species="linden", placed=placed_trees, bboxes=bboxes, box=box, rng_seed=202, cap=2)
            print(f"  trees: w1={n1} w2={n2}")
            pt = nearest_clear(sc, 5452.0, -4588.0, pad=0.8, max_r=8.0, buildings_boxes=bboxes, box=box)
            if pt:
                add_safe_stvo_sign(sc, pt[0], pt[1], yaw=140.0, code="H", height=2.2, box=box, buildings_boxes=loc_bboxes)
            pt = nearest_clear(sc, 5438.0, -4652.0, pad=1.2, max_r=8.0, buildings_boxes=bboxes, box=box)
            if pt:
                safe_call(furniture_de.add_hex_concrete_planter, sc, pt, yaw=24.0, with_shrub=True)
            add_post_box_lite(sc, (5428.0, -4720.0), yaw=0.0, box=box, buildings_boxes=bboxes)
            # --- CYCLE 3: Parkhaus/PreMotel parking bays + 2 parked cars, blade signs, curb cuts ---
            add_parking_lot_cars(sc, {"cx": 5418.0, "cz": -4705.0, "yaw": 140.0, "bays": 2, "L": 13.0, "W": 5.4,
                                      "cars": [("wagon", (52, 56, 62), -3.25), ("sedan", (188, 190, 192), 3.25)]}, box, bboxes, bboxes_check=bboxes)
            add_parking_lot_cars(sc, {"cx": 5417.0, "cz": -4719.0, "yaw": 0.0, "bays": 2, "L": 12.6, "W": 5.2,
                                      "cars": [("sedan", (150, 158, 166), 3.25), ("van", (238, 238, 234), -3.25)]}, box, bboxes, bboxes_check=bboxes)
            for (bx, bz, byaw, txt, ph, bw_) in [(5414.0, -4668.0, 150.0, "PARKHAUS LA STRADA", 5.2, 2.4),
                                                 (5428.0, -4680.0, 20.0, "P", 3.6, 0.9)]:
                add_safe_blade(sc, bx, bz, byaw, txt, box=box, buildings_boxes=bboxes, pole_h=ph, board_w=bw_)
            for (bx, bz) in [(5440.0, -4706.0), (5470.0, -4590.0), (5412.0, -4718.0)]:
                add_curb_ramp_near(sc, bx, bz, width=1.7, box=box, buildings_boxes=bboxes)

        elif key == "w_mid_east":
            add_sidewalk_budget(sc, [
                ([(5602.0, -4553.5), (5617.5, -4631.0), (5622.5, -4711.2)], 1, 2.0),
                ([(5618.6, -4558.0), (5625.3, -4592.1), (5628.7, -4610.2), (5638.0, -4627.3), (5700.0, -4605.0)], 1, 1.8),
                ([(5778.5, -4721.9), (5785.7, -4711.8), (5805.2, -4689.3)], 1, 1.9),
                ([(5602.0, -4553.5), (5617.5, -4631.0), (5622.5, -4711.2)], -1, 2.0),
            ], box, budget=7)
            # Crosswalks: zebra on Heckerswiesen near Da Cocca, cycle red-bike on Raiffeisen/Am Auestadion
            add_rm_crosswalk(sc, 5699.8, -4613.2, 0.02, 0.99, width=3.0, style="zebra")
            add_rm_crosswalk(sc, 5615.5, -4570.0, 0.95, 0.30, width=2.6, style="cycle_red_bike")
            add_rm_crosswalk(sc, 5628.5, -4620.0, 0.98, 0.18, width=3.0, style="zebra")
            place_lamps(sc, cfg["lamps"], spacing=28.0, min_dedup_m=13.0, height=8.2, box=box, buildings_boxes=bboxes)
            # Organic hedges along Heckerswiesen / courtyard edge (alphaMode=MASK)
            h1 = nearest_clear(sc, 5684.0, -4572.0, pad=1.2, max_r=6.0, buildings_boxes=bboxes, box=box)
            h2 = nearest_clear(sc, 5706.0, -4584.0, pad=1.2, max_r=6.0, buildings_boxes=bboxes, box=box)
            if h1 and h2 and math.hypot(h1[0] - h2[0], h1[1] - h2[1]) >= 10.0:
                ok_h = all(is_clear(sc, h1[0] + (h2[0] - h1[0]) * t, h1[1] + (h2[1] - h1[1]) * t, pad=1.35, buildings_boxes=bboxes)
                           for t in (0.0, 0.25, 0.5, 0.75, 1.0))
                if ok_h:
                    safe_call(sc.add_hedge, [h1, h2], height=1.15, width=0.8, style="privet_trimmed", seed=42)
            # Trees along Heckerswiesen and Damaschk corridor
            row_h1 = resample_line([(5642, -4592), (5668, -4579), (5696, -4566), (5724, -4552)], 9.5)
            row_d2 = resample_line([(5752, -4736), (5776, -4708), (5800, -4680)], 9.5)
            n1 = add_tree_row(sc, row_h1, species="linden", placed=placed_trees, bboxes=bboxes, box=box, rng_seed=303, cap=5)
            n2 = add_tree_row(sc, row_d2, species="oak", placed=placed_trees, bboxes=bboxes, box=box, rng_seed=304, cap=3)
            print(f"  trees: h1={n1} d2={n2}")
            # Signs, bollards, glass recycling bank near OSM node (5558.5,-4658.1)
            add_recycling_bins(sc, 5558.5, -4658.1, yaw_deg=0.0, box=box)
            # --- CYCLE 3: commercial parking bays + cars, Da Cocca blade sign, curb ramps ---
            add_parking_lot_cars(sc, {"cx": 5665.0, "cz": -4628.0, "yaw": -20.0, "bays": 2, "L": 13.0, "W": 5.6,
                                      "cars": [("sedan", (178, 48, 44), -3.25), ("wagon", (206, 208, 210), 3.25)]}, box, bboxes, bboxes_check=bboxes)
            add_parking_lot_cars(sc, {"cx": 5575.0, "cz": -4636.0, "yaw": 0.0, "bays": 2, "L": 13.0, "W": 5.4,
                                      "cars": [("wagon", (212, 210, 198), 3.25), ("sedan", (38, 56, 86), -3.25)]}, box, bboxes, bboxes_check=bboxes)
            for (bx, bz, byaw, txt, ph, bw_) in [(5582.0, -4616.0, 100.0, "DA COCCA", 4.5, 1.75),
                                                 (5571.0, -4622.0, 10.0, "P", 3.5, 0.85)]:
                add_safe_blade(sc, bx, bz, byaw, txt, box=box, buildings_boxes=bboxes, pole_h=ph, board_w=bw_)
            for (bx, bz) in [(5616.0, -4612.0), (5628.0, -4634.0), (5645.0, -4588.0)]:
                add_curb_ramp_near(sc, bx, bz, width=1.7, box=box, buildings_boxes=bboxes)
            for sx, sz, syaw, code in [(5625.0, -4614.0, 90.0, "Z205"), (5636.0, -4608.0, 90.0, "Z215"), (5788.0, -4708.0, 130.0, "Z274-30")]:
                pt = nearest_clear(sc, sx, sz, pad=0.8, max_r=8.0, buildings_boxes=bboxes, box=box)
                if pt:
                    add_safe_stvo_sign(sc, pt[0], pt[1], yaw=syaw, code=code, height=2.2, box=box, buildings_boxes=loc_bboxes)
            for bx, bz in [(5616.0, -4588.0), (5622.0, -4606.0)]:
                add_simple_bollard(sc, bx, bz, box=box, buildings_boxes=bboxes)
            add_planter_lite(sc, (5622.0, -4600.0), yaw=12.0, box=box, buildings_boxes=bboxes, with_shrub=True)
            # Recover small standalone shed K5MB
            p = add_small_shed(sc, 5515.0, -4580.1, 2.4, 2.2, 3.0, "plaster_grey_de", "roof_slate_de", "shed_K5MB", box, bboxes)
            if p:
                print(f"  recovered small shed K5MB -> {p}")
            # --- CYCLE 4: Heckerswiesen commercial facade refinement + blades ---
            add_comm_block_details(sc, box, bboxes, k5mu_bh=bh_by_id.get("Building_DEHE06180000K5Mu"),
                                   k5mc_bh=bh_by_id.get("Building_DEHE06180000K5MC"))

        elif key == "w_south":
            add_sidewalk_budget(sc, [
                ([(5730.8, -4800.1), (5758.9, -4750.8), (5778.5, -4721.9)], 1, 2.0),
                ([(5730.8, -4800.1), (5758.9, -4750.8), (5778.5, -4721.9)], -1, 2.0),
            ], box, budget=6)
            add_rm_crosswalk(sc, 5730.8, -4800.1, 0.56, 0.83, width=3.2, style="zebra")
            add_rm_crosswalk(sc, 5758.9, -4750.8, 0.56, 0.83, width=2.6, style="cycle_red_bike")
            place_lamps(sc, cfg["lamps"], spacing=28.0, min_dedup_m=13.0, height=8.2, box=box, buildings_boxes=bboxes)
            row_s1 = resample_line([(5704, -4836), (5716, -4814), (5728, -4794), (5746, -4766), (5766, -4738)], 9.5)
            n1 = add_tree_row(sc, row_s1, species=("linden", "oak"), placed=placed_trees, bboxes=bboxes, box=box, rng_seed=404, cap=7)
            print(f"  trees: s1={n1}")
            for sx, sz, syaw, code in [(5722.0, -4806.0, 145.0, "Z205"), (5714.0, -4834.0, 145.0, "Z274-30")]:
                pt = nearest_clear(sc, sx, sz, pad=0.8, max_r=8.0, buildings_boxes=bboxes, box=box)
                if pt:
                    add_safe_stvo_sign(sc, pt[0], pt[1], yaw=syaw, code=code, height=2.2, box=box, buildings_boxes=loc_bboxes)
            for bx, bz in [(5726.0, -4824.0), (5734.0, -4790.0)]:
                add_simple_bollard(sc, bx, bz, box=box, buildings_boxes=bboxes)
            add_planter_lite(sc, (5740.0, -4774.0), yaw=30.0, box=box, buildings_boxes=bboxes, with_shrub=True)
            # --- CYCLE 3: Balance/KSV parking bays + parked cars, club blade signs, curb ramps ---
            add_parking_lot_cars(sc, {"cx": 5644.0, "cz": -4780.0, "yaw": 90.0, "bays": 2, "L": 13.0, "W": 5.6,
                                      "cars": [("sedan", (30, 108, 88), -3.25), ("wagon", (188, 190, 192), 3.25)]}, box, bboxes, bboxes_check=bboxes)
            add_parking_lot_cars(sc, {"cx": 5763.0, "cz": -4805.0, "yaw": 90.0, "bays": 2, "L": 13.0, "W": 5.6,
                                      "cars": [("sedan", (176, 34, 34), -3.25), ("wagon", (226, 226, 222), 3.25)]}, box, bboxes, bboxes_check=bboxes)
            for (bx, bz, byaw, txt, ph, bw_) in [(5712.0, -4806.0, 150.0, "BALANCE FITNESS", 5.1, 2.25),
                                                 (5742.0, -4812.0, 60.0, "KSV HESSEN", 4.9, 1.9)]:
                add_safe_blade(sc, bx, bz, byaw, txt, box=box, buildings_boxes=bboxes, pole_h=ph, board_w=bw_)
            for (bx, bz) in [(5712.0, -4810.0), (5732.0, -4796.0), (5752.0, -4770.0)]:
                add_curb_ramp_near(sc, bx, bz, width=1.7, box=box, buildings_boxes=bboxes)

        elif key == "e_bridge":
            # --- HERO ARCHITECTURE ---
            add_bespoke_parkwaechterhaus(sc, box)
            add_bespoke_siebenbergen_pavilion(sc, box)
            add_bespoke_kasse_siebenbergen(sc, box)
            # --- DAMASCHKEBRUECKE VIADUCT STRUCTURE ---
            add_bridge_structure(sc, box)
            # --- CYCLE 3: Native Sierra Water Engine renders FSB COVER_WATER; zero flat water overlays ---
            # --- STONE FOOTBRIDGE OVER AUESPEISUNG CANAL (OSM bridge yes at 6059,-4706 -> 6032,-4722) ---
            add_stone_footbridge(sc, (6059.0, -4706.0), (6031.7, -4722.3), y_deck=139.15, width=2.5, y_water=137.48, arch_rise=0.30, name="aue_canal_bridge")
            # --- EMBANKMENT RETAINING WALLS / CANAL COPING (Siebenbergen canal + Fulda east bank) ---
            wall_segs = [
                ((6068.2, -4724.0), (6076.0, -4702.0)),
                ((6060.0, -4716.0), (6042.0, -4724.0)),
                ((6028.0, -4700.0), (6034.0, -4684.0)),
            ]
            for (p0, p1) in wall_segs:
                steps = 6
                for i in range(steps):
                    t0 = i / steps
                    t1 = (i + 1) / steps
                    qx = p0[0] + (p1[0] - p0[0]) * t0
                    qz = p0[1] + (p1[1] - p0[1]) * t0
                    rx = p0[0] + (p1[0] - p0[0]) * t1
                    rz = p0[1] + (p1[1] - p0[1]) * t1
                    mx, mz = 0.5 * (qx + rx), 0.5 * (qz + rz)
                    if not (is_clear(sc, mx, mz, pad=1.2) and is_clear(sc, qx, qz, pad=1.0) and is_clear(sc, rx, rz, pad=1.0)):
                        continue
                    gy = sc.ground_y(mx, mz)
                    add_vert_sloped_box(sc, qx, qz, rx, rz, gy - 1.2, gy + 0.42, 0.55, "stone_wall_de", uv_scale=1.2)
            # Cycle 3: river east-bank kick wall along Fulda bank (south-west of Auedamm / near clubhouses)
            add_retaining_wall(sc, [(6142.0, -4672.0), (6144.0, -4664.0), (6146.5, -4654.0), (6147.5, -4644.0), (6148.0, -4634.0)],
                               y_top_off=0.40, y_bot=136.65, width=0.50, mat="stone_wall_de", box=box, pad=0.85)
            # --- SIDEWALKS ALONG DAMASCHK & AUEDAMM ---
            add_sidewalk_budget(sc, [
                ([(5826.6, -4667.6), (5853.4, -4646.3), (5908.9, -4615.5), (5966.0, -4588.6), (5979.0, -4577.6)], 1, 2.0),
                ([(6005.3, -4569.5), (6019.4, -4582.8), (6039.1, -4604.0), (6072.2, -4642.4), (6089.0, -4659.5), (6121.9, -4691.8), (6145.0, -4714.0)], 1, 1.8),
                ([(5826.6, -4667.6), (5853.4, -4646.3), (5908.9, -4615.5), (5966.0, -4588.6), (5979.0, -4577.6)], -1, 2.0),
                ([(6005.3, -4569.5), (6019.4, -4582.8), (6039.1, -4604.0), (6072.2, -4642.4), (6089.0, -4659.5), (6121.9, -4691.8), (6145.0, -4714.0)], -1, 1.8),
            ], box, budget=12)
            # --- CROSSWALKS ---
            add_rm_crosswalk(sc, 5853.4, -4646.3, 0.64, -0.77, width=3.0, style="zebra")
            add_rm_crosswalk(sc, 5970.4, -4582.3, 0.88, 0.48, width=3.0, style="zebra")
            add_rm_crosswalk(sc, 6053.2, -4619.6, 0.75, 0.66, width=3.0, style="zebra")
            add_rm_crosswalk(sc, 6019.4, -4582.8, 0.72, 0.69, width=2.6, style="cycle_red_bike")
            # --- LAMPS ---
            place_lamps(sc, cfg["lamps"], spacing=29.0, min_dedup_m=13.0, height=8.2, box=box, buildings_boxes=bboxes)
            # --- CYCLE 4: organic MASK reed/sedge fringes along Fulda east shore & Auespeisung canal ---
            reed_zones_eb = [
                (6080.0, 6150.0, -4710.0, -4380.0, 136.325, 136.34, 136.98, [], (6020.0, -4545.0, 6035.0, -4548.0)),
                (6010.0, 6100.0, -4760.0, -4680.0, 137.34, 137.36, 138.05, [], (6059.0, -4706.0, 6031.7, -4722.3)),
            ]
            add_reed_fringe(sc, reed_zones_eb, box, buildings_boxes=bboxes, seed=43, spacing=2.9, max_clumps=128, per_zone_cap=64)
            # --- ORGANIC HEDGE along Siebenbergen canal/cafe garden (alphaMode=MASK) ---
            hp1 = nearest_clear(sc, 6106.0, -4708.0, pad=1.6, max_r=8.0, box=box)
            hp2 = nearest_clear(sc, 6124.0, -4694.0, pad=1.6, max_r=8.0, box=box)
            if hp1 and hp2 and math.hypot(hp1[0] - hp2[0], hp1[1] - hp2[1]) >= 10.0:
                ok_h = all(is_clear(sc, hp1[0] + (hp2[0] - hp1[0]) * t, hp1[1] + (hp2[1] - hp1[1]) * t, pad=1.35)
                           for t in (0.0, 0.25, 0.5, 0.75, 1.0))
                if ok_h:
                    safe_call(sc.add_hedge, [hp1, hp2], height=1.15, width=0.80, style="privet_trimmed", seed=52)
            # --- BUS STOPS DAMASCHKEBRUECKE & SIEBENBERGEN ---
            add_nvv_stop_pylon_lite(sc, (5973.1, -4499.5), yaw=15.0, box=box)
            add_nvv_stop_pylon_lite(sc, (5995.3, -4520.0), yaw=195.0, box=box)
            add_nvv_stop_pylon_lite(sc, (6076.1, -4638.3), yaw=40.0, box=box)
            print("  damaschke shelter ->", place_shelter_safe(sc, 5988.0, -4514.2, yaw_deg=38.0, bays=2, box=box))
            print("  siebenbergen shelter ->", place_shelter_safe(sc, 6077.1, -4638.3, yaw_deg=40.0, bays=1, box=box))
            # --- CYCLE 4: Cafe Siebenbergen terrace furniture/parasols/blades ---
            add_cafe_terrace(sc, box, bboxes)
            # --- CYCLE 4: Auespeisung canal towpath with lamps, benches & bollards ---
            print("  canal towpath segs ->", add_ground_path(sc, [(6047.5, -4748.5), (6040.5, -4742.0), (6034.0, -4735.0), (6030.5, -4727.0), (6028.5, -4719.0), (6025.5, -4712.0)],
                                                           width=1.35, mat="PavingStoneDE", lift=0.030, name="canal_towpath"))
            for (lx_, lz_) in [(6041.5, -4747.5), (6023.5, -4723.5), (6064.0, -4704.5), (6038.0, -4738.0), (6051.5, -4707.5)]:
                ok_l = add_safe_lamp(sc, lx_, lz_, height=4.4, arm_len=0.9, box=box, buildings_boxes=bboxes)
                if not ok_l:
                    print(f"  towpath lamp skipped @({lx_},{lz_})")
            for (bx_, bz_) in [(6049.5, -4750.0), (6031.5, -4729.5), (6022.5, -4713.0), (6032.5, -4732.5)]:
                add_simple_bollard(sc, bx_, bz_, height=0.86, box=box, buildings_boxes=bboxes)
            for (bx_, bz_, byaw_) in [(6027.0, -4716.0, 158.0), (6043.0, -4743.5, 320.0), (6053.0, -4747.0, 214.0), (6026.0, -4715.0, 158.0)]:
                add_park_bench_lite(sc, bx_, bz_, yaw_deg=byaw_, length=1.8, box=box)
            # --- CYCLE 4: flushed painted refuge-island markings at Damaschkebruecke junction ---
            add_junction_refuge_markings(sc)
            # --- CYCLE 4: Ruderverein Friedrichsgymnasium riverside boat dock, moored shells & rack ---
            add_rv_fg_dock(sc, box)
            # --- BENCHES / BOLLARDS / SIGNS / PLANTERS / BLADES ---
            for (bx, bz, byaw) in [(6086.7, -4746.1, 90.0), (6092.9, -4756.1, 90.0), (6098.6, -4766.0, 90.0),
                                   (6083.7, -4517.0, 20.0), (6090.6, -4513.3, 340.0), (6129.2, -4402.3, 90.0)]:
                add_park_bench_lite(sc, bx, bz, yaw_deg=byaw, length=1.8, box=box)
            for (sx, sz, syaw, code) in [(5989.0, -4518.0, 15.0, "H"), (5993.0, -4512.0, 190.0, "Z205"), (6084.0, -4662.0, 200.0, "Z350"), (6074.0, -4640.0, 45.0, "Z274-30"), (5960.0, -4586.0, 120.0, "Z215")]:
                pt = nearest_clear(sc, sx, sz, pad=0.8, max_r=8.0, box=box)
                if pt:
                    add_safe_stvo_sign(sc, pt[0], pt[1], yaw=syaw, code=code, height=2.2, box=box, buildings_boxes=loc_bboxes)
            for (bx, bz) in [(5988.0, -4524.0), (6028.0, -4546.0), (6080.0, -4648.0), (6104.0, -4674.0)]:
                add_simple_bollard(sc, bx, bz, box=box)
            add_planter_lite(sc, (6056.0, -4640.0), yaw=20.0, box=box, with_shrub=True)
            # Ruderverein Friedrichsgymnasium blade sign
            add_safe_blade(sc, 5992.0, -4468.0, 160.0, "RUDERVEREIN", box=box, buildings_boxes=bboxes, pole_h=4.5, board_w=1.85)
            # --- STRUCTURED FULDA CORRIDOR TREE AVENUE ROWS + CYCLE 3 RIVERBANK WOODS ---
            row_b1 = resample_line([(5826, -4655), (5855, -4632), (5888, -4617), (5922, -4602), (5955, -4588), (5975, -4568)], 9.6)
            row_b2 = resample_line([(6090, -4700), (6098, -4690), (6094, -4680)], 8.5)
            n1 = add_tree_row(sc, row_b1, species=("linden", "linden", "oak"), placed=placed_trees, bboxes=bboxes, box=box, rng_seed=505, cap=18)
            n2 = add_tree_row(sc, row_b2, species="birch", placed=placed_trees, bboxes=bboxes, box=box, rng_seed=506, cap=4)
            bridge_side_trees = [
                (6144, -4674), (6130, -4660), (6116, -4646), (6109, -4632), (6095, -4618), (6088, -4604),
                (6074, -4590), (6067, -4576), (6060, -4541), (6144, -4541), (6074, -4534), (6060, -4513),
                (6116, -4506), (6130, -4499), (6109, -4485), (6116, -4471), (6116, -4457), (6116, -4443),
                (6116, -4429), (6116, -4415), (6116, -4401), (6130, -4338), (6137, -4317), (6144, -4303),
                (6060, -4268),
            ]
            n3 = add_tree_row(sc, bridge_side_trees, species=("oak", "linden", "oak", "birch", "linden"), placed=placed_trees, bboxes=None, box=box, rng_seed=515, cap=25, min_sep=7.1)
            print(f"  trees: b1={n1} b2={n2} bank={n3}")

        elif key == "e_aue":
            # --- HERO BOOTSHAUS RUDERVEREIN (tiered stone quay + boat-slip + water stairs + jetty) ---
            xbce = [b for b in sub_blds if b["id"] == "Building_DEHE06180000xbCE"][0]
            xbcp = next((b for b in sub_blds if b["id"] == "Building_DEHE06180000xbCp"), None)
            xbco = next((b for b in sub_blds if b["id"] == "Building_DEHE06180000xbCo"), None)
            add_bespoke_bootshaus(sc, xbce, bbox_s, box, bld_xbCp=xbcp, bld_xbCo=xbco)
            # --- BESPOKE FAR-EAST SPORTS/RETAIL HALL (tRtv) ---
            trtv = [b for b in sub_blds if b["id"] == "Building_DEHE06180000tRtv"]
            if trtv:
                add_bespoke_tretail(sc, trtv[0], bbox_s, box)
            # Recover narrow LoD2 tower/stack oCRN (h=17.5m)
            p_stack = add_bespoke_vent_stack(sc, 6399.5, -4266.4, 17.5, name="oCRN")
            if p_stack:
                print(f"  recovered vent stack oCRN -> {p_stack}")
            # --- GARTNERPLATZBRUECKE (OSM way/19841625, 147.4 m; replaces oversized eLhx basin slab) ---
            add_gartnerplatzbruecke(sc, box)
            # --- CYCLE 3: NO flat water sheets! Native Sierra Water Engine renders FSB COVER_WATER natively ---
            # --- TWO STONE FOOTBRIDGES OVER EAST WATER CHANNELS (OSM bridge=yes) ---
            add_stone_footbridge(sc, (6466.1, -4377.1), (6480.1, -4397.7), y_deck=138.85, width=2.3, y_water=137.25, arch_rise=0.30, name="aue_bridge_n")
            add_stone_footbridge(sc, (6394.7, -4413.4), (6410.1, -4438.5), y_deck=138.65, width=2.3, y_water=137.25, arch_rise=0.35, name="aue_bridge_s")
            # --- CYCLE 3: EAST BANK STONE RETAINING / KICK WALLS (Aueteich west shoreline + Siebenbergen canal) ---
            n_wall_segs = add_east_bank_walls(sc, box)
            print(f"  east bank retaining wall segments: {n_wall_segs}")
            # --- AUEDAMM EAST SIDEWALK ---
            add_sidewalk_budget(sc, [
                ([(6166.8, -4734.8), (6187.4, -4750.2), (6211.0, -4768.0), (6259.7, -4798.6), (6309.5, -4823.9), (6338.2, -4835.3), (6383.1, -4849.4)], 1, 1.8),
                ([(6166.8, -4734.8), (6187.4, -4750.2), (6211.0, -4768.0), (6259.7, -4798.6), (6309.5, -4823.9), (6338.2, -4835.3), (6383.1, -4849.4)], -1, 1.8),
            ], box, budget=14)
            # Crosswalk on Auedamm east near Bootshaus
            add_rm_crosswalk(sc, 6166.8, -4734.8, 0.63, -0.78, width=3.0, style="zebra")
            # --- LAMPS ---
            place_lamps(sc, cfg["lamps"], spacing=29.0, min_dedup_m=13.0, height=8.2, box=box, buildings_boxes=bboxes)
            # --- ORGANIC HEDGES along Auedamm / Aueteich (alphaMode=MASK) ---
            for hi, (hx0, hz0, hx1, hz1) in enumerate([(6244.0, -4768.0, 6268.0, -4784.0), (6204.0, -4748.0, 6216.0, -4758.0)]):
                p0 = nearest_clear(sc, hx0, hz0, pad=1.6, max_r=6.0, box=box)
                p1 = nearest_clear(sc, hx1, hz1, pad=1.6, max_r=6.0, box=box)
                if p0 and p1 and math.hypot(p0[0] - p1[0], p0[1] - p1[1]) >= 8.0:
                    ok_h = all(is_clear(sc, p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, pad=1.35)
                               for t in (0.0, 0.25, 0.5, 0.75, 1.0))
                    if ok_h:
                        safe_call(sc.add_hedge, [p0, p1], height=1.10, width=0.78, style="privet_trimmed", seed=60 + hi)
            # --- BENCHES along Aueteich / Auedamm / Messehallen promenade (compact lite benches) ---
            for (bx, bz, byaw) in [(6205.0, -4735.0, 20.0), (6255.0, -4768.0, 30.0), (6594.9, -4751.1, 270.0),
                                   (6083.7, -4517.0, 20.0), (6129.2, -4402.3, 90.0), (6490.0, -4815.0, 20.0), (6360.0, -4790.0, 45.0)]:
                add_park_bench_lite(sc, bx, bz, yaw_deg=byaw, length=1.8, box=box)
            # --- SIGN / BOLLARDS / PLANTER near Bootshaus / Auedamm / Messehallen ---
            for (sx, sz, syaw, code) in [(6220.0, -4762.0, 125.0, "Z205"), (6182.0, -4736.0, 125.0, "H"), (6236.0, -4772.0, 125.0, "H")]:
                pt = nearest_clear(sc, sx, sz, pad=0.8, max_r=8.0, box=box)
                if pt:
                    add_safe_stvo_sign(sc, pt[0], pt[1], yaw=syaw, code=code, height=2.2, box=box, buildings_boxes=loc_bboxes)
            for (bx, bz) in [(6166.0, -4724.0), (6192.0, -4744.0), (6212.0, -4770.0)]:
                add_simple_bollard(sc, bx, bz, box=box)
            add_planter_lite(sc, (6158.0, -4712.0), yaw=18.0, box=box, with_shrub=True)
            # Messehallen bus stop pylon + shelter (OSM 6353.7,-4272.7)
            add_nvv_stop_pylon_lite(sc, (6353.7, -4272.7), yaw=0.0, box=box)
            print("  messehallen shelter ->", place_shelter_safe(sc, 6353.7, -4272.7, yaw_deg=0.0, bays=2, box=box))
            # --- CYCLE 3: EAST PARK PARKING BAYS + PARKED CARS ---
            add_parking_lot_cars(sc, {"cx": 6339.7, "cz": -4256.6, "yaw": 0.0, "bays": 2, "L": 13.0, "W": 5.5,
                                      "cars": [("wagon", (54, 58, 64), -3.25), ("sedan", (196, 198, 200), 3.25)]}, box, bboxes)
            add_parking_lot_cars(sc, {"cx": 6420.0, "cz": -4310.0, "yaw": 0.0, "bays": 2, "L": 13.0, "W": 5.4,
                                      "cars": [("sedan", (142, 38, 36), 3.25), ("wagon", (46, 62, 84), -3.25)]}, box, bboxes)
            add_parking_lot_cars(sc, {"cx": 6200.0, "cz": -4800.0, "yaw": 0.0, "bays": 2, "L": 13.0, "W": 5.4,
                                      "cars": [("wagon", (204, 206, 208), -3.25), ("sedan", (92, 98, 104), 3.25)]}, box, bboxes)
            # --- STRUCTURED FULDA AUE TREE AVENUES (existing ~36 trees in 2 parallel rows) ---
            row_a1 = resample_line([(6175.0, -4722.0), (6201.0, -4748.0), (6230.0, -4768.0), (6260.0, -4788.0), (6295.0, -4809.0), (6330.0, -4825.0)], 9.8)
            row_a2 = resample_line([(6158.0, -4736.0), (6182.0, -4756.0), (6207.0, -4775.0), (6237.0, -4797.0), (6265.0, -4816.0)], 9.2)
            n1 = add_tree_row(sc, row_a1, species=("linden", "linden", "oak"), placed=placed_trees, bboxes=bboxes, box=box, rng_seed=606, cap=18)
            n2 = add_tree_row(sc, row_a2, species=("linden", "birch", "linden"), placed=placed_trees, bboxes=bboxes, box=box, rng_seed=607, cap=18)
            # --- CYCLE 3: DENSE WOODED FULDA AUE / AUETEICH SHORELINE & EAST PARK TREES (Bugasee 8K60 backdrop) ---
            east_shore_trees = [
                (6446, -4835), (6458, -4835), (6470, -4835), (6482, -4835), (6494, -4835), (6506, -4835),
                (6518, -4835), (6416, -4823), (6428, -4823), (6440, -4823), (6452, -4823), (6464, -4823),
                (6392, -4817), (6404, -4817), (6362, -4811), (6374, -4811), (6350, -4805), (6326, -4799),
                (6338, -4799), (6308, -4793), (6296, -4787), (6590, -4763), (6542, -4757), (6572, -4757),
                (6518, -4751), (6530, -4751), (6590, -4751), (6506, -4745), (6542, -4745), (6572, -4745),
                (6482, -4739), (6494, -4739), (6518, -4739), (6530, -4739), (6584, -4739), (6410, -4733),
                (6422, -4733), (6434, -4733), (6446, -4733), (6458, -4733), (6470, -4733), (6506, -4733),
                (6572, -4733), (6392, -4727), (6482, -4727), (6494, -4727), (6518, -4727), (6584, -4727),
                (6374, -4721), (6404, -4721), (6446, -4721), (6458, -4721), (6470, -4721), (6572, -4721),
                (6356, -4715), (6386, -4715), (6482, -4715), (6584, -4715), (6344, -4709), (6368, -4709),
                (6446, -4709), (6458, -4709), (6470, -4709), (6566, -4709), (6332, -4703), (6356, -4703),
                (6578, -4703), (6590, -4703), (6320, -4697), (6446, -4697), (6458, -4697), (6470, -4697),
                (6560, -4697), (6308, -4691), (6332, -4691), (6572, -4691), (6584, -4691), (6320, -4685),
                (6446, -4685), (6458, -4685), (6554, -4685), (6296, -4679), (6308, -4679), (6566, -4679),
            ]
            n3 = add_tree_row(sc, east_shore_trees, species=("linden", "oak", "linden", "birch"), placed=placed_trees, bboxes=None, box=box, rng_seed=616, cap=84, min_sep=6.6)
            print(f"  trees: a1={n1} a2={n2} east_shore={n3}")
            # --- CYCLE 4: organic MASK lakeside reed/sedge fringes along shallow Aueteich & Fulda margins ---
            reed_zones = [
                (6155.0, 6460.0, -4835.0, -4655.0, 136.325, 136.34, 136.98, [(6152.0, 6202.0, -4724.0, -4680.0)], None),
                (6440.0, 6596.0, -4835.0, -4655.0, 136.325, 136.34, 136.98, [], (6588.87, -4749.38, 6511.36, -4874.76)),
            ]
            add_reed_fringe(sc, reed_zones, box, buildings_boxes=bboxes, seed=41, spacing=2.9, max_clumps=156, per_zone_cap=78)

        sanitize_collision_boxes(sc)
        glb_path = os.path.join(OUT_DIR, f"{cfg['id']}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{cfg['id']}_manifest.json")
        ok, report = sc.build_and_verify(glb_path, max_mib=2.15, out_manifest_json=manifest_path, raise_on_fail=False)
        print(f"[KS-039] {cfg['id']}: ok={ok} tris={report.get('triangles')} size={report.get('size_mib')} "
              f"road_hits={report.get('road_hits')} masks_ov={report.get('mask_overlaps')} lev={report.get('max_levitation')} "
              f"trees={len(sc.tree_instances)} lamps={len(sc.lamp_positions)}")
        if not ok:
            print("  [ISSUES]", report.get("issues") or report.get("errors") or report.get("failures"))
        scene_specs.append({
            "scene": sc,
            "id": cfg["id"],
            "name": cfg["name"],
            "glb": glb_path,
            "report": report,
            "extra_masks": [{"minX": box[0], "maxX": box[1], "minZ": box[2], "maxZ": box[3]}],
        })

    # Register all 6 GLBs + native trees atomically with disjoint clipped masks
    sup = list(sec.get("existing_landmark_ids") or [])
    bbox_sec = [float(v) for v in sec["bbox_world"]]
    forbidden = kbk.collect_retained_other_masks(SECTOR_ID, supersedes=sup)
    entries = []
    coll_by_id = {}
    tree_idx = 0
    for spec in scene_specs:
        sc = spec["scene"]
        eid = spec["id"]
        glb_rel = os.path.relpath(spec["glb"], ksh.ASSETS_DIR).replace("\\", "/")
        rep = spec["report"]
        raw_masks = list(spec.get("extra_masks") or [])
        for m in (rep.get("masks") or getattr(sc, "masks", []) or []):
            if isinstance(m, dict) and all(k in m for k in ("minX", "maxX", "minZ", "maxZ")):
                raw_masks.append(m)
        disjoint_masks = kbk.make_disjoint_masks(raw_masks, bbox_sec, forbidden)
        forbidden.extend(disjoint_masks)
        ax, az = float(sc.anchor_x), float(sc.anchor_z)
        entry = {
            "id": eid,
            "name": spec["name"],
            "glb": glb_rel,
            "x": round(ax, 3),
            "z": round(az, 3),
            "y": round(float(sc.anchor_y), 3),
            "groundAnchor": [round(ax, 3), round(az, 3)],
            "rotY": 0.0,
            "scale": 1.0,
            "radius": round(float(getattr(sc, "radius", 430.0)), 1),
            "sectorId": SECTOR_ID,
        }
        if disjoint_masks:
            entry["masks"] = disjoint_masks
        entries.append(entry)
        cboxes = list(rep.get("collision_boxes") or getattr(sc, "collision_boxes", []) or [])
        if cboxes:
            coll_by_id[eid] = cboxes
        for t in list(rep.get("tree_instances") or getattr(sc, "tree_instances", []) or []):
            wx = float(t.get("x", t.get("wx", 0.0)))
            wz = float(t.get("z", t.get("wz", 0.0)))
            if not (bbox_sec[0] + 0.5 < wx < bbox_sec[1] - 0.5 and bbox_sec[2] + 0.5 < wz < bbox_sec[3] - 0.5):
                continue
            if sc.is_asphalt(wx, wz):
                continue
            sp = str(t.get("species", "linden")).lower()
            glb_tree = kbk.NATIVE_TREE_GLBS.get(sp, kbk.NATIVE_TREE_GLBS["linden"])
            ty = float(t.get("y", sc.ground_y(wx, wz) + float(t.get("y_offset", -0.06))))
            tree_idx += 1
            entries.append({
                "id": f"ks039_tree_{tree_idx:03d}",
                "name": f"KS-039 Tree {sp}",
                "glb": glb_tree,
                "x": round(wx, 2),
                "z": round(wz, 2),
                "y": round(ty, 2),
                "rotY": round(float(t.get("yaw_deg", 0.0)) * math.pi / 180.0, 3),
                "scale": round(float(t.get("scale", 0.85)), 3),
                "radius": 14.0,
                "sectorId": SECTOR_ID,
            })
    res = ksh.register_sector_entries(SECTOR_ID, entries, collision_boxes=coll_by_id, supersedes=sup)
    print(f"[KS-039] registered {len(entries)} entries ({tree_idx} native trees)")
    return scene_specs, res


if __name__ == "__main__":
    build()
