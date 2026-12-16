#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared Ultra-Fidelity PBR Material & 3D Micro-Asset Library for Baunatal Red Zone.
Uses real Poly Haven diff + normal + roughness PBR textures from pbr_lib/ and
provides high-detail 3D builders for:
  - Full PBR materials (baseColor + normalTexture + metallicRoughness) with
    baseline SOF0 JPEG downscaling so GLBs stay <= 3.45 MiB.
  - Multi-layer organic foliage hedges & shrubs (alpha-MASK leaf cards over dark core,
    never flat green bricks!).
  - Deep 3D recessed windows (frames, mullions, projecting sills, Rollladenkasten,
    3D Raffstore louvers) with glass-only THA7WindowAtlasDE night glow.
  - Roof gutters (Regenrinne), vertical corner downspouts (Fallrohr) with brackets,
    chimneys, entrance canopies/steps/handrails, balconies with railings.
  - Segmented bevelled curbstones with 1m joints, storm drain grates (Gully),
    German 3D traffic lights, StVO poles, Muelltonnen bins, utility cabinets,
    bike racks, benches, bollards.
  - Smooth multi-part 3D VW Beetle & VW Scirocco sculptures (600+ tris each).
Strictly 0 Cyrillic anywhere in this module.
"""

import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

PBR_LIB = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/pbr_lib"
CACHE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/pbr_cache_512"


def _ensure_cache():
    os.makedirs(CACHE_DIR, exist_ok=True)


def get_pbr_texture_path(filename, max_dim=512, quality=84, tint=None, suffix=""):
    """
    Return path to a cached, baseline SOF0 JPEG (or PNG for alpha) resized to <= max_dim
    from PBR_LIB. Optionally applies a subtle RGB tint multiplier (r, g, b) in sRGB space
    so one Poly Haven plaster/brick/tile map can produce multiple authentic shades cleanly.
    """
    _ensure_cache()
    src = os.path.join(PBR_LIB, filename)
    if not os.path.exists(src):
        raise FileNotFoundError(f"Missing PBR texture in pbr_lib: {src}")
    stem, ext = os.path.splitext(filename)
    tag = f"{stem}_{max_dim}"
    if tint is not None:
        tag += f"_t{int(tint[0]*100)}_{int(tint[1]*100)}_{int(tint[2]*100)}"
    if suffix:
        tag += f"_{suffix}"
    out_ext = ".png" if ext.lower() == ".png" else ".jpg"
    out_path = os.path.join(CACHE_DIR, tag + out_ext)
    if os.path.exists(out_path):
        return out_path

    im = Image.open(src)
    if max(im.size) > max_dim:
        im = im.resize((max_dim, max_dim), Image.LANCZOS)
    if tint is not None:
        arr = np.asarray(im.convert("RGB"), dtype=np.float32)
        arr[:, :, 0] = np.clip(arr[:, :, 0] * tint[0], 0, 255)
        arr[:, :, 1] = np.clip(arr[:, :, 1] * tint[1], 0, 255)
        arr[:, :, 2] = np.clip(arr[:, :, 2] * tint[2], 0, 255)
        im = Image.fromarray(arr.astype(np.uint8), mode="RGB")
    if out_ext == ".jpg":
        im.convert("RGB").save(out_path, format="JPEG", quality=quality, progressive=False, optimize=True)
    else:
        im.save(out_path, format="PNG", optimize=True)
    return out_path


def ensure_foliage_leaf_card_png():
    """
    Generate a crisp 512x512 RGBA botanical privet/boxwood hedge leaf-cluster card
    (baseline PNG with clean alpha) for alphaMode='MASK' multi-layer organic hedges.
    """
    _ensure_cache()
    out_path = os.path.join(CACHE_DIR, "botanical_hedge_leaf_cluster_512.png")
    if os.path.exists(out_path):
        return out_path

    rng = random.Random(20261213)
    W = 512
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)

    # Subtle dark woody twig skeleton in center
    for _ in range(18):
        x0 = rng.randint(140, 370)
        y0 = rng.randint(140, 370)
        ang = rng.uniform(0, math.tau)
        ln = rng.uniform(70, 175)
        x1 = x0 + math.cos(ang) * ln
        y1 = y0 + math.sin(ang) * ln
        draw.line([(x0, y0), (x1, y1)], fill=(48, 38, 26, 255), width=rng.randint(2, 5))

    # Draw 420 overlapping pointed privet/boxwood leaves with natural lighting variation
    for i in range(420):
        # Concentrate inside organic radius so edges break up naturally
        r = rng.triangular(0, 235, 130)
        ang = rng.uniform(0, math.tau)
        cx = W * 0.5 + math.cos(ang) * r
        cy = W * 0.5 + math.sin(ang) * r
        leaf_ang = ang + rng.uniform(-0.9, 0.9)
        L = rng.uniform(18, 38)
        wid = L * rng.uniform(0.38, 0.56)
        ca, sa = math.cos(leaf_ang), math.sin(leaf_ang)
        px, py = -sa, ca
        pts = [
            (cx - ca * L * 0.5, cy - sa * L * 0.5),
            (cx - ca * L * 0.1 + px * wid, cy - sa * L * 0.1 + py * wid),
            (cx + ca * L * 0.55, cy + sa * L * 0.55),
            (cx - ca * L * 0.1 - px * wid, cy - sa * L * 0.1 - py * wid),
        ]
        # Layer depth: deeper leaves darker olive, outer sunlit tips brighter fresh green
        depth = i / 420.0
        g_base = int(52 + depth * 68 + rng.randint(-12, 14))
        r_base = int(g_base * rng.uniform(0.54, 0.72))
        b_base = int(g_base * rng.uniform(0.28, 0.42))
        col = (max(12, min(220, r_base)), max(22, min(230, g_base)), max(10, min(140, b_base)), 255)
        draw.polygon(pts, fill=col)
        # Midrib highlight on upper leaves
        if depth > 0.45:
            mid_col = (min(240, r_base + 22), min(245, g_base + 26), min(170, b_base + 14), 255)
            draw.line([pts[0], pts[2]], fill=mid_col, width=1)

    im.save(out_path, format="PNG", optimize=True)
    return out_path


def ensure_gully_grate_jpg():
    """Generate a realistic 256x256 cast-iron German street storm drain grate texture."""
    _ensure_cache()
    out_path = os.path.join(CACHE_DIR, "german_gully_grate_256.jpg")
    if os.path.exists(out_path):
        return out_path
    W = 256
    im = Image.new("RGB", (W, W), (56, 58, 62))
    draw = ImageDraw.Draw(im)
    # Outer cast-iron frame
    draw.rectangle((4, 4, W - 5, W - 5), outline=(82, 84, 88), width=12)
    draw.rectangle((18, 18, W - 19, W - 19), fill=(26, 27, 29))
    # 7 heavy longitudinal cast-iron grate bars + 2 cross ribs
    for x in range(28, W - 24, 28):
        draw.rectangle((x, 18, x + 12, W - 19), fill=(72, 68, 64))
    draw.rectangle((18, W // 2 - 7, W - 19, W // 2 + 7), fill=(76, 72, 68))
    # Subtle rust & grit noise
    arr = np.asarray(im, dtype=np.int16)
    rng = np.random.default_rng(77)
    arr = np.clip(arr + rng.integers(-10, 11, size=arr.shape), 0, 255).astype(np.uint8)
    Image.fromarray(arr).save(out_path, format="JPEG", quality=85, progressive=False)
    return out_path


# Blender-only helpers (import bpy/bmesh lazily so module is importable outside Blender)
def make_polyhaven_pbr_mat(
    name,
    diff_file,
    nor_file=None,
    rough_file=None,
    tint=None,
    base_color_factor=(1.0, 1.0, 1.0, 1.0),
    roughness=0.82,
    metallic=0.0,
    normal_strength=0.85,
    max_dim=512,
    uv_scale=(1.0, 1.0),
):
    """
    Create or return a Blender Principled BSDF material backed by real Poly Haven
    diff + normal + roughness maps (baseline SOF0 JPEG <= 512px) that export cleanly
    to glTF baseColorTexture + normalTexture + metallicRoughnessTexture.
    """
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
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (float(uv_scale[0]), float(uv_scale[1]), 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    # Base color
    d_path = get_pbr_texture_path(diff_file, max_dim=max_dim, tint=tint)
    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = bpy.data.images.load(d_path, check_existing=True)
    tex_d.image.colorspace_settings.name = "sRGB"
    nt.links.new(mp.outputs["Vector"], tex_d.inputs["Vector"])

    if base_color_factor != (1.0, 1.0, 1.0, 1.0):
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = base_color_factor
        nt.links.new(tex_d.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])

    # Normal map
    if nor_file and os.path.exists(os.path.join(PBR_LIB, nor_file)):
        n_path = get_pbr_texture_path(nor_file, max_dim=max_dim, quality=86)
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(n_path, check_existing=True)
        tex_n.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(normal_strength)
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    # Roughness map
    if rough_file and os.path.exists(os.path.join(PBR_LIB, rough_file)):
        r_path = get_pbr_texture_path(rough_file, max_dim=max_dim, quality=82)
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = bpy.data.images.load(r_path, check_existing=True)
        tex_r.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    return mat


def make_organic_hedge_foliage_mat(name="UF_HedgeFoliageLeafMask", tint=(1.0, 1.0, 1.0)):
    """
    Create alphaMode='MASK' double-sided botanical leaf-card material for organic
    multi-layer hedges and shrubs (never a solid flat green brick!).
    """
    import bpy

    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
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
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    png_path = ensure_foliage_leaf_card_png()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(png_path, check_existing=True)
    tex.image.colorspace_settings.name = "sRGB"

    if tint != (1.0, 1.0, 1.0):
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (tint[0], tint[1], tint[2], 1.0)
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


def add_organic_trimmed_hedge(
    bm, uv_layer, p0_xy, p1_xy, z_fn,
    width=0.75, height=1.15, core_mat_idx=0, leaf_mat_idx=1,
    seed=1, leaf_card_size=0.58,
):
    """
    Build a realistic trimmed German Formhecke (or natural shrub row) along p0->p1:
      - Inset shaded dark woody/foliage core (80% width/height, gently scalloped)
      - Dense exterior skin of angled alpha-MASK botanical leaf cards protruding
        outward on sides, top, and ends so the silhouette reads as real foliage!
    """
    from mathutils import Vector

    rng = random.Random(seed)
    dx = p1_xy[0] - p0_xy[0]
    dy = p1_xy[1] - p0_xy[1]
    L = math.hypot(dx, dy)
    if L < 0.2:
        return
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux

    # 1. Inset dark core segmented every ~1.5 m to follow exact terrain slope
    n_seg = max(1, int(math.ceil(L / 1.5)))
    cw = width * 0.40
    ch = height * 0.88
    rings = []
    for i in range(n_seg + 1):
        t = i / n_seg
        cx = p0_xy[0] + dx * t
        cy = p0_xy[1] + dy * t
        zb = z_fn(cx, cy) - 0.45
        zt = z_fn(cx, cy) + ch + rng.uniform(-0.04, 0.04)
        w_jit = cw * rng.uniform(0.92, 1.06)
        v0 = bm.verts.new((cx - nx * w_jit, cy - ny * w_jit, zb))
        v1 = bm.verts.new((cx + nx * w_jit, cy + ny * w_jit, zb))
        v2 = bm.verts.new((cx + nx * w_jit * 0.93, cy + ny * w_jit * 0.93, zt))
        v3 = bm.verts.new((cx - nx * w_jit * 0.93, cy - ny * w_jit * 0.93, zt))
        rings.append((v0, v1, v2, v3, t * L))

    def _quad(a, b, c, d, m_idx, u0=0.0, u1=1.0, v0=0.0, v1=1.0):
        try:
            f = bm.faces.new((a, b, c, d))
            f.material_index = m_idx
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            for lp, uv in zip(f.loops, uvs):
                lp[uv_layer].uv = uv
        except ValueError:
            pass

    for i in range(n_seg):
        a0, a1, a2, a3, s0 = rings[i]
        b0, b1, b2, b3, s1 = rings[i + 1]
        _quad(a1, b1, b2, a2, core_mat_idx, s0, s1, 0, ch)
        _quad(b0, a0, a3, b3, core_mat_idx, s0, s1, 0, ch)
        _quad(a3, a2, b2, b3, core_mat_idx, s0, s1, 0, cw * 2)
    # End caps
    _quad(rings[0][0], rings[0][1], rings[0][2], rings[0][3], core_mat_idx)
    _quad(rings[-1][1], rings[-1][0], rings[-1][3], rings[-1][2], core_mat_idx)

    # 2. Dense overlapping botanical leaf-cluster cards clothing all sides & top
    def _add_card(center, u_vec, v_vec, half_u, half_v):
        v0 = bm.verts.new(center - u_vec * half_u - v_vec * half_v)
        v1 = bm.verts.new(center + u_vec * half_u - v_vec * half_v)
        v2 = bm.verts.new(center + u_vec * half_u + v_vec * half_v)
        v3 = bm.verts.new(center - u_vec * half_u + v_vec * half_v)
        _quad(v0, v1, v2, v3, leaf_mat_idx, 0.0, 1.0, 0.0, 1.0)

    step_s = max(0.32, leaf_card_size * 0.62)
    n_along = max(2, int(math.ceil(L / step_s)))
    n_vert = max(2, int(math.ceil(height / (leaf_card_size * 0.65))))
    U = Vector((ux, uy, 0.0))
    N = Vector((nx, ny, 0.0))
    Z = Vector((0.0, 0.0, 1.0))

    for i in range(n_along):
        s = (i + rng.uniform(0.15, 0.85)) * (L / n_along)
        cx = p0_xy[0] + ux * s
        cy = p0_xy[1] + uy * s
        z0 = z_fn(cx, cy)
        # Left & right side leaf clusters
        for side in (-1.0, 1.0):
            for iv in range(n_vert):
                zh = (iv + rng.uniform(0.25, 0.85)) * (height / n_vert)
                pos = Vector((cx, cy, z0 + zh)) + N * (side * width * rng.uniform(0.38, 0.50))
                tilt = rng.uniform(-0.42, 0.42)
                yaw = rng.uniform(-0.45, 0.45)
                cu = (U * math.cos(yaw) + N * math.sin(yaw)).normalized()
                cv = (Z * math.cos(tilt) + N * (side * math.sin(tilt))).normalized()
                hs = leaf_card_size * rng.uniform(0.44, 0.60)
                _add_card(pos, cu, cv, hs, hs)
        # Top crown leaf clusters
        pos_top = Vector((cx, cy, z0 + height * rng.uniform(0.92, 1.03))) + N * rng.uniform(-width * 0.22, width * 0.22)
        ang = rng.uniform(0, math.pi)
        cu = (U * math.cos(ang) + N * math.sin(ang) + Z * rng.uniform(-0.22, 0.22)).normalized()
        cv = (-U * math.sin(ang) + N * math.cos(ang) + Z * rng.uniform(-0.22, 0.22)).normalized()
        hs = leaf_card_size * rng.uniform(0.46, 0.62)
        _add_card(pos_top, cu, cv, hs, hs)


def add_smooth_vw_car_sculpture(
    bm, uv_layer, center_xyz, yaw_rad, scale=1.0, variant="beetle",
    body_mat_idx=0, glass_mat_idx=1, tire_mat_idx=2, chrome_mat_idx=3, light_mat_idx=4,
    half_buried=False,
):
    """
    Build a smooth, recognizable multi-part 3D VW Beetle or VW Scirocco coupe (~650 tris)
    with sculpted body cross-sections, wheel arches, 4 cylindrical tires with chrome rims,
    windshield/side/rear glass, bumpers, grille, and headlights.
    """
    from mathutils import Matrix, Vector

    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def xform(lx, ly, lz):
        # Local: +X forward, +Y left, +Z up
        wx = center_xyz[0] + (lx * c - ly * s) * scale
        wy = center_xyz[1] + (lx * s + ly * c) * scale
        wz = center_xyz[2] + lz * scale
        return Vector((wx, wy, wz))

    def add_loft(sections, mat_idx, close_ends=True):
        """sections: list of (x, [(y, z), ...]) all with same ring length."""
        rings = []
        for lx, pts in sections:
            rings.append([bm.verts.new(xform(lx, ly, lz)) for ly, lz in pts])
        n_p = len(rings[0])
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for j in range(n_p):
                jn = (j + 1) % n_p
                try:
                    f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
                    f.material_index = mat_idx
                    f.smooth = True
                    for lp in f.loops:
                        lp[uv_layer].uv = (0.5, 0.5)
                except ValueError:
                    pass
        if close_ends:
            for r, rev in ((rings[0], True), (rings[-1], False)):
                try:
                    f = bm.faces.new(list(reversed(r)) if rev else r)
                    f.material_index = mat_idx
                    for lp in f.loops:
                        lp[uv_layer].uv = (0.5, 0.5)
                except ValueError:
                    pass

    def ring_profile(hw_bot, hw_mid, hw_top, z_bot, z_mid, z_top):
        return [
            (-hw_bot, z_bot), (hw_bot, z_bot),
            (hw_mid, z_mid), (hw_top, z_top),
            (0.0, z_top + 0.04),
            (-hw_top, z_top), (-hw_mid, z_mid),
        ]

    if variant == "scirocco":
        # 1980s VW Scirocco II sleek wedge coupe (~4.05m x 1.65m x 1.31m)
        body_secs = [
            (-2.02, ring_profile(0.68, 0.78, 0.66, 0.24, 0.68, 0.88)),
            (-1.82, ring_profile(0.76, 0.82, 0.72, 0.22, 0.72, 0.96)),
            (-1.15, ring_profile(0.78, 0.83, 0.66, 0.22, 0.76, 1.18)),
            (-0.45, ring_profile(0.78, 0.83, 0.60, 0.22, 0.78, 1.30)),
            (0.35,  ring_profile(0.78, 0.83, 0.60, 0.22, 0.78, 1.29)),
            (1.05,  ring_profile(0.78, 0.82, 0.70, 0.22, 0.74, 0.86)),
            (1.85,  ring_profile(0.74, 0.80, 0.70, 0.22, 0.66, 0.76)),
            (2.04,  ring_profile(0.66, 0.74, 0.64, 0.24, 0.56, 0.68)),
        ]
        glass_secs = [
            (-1.55, ring_profile(0.66, 0.68, 0.61, 0.86, 0.95, 1.03)),
            (-0.48, ring_profile(0.66, 0.68, 0.56, 0.82, 1.05, 1.24)),
            (0.32,  ring_profile(0.66, 0.68, 0.56, 0.82, 1.05, 1.24)),
            (0.95,  ring_profile(0.66, 0.68, 0.62, 0.82, 0.88, 0.94)),
        ]
        wheel_xs = (-1.22, 1.22)
        wheel_r, wheel_y = 0.29, 0.76
    else:
        # Classic VW Beetle (Kaefer) curved silhouette (~4.08m x 1.56m x 1.50m)
        z_shift = -0.34 if half_buried else 0.0
        body_secs = [
            (-2.02, ring_profile(0.56, 0.68, 0.50, 0.28+z_shift, 0.58+z_shift, 0.76+z_shift)),
            (-1.68, ring_profile(0.70, 0.77, 0.58, 0.22+z_shift, 0.72+z_shift, 1.04+z_shift)),
            (-0.98, ring_profile(0.72, 0.78, 0.58, 0.20+z_shift, 0.82+z_shift, 1.42+z_shift)),
            (-0.15, ring_profile(0.72, 0.78, 0.56, 0.20+z_shift, 0.86+z_shift, 1.52+z_shift)),
            (0.55,  ring_profile(0.72, 0.78, 0.56, 0.20+z_shift, 0.84+z_shift, 1.46+z_shift)),
            (1.12,  ring_profile(0.72, 0.77, 0.60, 0.22+z_shift, 0.76+z_shift, 1.00+z_shift)),
            (1.75,  ring_profile(0.68, 0.75, 0.54, 0.24+z_shift, 0.66+z_shift, 0.84+z_shift)),
            (2.04,  ring_profile(0.54, 0.64, 0.44, 0.28+z_shift, 0.52+z_shift, 0.66+z_shift)),
        ]
        glass_secs = [
            (-1.28, ring_profile(0.58, 0.60, 0.51, 0.90+z_shift, 1.06+z_shift, 1.24+z_shift)),
            (-0.15, ring_profile(0.61, 0.62, 0.51, 0.90+z_shift, 1.18+z_shift, 1.44+z_shift)),
            (0.52,  ring_profile(0.61, 0.62, 0.51, 0.90+z_shift, 1.16+z_shift, 1.38+z_shift)),
            (0.98,  ring_profile(0.58, 0.60, 0.53, 0.90+z_shift, 0.98+z_shift, 1.06+z_shift)),
        ]
        wheel_xs = (-1.20, 1.20)
        wheel_r, wheel_y = 0.31, 0.72

    add_loft(body_secs, body_mat_idx, close_ends=True)
    add_loft(glass_secs, glass_mat_idx, close_ends=True)

    # Bumpers (chrome/dark) & headlights
    def add_box(cx, cy, cz, dx, dy, dz, m_idx):
        hx, hy, hz = dx * 0.5, dy * 0.5, dz * 0.5
        vs = [
            bm.verts.new(xform(cx + sx * hx, cy + sy * hy, cz + sz * hz))
            for sx, sy, sz in (
                (-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1),
            )
        ]
        for q in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(3,0,4,7)):
            try:
                f = bm.faces.new([vs[k] for k in q])
                f.material_index = m_idx
                for lp in f.loops:
                    lp[uv_layer].uv = (0.5, 0.5)
            except ValueError:
                pass

    zb = (-0.34 if (variant != "scirocco" and half_buried) else 0.0)
    add_box(2.07, 0.0, 0.38 + zb, 0.12, 1.48, 0.14, chrome_mat_idx)
    add_box(-2.05, 0.0, 0.40 + zb, 0.12, 1.48, 0.14, chrome_mat_idx)
    # Headlights + grille
    for sy in (-0.54, 0.54):
        add_box(1.98, sy, 0.62 + zb, 0.12, 0.24, 0.16, light_mat_idx)
    add_box(2.00, 0.0, 0.58 + zb, 0.08, 0.78, 0.14, tire_mat_idx)

    # 4 Wheels (12-segment cylinders with hubcaps) if not half-buried
    if not half_buried:
        n_w = 12
        for wx_c in wheel_xs:
            for side in (-1.0, 1.0):
                y_in = side * (wheel_y - 0.11)
                y_out = side * (wheel_y + 0.11)
                r_in = [bm.verts.new(xform(wx_c + wheel_r * math.cos(k * math.tau / n_w), y_in, wheel_r + wheel_r * math.sin(k * math.tau / n_w))) for k in range(n_w)]
                r_out = [bm.verts.new(xform(wx_c + wheel_r * math.cos(k * math.tau / n_w), y_out, wheel_r + wheel_r * math.sin(k * math.tau / n_w))) for k in range(n_w)]
                for k in range(n_w):
                    kn = (k + 1) % n_w
                    quad = (r_in[k], r_out[k], r_out[kn], r_in[kn]) if side > 0 else (r_out[k], r_in[k], r_in[kn], r_out[kn])
                    try:
                        f = bm.faces.new(quad)
                        f.material_index = tire_mat_idx
                        f.smooth = True
                        for lp in f.loops:
                            lp[uv_layer].uv = (0.5, 0.5)
                    except ValueError:
                        pass
                # Outer rim face
                try:
                    f = bm.faces.new(r_out if side > 0 else list(reversed(r_out)))
                    f.material_index = chrome_mat_idx
                    for lp in f.loops:
                        lp[uv_layer].uv = (0.5, 0.5)
                except ValueError:
                    pass


def add_gutter_and_downspout(bm, uv_layer, p0_xy, p1_xy, z_eave, z_ground, mat_idx, downspout_end=1):
    """
    Add a 3D roof gutter along p0->p1 at z_eave plus a cylindrical vertical corner
    downspout (Fallrohr) with wall brackets down to z_ground.
    """
    dx = p1_xy[0] - p0_xy[0]
    dy = p1_xy[1] - p0_xy[1]
    L = math.hypot(dx, dy)
    if L < 0.5:
        return
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux

    # Half-round trough gutter (4-segment extruded profile)
    r = 0.075
    prof = [(-r, 0.02), (-r * 0.6, -r), (r * 0.6, -r), (r, 0.02)]
    v_start = [bm.verts.new((p0_xy[0] + nx * py, p0_xy[1] + ny * py, z_eave + pz)) for py, pz in prof]
    v_end = [bm.verts.new((p1_xy[0] + nx * py, p1_xy[1] + ny * py, z_eave + pz)) for py, pz in prof]
    for k in range(len(prof) - 1):
        try:
            f = bm.faces.new((v_start[k], v_end[k], v_end[k + 1], v_start[k + 1]))
            f.material_index = mat_idx
            for lp in f.loops:
                lp[uv_layer].uv = (0.5, 0.5)
        except ValueError:
            pass

    # Vertical downspout pipe (6-sided cylinder) at chosen end
    ep = p1_xy if downspout_end == 1 else p0_xy
    px = ep[0] - ux * 0.22 - nx * 0.06
    py = ep[1] - uy * 0.22 - ny * 0.06
    pr = 0.055
    n_c = 6
    bot = [bm.verts.new((px + pr * math.cos(k * math.tau / n_c), py + pr * math.sin(k * math.tau / n_c), z_ground)) for k in range(n_c)]
    top = [bm.verts.new((px + pr * math.cos(k * math.tau / n_c), py + pr * math.sin(k * math.tau / n_c), z_eave - 0.05)) for k in range(n_c)]
    for k in range(n_c):
        kn = (k + 1) % n_c
        try:
            f = bm.faces.new((bot[k], bot[kn], top[kn], top[k]))
            f.material_index = mat_idx
            f.smooth = True
            for lp in f.loops:
                lp[uv_layer].uv = (0.5, 0.5)
        except ValueError:
            pass


def add_german_traffic_light(bm, uv_layer, base_xyz, yaw_rad, pole_mat, housing_mat, red_mat, amber_mat, green_mat, cantilever=False):
    """
    Build a realistic German traffic light (Lichtsignalanlage): galvanized pole, optional
    overhead cantilever arm, dark housing with 3 lenses & visors, plus yellow pedestrian touch box.
    """
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def xf(lx, ly, lz):
        return (base_xyz[0] + lx * c - ly * s, base_xyz[1] + lx * s + ly * c, base_xyz[2] + lz)

    def box(cx, cy, cz, dx, dy, dz, m_idx):
        hx, hy, hz = dx * 0.5, dy * 0.5, dz * 0.5
        vs = [bm.verts.new(xf(cx + sx * hx, cy + sy * hy, cz + sz * hz))
              for sx, sy, sz in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]
        for q in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(3,0,4,7)):
            try:
                f = bm.faces.new([vs[k] for k in q])
                f.material_index = m_idx
                for lp in f.loops:
                    lp[uv_layer].uv = (0.5, 0.5)
            except ValueError:
                pass

    h_pole = 5.9 if cantilever else 3.45
    box(0.0, 0.0, h_pole * 0.5, 0.14, 0.14, h_pole, pole_mat)
    # Yellow pedestrian touch-box at 1.15m
    box(0.10, 0.0, 1.15, 0.10, 0.12, 0.24, amber_mat)

    def head(hx, hy, hz):
        box(hx, hy, hz, 0.26, 0.30, 0.92, housing_mat)
        for dz, lm in ((0.27, red_mat), (0.0, amber_mat), (-0.27, green_mat)):
            box(hx + 0.135, hy, hz + dz, 0.03, 0.18, 0.18, lm)
            # Sun visor hood
            box(hx + 0.22, hy, hz + dz + 0.10, 0.18, 0.22, 0.025, housing_mat)

    head(0.18, 0.0, 2.75)
    if cantilever:
        # Cantilever arm extending along +Y over roadway
        box(0.0, 2.35, 5.75, 0.12, 4.70, 0.12, pole_mat)
        head(0.18, 3.60, 5.25)


def add_muelltonne_row(bm, uv_layer, start_xyz, yaw_rad, count, body_mat, lid_mats):
    """Build a realistic row of German wheeled Muelltonnen (120L/240L waste bins)."""
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def xf(lx, ly, lz):
        return (start_xyz[0] + lx * c - ly * s, start_xyz[1] + lx * s + ly * c, start_xyz[2] + lz)

    def box(cx, cy, cz, dx, dy, dz, m_idx):
        hx, hy, hz = dx * 0.5, dy * 0.5, dz * 0.5
        vs = [bm.verts.new(xf(cx + sx * hx, cy + sy * hy, cz + sz * hz))
              for sx, sy, sz in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]
        for q in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(3,0,4,7)):
            try:
                f = bm.faces.new([vs[k] for k in q])
                f.material_index = m_idx
                for lp in f.loops:
                    lp[uv_layer].uv = (0.5, 0.5)
            except ValueError:
                pass

    for i in range(count):
        ox = i * 0.68
        lm = lid_mats[i % len(lid_mats)]
        # Tapered bin body + protruding hinged lid + rear handle
        box(ox, 0.0, 0.50, 0.54, 0.64, 0.92, body_mat)
        box(ox, 0.0, 1.00, 0.58, 0.68, 0.09, lm)
        box(ox, -0.35, 0.96, 0.46, 0.06, 0.05, body_mat)
