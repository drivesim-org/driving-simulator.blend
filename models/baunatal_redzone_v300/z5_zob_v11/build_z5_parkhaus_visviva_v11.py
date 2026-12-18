#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baunatal Red-Zone Z5 (ZOB v11 ULTRA-FIDELITY) - City-Parkhaus + Visviva Sports + Orthopaedie am ZOB.
Full Poly Haven photogrammetric PBR (baseColor + normalTexture + roughnessMap) via ultra_pbr_kit.py,
real 3D architectural craftsmanship per square metre, zero flat plastic surfaces, zero baked trees,
zero Cyrillic, strictly <= 3.45 MiB baseline SOF0 JPEG/PNG.

Exports: docs/game_assets/landmarks/zob_visviva_sports.glb

Key 1:1 reality upgrades:
  1. City-Parkhaus split-level OPEN-AIR ROOFTOP PARKING DECK:
     - Poly Haven asphalt_02 PBR deck + 90-deg white perpendicular stalls + 3D concrete wheel stops
       (Radstopper) + rooftop concrete bollards & storm drains + central E-W split-level parapet wall
       + internal connecting ramps!
     - Poly Haven concrete_wall_008 PBR precast parapet panels with crisp 3D vertical expansion joints,
       galvanized coping & safety pipes, rainwater downpipes & lightning masts, authentic split-level
       parapet height step above the south-central access ramp!
     - South-central sloped access ramp (Poly Haven rectangular_paving PBR) with white concrete side
       retaining walls, '1.8m' red-ring clearance sign + blue '2 Std.' Parkscheibe sign w/ rear clamps!
     - SW corner exposed galvanized steel spiral staircase (48 treads, railings, bridges), angled
       steel mesh trellis, blue 'P' & 'STADTMITTE' signs & central mast topped by circular UFO dish!
     - East & West exposed galvanized steel straight exterior staircases (metal_plate PBR) with
       individual treads, twin stringers, support columns, railings & rooftop landing gates!
     - NE enclosed white-plastered stair/elevator core projecting above roof with deep 20cm recessed
       THA7WindowAtlasDE windows, gutters/downspouts & GarageDoorSteelDE exit door!
     - Street micro-props on Johann-Siegmund-Schuckert-Str. (1:1 step_272.png): 3 red-white bollards,
       Verteilerkasten utility cabinet & wheeled black/yellow Muelltonnen bins!
  2. North Ladenpassage & NE Visviva Sports pavilion (exact building seen through tram in shotA2!):
     - 4 standing-seam blue-grey metal pitched gable wings + NE corner hip pavilion (corrugated_iron PBR),
       painted_plaster_wall PBR white stucco, deep 20cm recessed THA7WindowAtlasDE multi-pane windows
       w/ aluminum sills & Rollladenkasten headers, SpandrelPanelDE bands, 3D gutters & corner downspouts!
  3. West Orthopaedie am ZOB medical building:
     - H-shaped reddish-brown flat roof w/ white coping, painted_plaster_wall PBR, deep recessed
       THA7WindowAtlasDE windows, entrance steps/canopy, gutters & signage!

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 --python build_z5_parkhaus_visviva_v11.py
"""

import math
import os
import sys
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
BLEND_ROOT = "/home/user/Documents/driving-simulator.blend"
SHARED_DIR = os.path.join(BLEND_ROOT, "models", "shared")
V300_DIR = os.path.join(BLEND_ROOT, "models", "baunatal_v300")
ZOB_V7_DIR = os.path.join(V300_DIR, "zob_v7")
TEX_Z5 = os.path.join(BASE_DIR, "textures")
TEX_V7 = os.path.join(V300_DIR, "textures_zob_v7")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
LANDMARKS_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets", "landmarks")
os.makedirs(EXPORT_DIR, exist_ok=True)

for _p in (REDZONE_DIR, SHARED_DIR, V300_DIR, ZOB_V7_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import ultra_pbr_kit as upk
import z5_hedge_utils as z5h
import tha7_window_kit as twk
import baunatal_core_fsb_utils as fsu
import zob_v9_layout as lay
from build_baunatal_buildings import ArchBuilder, clear_scene
import build_zob_v7_plaza_buildings as pb

_orig_upk_add_gutter_downspout = upk.add_gutter_and_downspout


def _grounded_add_gutter_downspout(bm, uv_layer, p0_xy, p1_xy, z_eave, z_ground, mat_idx, downspout_end=1):
    """Extends gutter downspouts deep below local terrain so no downpipe floats on FSB slopes."""
    return _orig_upk_add_gutter_downspout(
        bm, uv_layer, p0_xy, p1_xy, z_eave, min(float(z_ground), -5.0), mat_idx, downspout_end=downspout_end
    )


upk.add_gutter_and_downspout = _grounded_add_gutter_downspout


def ensure_parkhaus_trellis_signs_v12():
    """Generates high-res (1024x512) borderless deep royal/cobalt-blue '^P' and 'STADTMITTE'
    sign atlas directly via PIL (sRGB=(10, 66, 150), zero white perimeter border, crisp DIN/sans
    proportions matching step_632_shot_1_parkhaus_foto1.png 1:1).
    - Top box x=256..768 (512px), y=6..326 (320px), aspect 1.60:1:
      Upright bold 'P' + shallow roof arch '^' pre-sheared downward (+u*shear) so when mapped onto
      the vertical-edged parallelogram 3D sign box parallel to the sloped Wing B top rail, the
      white glyphs stand STRICTLY VERTICAL / UPRIGHT (0 deg tilt) in 3D/c1!
    - Bottom strip x=8..1016 (1008px), y=330..510 (180px), aspect 5.60:1:
      Normal-width bold white sans-serif 'STADTMITTE' with generous top/bottom/side blue margins!
    """
    from PIL import Image, ImageDraw, ImageFont
    import math as _m

    os.makedirs(TEX_Z5, exist_ok=True)
    out_path = os.path.join(TEX_Z5, "z5_parkhaus_trellis_signs_v12.png")
    W2, H2 = 2048, 1024
    BLUE = (6, 52, 136)
    WHITE = (246, 249, 253)

    im = Image.new("RGB", (W2, H2), BLUE)
    dr = ImageDraw.Draw(im)
    # Subtle vertical shading variation across each half (rich deep royal blue base)
    for y in range(H2):
        local_t = (y % 512) / 511.0
        dv = int(round(2.0 * (1.0 - 2.0 * local_t)))
        c = (
            max(0, min(255, BLUE[0] + dv)),
            max(0, min(255, BLUE[1] + dv)),
            max(0, min(255, BLUE[2] + dv)),
        )
        dr.line([(0, y), (W2, y)], fill=c)

    # ------------------------------------------------------------------
    # 1) Top box (2x coords): x=512..1536 (1024px wide), y=12..652 (640px tall)
    #    Wide landscape-style '^P' glyph centered with generous margins:
    #    - left/right ~28% margin each, top/bottom ~18% margin each
    #    - very flat, wide shallow roof arch '^' (~16 deg pitch, NOT steep 45 deg!)
    #    - upright bold 'P' standing strictly vertical (0 deg tilt)
    # ------------------------------------------------------------------
    PX0, PY0, PW, PH = 512, 12, 1024, 640
    cx = PW // 2
    # Top/bottom ~18% margin each -> vertical extent y=110..526 (416px = 65% of box height)
    # Bold upright 'P' (cap height 312px, width ~210px, left/right margins > 35%)
    p_top, p_bot, bowl_bot = 214, 526, 388
    stem_l = cx - 105
    stem_w = 58
    bowl_r = cx + 102  # P width 207px (~20% of box; total ^P span 440px -> ~28% margin each side!)
    dr.rectangle([PX0 + stem_l, PY0 + p_top, PX0 + stem_l + stem_w, PY0 + p_bot], fill=WHITE)
    rad_out = (bowl_bot - p_top) // 2
    cx_arc = bowl_r - rad_out
    dr.rectangle([PX0 + stem_l, PY0 + p_top, PX0 + cx_arc, PY0 + p_top + 56], fill=WHITE)
    dr.rectangle([PX0 + stem_l, PY0 + bowl_bot - 56, PX0 + cx_arc, PY0 + bowl_bot], fill=WHITE)
    dr.pieslice([PX0 + cx_arc - rad_out, PY0 + p_top, PX0 + cx_arc + rad_out, PY0 + bowl_bot], -90, 90, fill=WHITE)
    rad_in = rad_out - 56
    dr.pieslice([PX0 + cx_arc - rad_in, PY0 + p_top + 56, PX0 + cx_arc + rad_in, PY0 + bowl_bot - 56], -90, 90, fill=BLUE)
    dr.rectangle([PX0 + stem_l + stem_w, PY0 + p_top + 56, PX0 + cx_arc + 2, PY0 + bowl_bot - 56], fill=BLUE)

    # Very flat, wide, gentle roof chevron '^' (shallow ~15-16 deg pitch, matching REAL!)
    # Width ~440px total (28% left/right margins each side), rise ~62px over run 216px -> 16.0 deg
    ch_half_w = 220
    ch_apex_y = 112
    ch_eave_y = 174
    ch_thick = 32
    pts_chev = [
        (PX0 + cx - ch_half_w, PY0 + ch_eave_y),
        (PX0 + cx, PY0 + ch_apex_y),
        (PX0 + cx + ch_half_w, PY0 + ch_eave_y),
        (PX0 + cx + ch_half_w - 12, PY0 + ch_eave_y + ch_thick - 3),
        (PX0 + cx, PY0 + ch_apex_y + ch_thick + 2),
        (PX0 + cx - ch_half_w + 12, PY0 + ch_eave_y + ch_thick - 3),
    ]
    dr.polygon(pts_chev, fill=WHITE)

    # ------------------------------------------------------------------
    # 2) Bottom strip (2x coords): x=16..2032 (2016px wide), y=660..1020 (360px tall)
    #    Bold wide white sans-serif 'STADTMITTE' with generous margins!
    # ------------------------------------------------------------------
    font_candidates = [
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    ]
    font_path = next((fp for fp in font_candidates if os.path.exists(fp)), font_candidates[-1])
    fnt = ImageFont.truetype(font_path, 240)
    word = "STADTMITTE"
    tracking = 20
    tmp = Image.new("RGBA", (3200, 480), (0, 0, 0, 0))
    tdr = ImageDraw.Draw(tmp)
    x_cur = 50
    for ch in word:
        bb = tdr.textbbox((0, 0), ch, font=fnt)
        cw = bb[2] - bb[0]
        tdr.text((x_cur - bb[0], 60 - bb[1]), ch, font=fnt, fill=(*WHITE, 255))
        x_cur += cw + tracking
    abb = tmp.getbbox()
    glyphs = tmp.crop(abb)
    # Uniform isotropic scale ONLY (slightly wider/bolder letters filling strip cleanly!)
    target_gh = 290  # 145px in 1x inside 180px strip -> ~17px top/bottom blue margins
    target_gw = int(round(glyphs.width * (target_gh / float(glyphs.height))))
    max_gw = 1780    # generous ~118px (2x) = ~59px (1x) side margins
    if target_gw > max_gw:
        target_gh = int(round(target_gh * (max_gw / float(target_gw))))
        target_gw = max_gw
    glyphs_rs = glyphs.resize((target_gw, target_gh), Image.Resampling.LANCZOS)
    gx0 = (W2 - target_gw) // 2
    gy0 = 660 + (360 - target_gh) // 2
    im.paste(glyphs_rs, (gx0, gy0), glyphs_rs)

    im_1x = im.resize((1024, 512), Image.Resampling.LANCZOS)
    im_1x.save(out_path, format="PNG", optimize=True)
    return out_path


def add_stabgelaender_railing(ab, p0, p1, h_rail, mat_steel, picket_pitch=0.125, n_out_override=None):
    """Builds a realistic dark vertical-picket German parking deck safety railing (Stabgelaender)
    with top handrail, lower flat bar, end posts, and vertical steel pickets at ~12.5 cm spacing."""
    d_xy = Vector((p1.x - p0.x, p1.y - p0.y, 0.0))
    L = d_xy.length
    if L < 0.15:
        return
    if n_out_override is not None:
        n_out = n_out_override.normalized()
    else:
        n_out = d_xy.cross(Vector((0.0, 0.0, 1.0))).normalized()
        if n_out.y > 0.0:
            n_out = -n_out
    top0 = p0 + Vector((0.0, 0.0, h_rail))
    top1 = p1 + Vector((0.0, 0.0, h_rail))
    bot0 = p0 + Vector((0.0, 0.0, 0.08))
    bot1 = p1 + Vector((0.0, 0.0, 0.08))
    add_steel_bar(ab, top0, top1, n_out, 0.048, 0.036, mat_steel)
    add_steel_bar(ab, bot0, bot1, n_out, 0.034, 0.022, mat_steel)
    n_pk = max(2, int(round(L / picket_pitch)))
    for ki in range(n_pk + 1):
        tf = ki / float(n_pk)
        pb_k = p0.lerp(p1, tf)
        is_post = (ki == 0 or ki == n_pk or ki % 10 == 0)
        pw = 0.034 if is_post else 0.015
        z_low = -0.04 if is_post else 0.07
        add_steel_bar(
            ab,
            pb_k + Vector((0.0, 0.0, z_low)),
            pb_k + Vector((0.0, 0.0, h_rail)),
            n_out, pw, pw, mat_steel, caps=is_post,
        )


def make_mat_img(name, diff_path, nor_path=None, roughness=0.80, metallic=0.0, spec=0.22,
                 tint=(1.0, 1.0, 1.0), normal_str=0.55, emission=None, emission_str=0.0):
    return pb.make_pbr_mat(
        name, diff_path=diff_path, nor_path=nor_path, tint=tint,
        roughness=roughness, metallic=metallic, spec=spec, normal_str=normal_str,
        emission=emission, emission_str=emission_str,
    )


def make_mat_img_tinted(name, diff_path, nor_path=None, roughness=0.82, metallic=0.0, spec=0.20,
                        base_color_factor=(1.0, 1.0, 1.0, 1.0), normal_str=0.60):
    """Creates a glTF-clean textured PBR material reusing already-loaded image datablocks
    (0 extra texture bytes!) multiplied by a linear RGBA baseColorFactor."""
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
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = bpy.data.images.load(diff_path, check_existing=True)
    tex_d.image.colorspace_settings.name = "sRGB"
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

    if nor_path and os.path.exists(nor_path):
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(nor_path, check_existing=True)
        tex_n.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(normal_str)
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_mat_solid(name, color, roughness=0.65, metallic=0.0, spec=0.28, emission=None, emission_str=0.0):
    return pb.make_pbr_mat(
        name, color=color, roughness=roughness, metallic=metallic, spec=spec,
        emission=emission, emission_str=emission_str,
    )


def add_parking_stall_row_ultra(ab, x0, x1, y_back, y_front, z_deck, mat_white, mat_conc,
                                pitch=2.55, stripe_w=0.11, z_lift=0.016, add_wheelstops=True, ws_h=0.065):
    """Paints 90-degree N-S parking stall lines and low-profile 3D concrete wheel stops (Radstopper)."""
    z = z_deck + z_lift
    ya = min(y_back, y_front)
    yb = max(y_back, y_front)
    ab.add_quad(
        Vector((x0, y_back - stripe_w * 0.5, z)), Vector((x1, y_back - stripe_w * 0.5, z)),
        Vector((x1, y_back + stripe_w * 0.5, z)), Vector((x0, y_back + stripe_w * 0.5, z)),
        [(0, 0), (1, 0), (1, 1), (0, 1)], mat_white,
    )
    n_stalls = max(1, int(round((x1 - x0) / pitch)))
    step = (x1 - x0) / float(n_stalls)
    for k in range(n_stalls + 1):
        xs = x0 + k * step
        ab.add_quad(
            Vector((xs - stripe_w * 0.5, ya, z)), Vector((xs + stripe_w * 0.5, ya, z)),
            Vector((xs + stripe_w * 0.5, yb, z)), Vector((xs - stripe_w * 0.5, yb, z)),
            [(0, 0), (1, 0), (1, 1), (0, 1)], mat_white,
        )
        if add_wheelstops and k < n_stalls:
            xm = xs + 0.5 * step
            dir_in = 1.0 if y_front > y_back else -1.0
            y_ws = y_back + dir_in * 0.72
            ab.add_box((xm - 0.80, y_ws - 0.07, z_deck), (xm + 0.80, y_ws + 0.07, z_deck + ws_h), mat_conc)


def add_steel_bar(ab, p0, p1, n_out, w, d, mat, caps=True):
    """Builds an exact right-handed 3D rectangular galvanized steel profile (mullion, rail, bracket, or Stabgitter rod)."""
    u = p1 - p0
    L = u.length
    if L < 1e-5:
        return
    az = u / L
    ax = az.cross(n_out)
    if ax.length < 1e-4:
        ax = az.cross(Vector((0.0, 0.0, 1.0)))
    if ax.length < 1e-4:
        ax = az.cross(Vector((1.0, 0.0, 0.0)))
    ax.normalize()
    ay = az.cross(ax).normalized()
    hw, hd = 0.5 * w, 0.5 * d
    b0 = p0 - ax * hw - ay * hd
    b1 = p0 + ax * hw - ay * hd
    b2 = p0 + ax * hw + ay * hd
    b3 = p0 - ax * hw + ay * hd
    t0 = p1 - ax * hw - ay * hd
    t1 = p1 + ax * hw - ay * hd
    t2 = p1 + ax * hw + ay * hd
    t3 = p1 - ax * hw + ay * hd
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, max(0.2, L)), (0.0, max(0.2, L))]
    ab.add_quad(b0, b1, t1, t0, uvs, mat)
    ab.add_quad(b1, b2, t2, t1, uvs, mat)
    ab.add_quad(b2, b3, t3, t2, uvs, mat)
    ab.add_quad(b3, b0, t0, t3, uvs, mat)
    if caps:
        cuv = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        ab.add_quad(b0, b3, b2, b1, cuv, mat)
        ab.add_quad(t0, t1, t2, t3, cuv, mat)


def add_straight_exterior_stair(ab, p_bot, p_top, stair_w, out_dir, mat_galv, mat_anth, n_steps=25):
    """Exposed galvanized steel straight exterior staircase with twin channel stringers,
    individual grating treads, tubular support columns, handrails, balusters & rooftop landing."""
    d_run = Vector((p_top.x - p_bot.x, p_top.y - p_bot.y, 0.0))
    L_run = d_run.length
    u_run = d_run / max(1e-4, L_run)
    v_out = out_dir.normalized()
    dh = p_top.z - p_bot.z

    for off_v in (0.04, stair_w - 0.04):
        s0 = p_bot + v_out * off_v
        s1 = p_top + v_out * off_v
        pb.add_cyl_uv(ab, s0 - Vector((0, 0, 0.14)), s1 - Vector((0, 0, 0.14)), 0.085, 0.085, 6, mat_galv)
        pb.add_cyl_uv(ab, s0 + Vector((0, 0, 1.02)), s1 + Vector((0, 0, 1.02)), 0.026, 0.026, 6, mat_galv)
        pb.add_cyl_uv(ab, s0 + Vector((0, 0, 0.54)), s1 + Vector((0, 0, 0.54)), 0.018, 0.018, 5, mat_galv)

    for si in range(n_steps):
        t0 = si / float(n_steps)
        t1 = (si + 1) / float(n_steps)
        z_t = p_bot.z + t0 * dh
        qa = p_bot + u_run * (t0 * L_run)
        qb = p_bot + u_run * (min(L_run, t1 * L_run + 0.04))
        p00 = Vector((qa.x, qa.y, z_t))
        p10 = Vector((qb.x, qb.y, z_t))
        p11 = p10 + v_out * stair_w
        p01 = p00 + v_out * stair_w
        ab.add_quad(p00, p10, p11, p01, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_galv)
        ab.add_quad(p00, p01, p01 - Vector((0, 0, 0.045)), p00 - Vector((0, 0, 0.045)), [(0, 0), (1, 0), (1, 1), (0, 1)], mat_anth)
        if si % 3 == 0 or si == n_steps - 1:
            for off_v in (0.04, stair_w - 0.04):
                pp = p00 + v_out * off_v
                pb.add_cyl_uv(ab, pp - Vector((0, 0, 0.08)), pp + Vector((0, 0, 1.02)), 0.020, 0.020, 5, mat_galv)

    land_len = 2.15
    lp0 = Vector((p_top.x, p_top.y, p_top.z))
    lp1 = lp0 + u_run * land_len
    ab.add_quad(lp0, lp1, lp1 + v_out * stair_w, lp0 + v_out * stair_w, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_galv)
    ab.add_quad(lp0 - Vector((0, 0, 0.16)), lp1 - Vector((0, 0, 0.16)),
                lp1 + v_out * stair_w - Vector((0, 0, 0.16)), lp0 + v_out * stair_w - Vector((0, 0, 0.16)),
                [(0, 0), (1, 0), (1, 1), (0, 1)], mat_anth)
    for end_p in (lp0, lp1):
        post_xy = end_p + v_out * (stair_w - 0.08)
        pb.add_cyl_uv(ab, Vector((post_xy.x, post_xy.y, p_bot.z - 0.85)),
                      Vector((post_xy.x, post_xy.y, p_top.z + 1.05)), 0.078, 0.078, 8, mat_galv)
    mid_p = p_bot.lerp(p_top, 0.52) + v_out * (stair_w - 0.08)
    pb.add_cyl_uv(ab, Vector((mid_p.x, mid_p.y, p_bot.z - 0.85)),
                  Vector((mid_p.x, mid_p.y, mid_p.z - 0.10)), 0.072, 0.072, 8, mat_galv)
    for zh in (0.54, 1.04):
        pb.add_cyl_uv(ab, lp0 + v_out * (stair_w - 0.04) + Vector((0, 0, zh)),
                      lp1 + v_out * (stair_w - 0.04) + Vector((0, 0, zh)), 0.024, 0.024, 6, mat_galv)
        pb.add_cyl_uv(ab, lp1 + Vector((0, 0, zh)),
                      lp1 + v_out * (stair_w - 0.04) + Vector((0, 0, zh)), 0.024, 0.024, 6, mat_galv)


def add_pitched_gable_pavilion(ab, x0, x1, y0, y1, z_bot, z_eave, z_ridge,
                               mat_wall, mat_roof, mat_trim, mat_galv,
                               ridge_along_y=True, overhang=0.52):
    """Architectural pavilion topped by a standing-seam pitched gable roof with visible
    soffits, fascia boards, ridge cap, semicircular Regenrinne gutters & Fallrohr downspouts."""
    ab.add_box((x0, y0, z_bot), (x1, y1, z_eave), mat_wall, uv_scale=3.0, skip_faces=("bottom",))
    if ridge_along_y:
        xm = 0.5 * (x0 + x1)
        ab.add_poly([Vector((x0, y0, z_eave)), Vector((x1, y0, z_eave)), Vector((xm, y0, z_ridge))],
                    [(0, 0), ((x1 - x0) / 3.0, 0), ((x1 - x0) / 6.0, (z_ridge - z_eave) / 3.0)], mat_wall)
        ab.add_poly([Vector((x1, y1, z_eave)), Vector((x0, y1, z_eave)), Vector((xm, y1, z_ridge))],
                    [(0, 0), ((x1 - x0) / 3.0, 0), ((x1 - x0) / 6.0, (z_ridge - z_eave) / 3.0)], mat_wall)
        z_ov = z_eave - 0.16
        u_rep = (y1 - y0) / 2.6
        v_rep = math.hypot((x1 - x0) * 0.5 + overhang, z_ridge - z_ov) / 2.6
        # West & East standing-seam slopes
        ab.add_quad(
            Vector((x0 - overhang, y1 + overhang, z_ov)), Vector((x0 - overhang, y0 - overhang, z_ov)),
            Vector((xm, y0 - overhang, z_ridge)), Vector((xm, y1 + overhang, z_ridge)),
            [(0, 0), (u_rep, 0), (u_rep, v_rep), (0, v_rep)], mat_roof,
        )
        ab.add_quad(
            Vector((x1 + overhang, y0 - overhang, z_ov)), Vector((x1 + overhang, y1 + overhang, z_ov)),
            Vector((xm, y1 + overhang, z_ridge)), Vector((xm, y0 - overhang, z_ridge)),
            [(0, 0), (u_rep, 0), (u_rep, v_rep), (0, v_rep)], mat_roof,
        )
        # Solid underside soffits & eave fascia boards
        ab.add_box((x0 - overhang, y0 - overhang, z_ov - 0.12), (x0, y1 + overhang, z_ov), mat_trim)
        ab.add_box((x1, y0 - overhang, z_ov - 0.12), (x1 + overhang, y1 + overhang, z_ov), mat_trim)
        ab.add_box((xm - 0.12, y0 - overhang, z_ridge - 0.04), (xm + 0.12, y1 + overhang, z_ridge + 0.12), mat_trim)
        # Real 3D gutters (Regenrinne) & vertical corner downspouts (Fallrohr)
        upk.add_gutter_and_downspout(ab.bm, ab.uv, (x0 - overhang - 0.04, y0 - overhang), (x0 - overhang - 0.04, y1 + overhang), z_ov - 0.04, -0.40, mat_galv, downspout_end=0)
        upk.add_gutter_and_downspout(ab.bm, ab.uv, (x1 + overhang + 0.04, y1 + overhang), (x1 + overhang + 0.04, y0 - overhang), z_ov - 0.04, -0.40, mat_galv, downspout_end=1)
    else:
        ym = 0.5 * (y0 + y1)
        ab.add_poly([Vector((x0, y1, z_eave)), Vector((x0, y0, z_eave)), Vector((x0, ym, z_ridge))],
                    [(0, 0), ((y1 - y0) / 3.0, 0), ((y1 - y0) / 6.0, (z_ridge - z_eave) / 3.0)], mat_wall)
        ab.add_poly([Vector((x1, y0, z_eave)), Vector((x1, y1, z_eave)), Vector((x1, ym, z_ridge))],
                    [(0, 0), ((y1 - y0) / 3.0, 0), ((y1 - y0) / 6.0, (z_ridge - z_eave) / 3.0)], mat_wall)
        z_ov = z_eave - 0.16
        u_rep = (x1 - x0) / 2.6
        v_rep = math.hypot((y1 - y0) * 0.5 + overhang, z_ridge - z_ov) / 2.6
        ab.add_quad(
            Vector((x0 - overhang, y0 - overhang, z_ov)), Vector((x1 + overhang, y0 - overhang, z_ov)),
            Vector((x1 + overhang, ym, z_ridge)), Vector((x0 - overhang, ym, z_ridge)),
            [(0, 0), (u_rep, 0), (u_rep, v_rep), (0, v_rep)], mat_roof,
        )
        ab.add_quad(
            Vector((x1 + overhang, y1 + overhang, z_ov)), Vector((x0 - overhang, y1 + overhang, z_ov)),
            Vector((x0 - overhang, ym, z_ridge)), Vector((x1 + overhang, ym, z_ridge)),
            [(0, 0), (u_rep, 0), (u_rep, v_rep), (0, v_rep)], mat_roof,
        )
        ab.add_box((x0 - overhang, ym - 0.12, z_ridge - 0.04), (x1 + overhang, ym + 0.12, z_ridge + 0.12), mat_trim)


def add_hipped_pavilion(ab, x0, x1, y0, y1, z_bot, z_eave, z_ridge, mat_wall, mat_roof, mat_trim, mat_galv, overhang=0.46):
    """Architectural pavilion crowned by a 4-sided standing-seam hipped roof with soffit & gutter."""
    ab.add_box((x0, y0, z_bot), (x1, y1, z_eave), mat_wall, uv_scale=3.0, skip_faces=("bottom",))
    xm, ym = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    z_ov = z_eave - 0.16
    c00 = Vector((x0 - overhang, y0 - overhang, z_ov))
    c10 = Vector((x1 + overhang, y0 - overhang, z_ov))
    c11 = Vector((x1 + overhang, y1 + overhang, z_ov))
    c01 = Vector((x0 - overhang, y1 + overhang, z_ov))
    apex = Vector((xm, ym, z_ridge))
    ab.add_poly([c00, c10, apex], [(0, 0), (3, 0), (1.5, 2.5)], mat_roof)
    ab.add_poly([c10, c11, apex], [(0, 0), (3, 0), (1.5, 2.5)], mat_roof)
    ab.add_poly([c11, c01, apex], [(0, 0), (3, 0), (1.5, 2.5)], mat_roof)
    ab.add_poly([c01, c00, apex], [(0, 0), (3, 0), (1.5, 2.5)], mat_roof)
    ab.add_box((x0 - overhang, y0 - overhang, z_ov - 0.10), (x1 + overhang, y1 + overhang, z_ov), mat_trim)
    upk.add_gutter_and_downspout(ab.bm, ab.uv, (x1 + overhang + 0.04, y1 + overhang), (x1 + overhang + 0.04, y0 - overhang), z_ov - 0.04, -0.40, mat_galv, downspout_end=1)


def add_facade_tha7_windows(ab, wall_orig, u_dir, length, z_floors, win_w, win_h, n_cols,
                            win_mat, reveal_mat, sill_mat, rollladen_mat=None, seed=500, kind="office"):
    """Places deep 20cm 3D recessed THA7WindowAtlasDE windows with aluminum sills & Rollladenkasten headers."""
    u_vec = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n_out = u_vec.cross(Vector((0.0, 0.0, 1.0))).normalized()
    margin = max(0.75, (length - n_cols * win_w) / float(n_cols + 1))
    pitch = (length - 2.0 * margin) / max(1, n_cols)
    for fi, z0 in enumerate(z_floors):
        for ci in range(n_cols):
            xc = margin + (ci + 0.5) * pitch
            xw0 = xc - win_w * 0.5
            xw1 = xc + win_w * 0.5
            twk.add_tha7_recessed_window(
                ab, wall_orig, u_dir, xw0, xw1, z0, z0 + win_h,
                win_mat, reveal_mat, sill_mat,
                seed=seed, floor_idx=fi, col_idx=ci, kind=kind,
                mode="surface", depth=0.20, has_sill=True,
            )
            if rollladen_mat is not None:
                c_rl = wall_orig + u_vec * xc + Vector((0, 0, z0 + win_h + 0.09)) + n_out * 0.05
                ab.add_oriented_box(c_rl, Vector((win_w + 0.06, 0.14, 0.18)), (0.0, 0.0, math.atan2(u_vec.y, u_vec.x)), rollladen_mat)


def build_zob_visviva_parkhaus_v11():
    clear_scene()
    pb.ensure_v7_textures()
    trellis_signs_v12_path = ensure_parkhaus_trellis_signs_v12()

    ax_w, az_w = 641.7, -86.9
    fsb = fsu.FSBSurfaceSampler([(401, 399), (401, 400)], ax_w, az_w, roi=(570.0, 715.0, -138.0, -25.0))
    rsurf = lay.ZobRoadSurface(fsb, x0=578.0, x1=712.0, z0=-62.0, z1=-30.0, step=1.0)
    anc_y = fsb.hgt_at(ax_w, az_w)

    def rel_h(bx, by):
        return fsb.hgt_at(ax_w + bx, az_w - by) - anc_y

    def rel_rd(bx, by):
        return rsurf.road_y(ax_w + bx, az_w - by) - anc_y

    def plaza_grass_z(bx, by):
        """Matches exact zob_plaza_ground GRASS_VERGE elevation along Parkhaus south bank."""
        wx, wz = ax_w + bx, az_w - by
        z_n = -61.8
        z_c = lay.z_north_plaza_curb(wx)
        z_s = z_c - 0.14
        t = max(0.0, min(1.0, (wz - z_n) / max(1e-4, (z_s - z_n))))
        yh = rsurf.hgt_y(wx, wz)
        yr = rsurf.road_y(wx, z_c)
        wy = max(yh + 0.035, (yh + 0.04) * (1.0 - t) + (yr + 0.09) * t)
        return wy - anc_y

    def _fsb_asph_rel(bx_q, by_q):
        wx_q, wz_q = ax_w + bx_q, az_w - by_q
        cx = int(math.floor(wx_q / fsb.cell_size))
        cz = int(math.floor(wz_q / fsb.cell_size))
        best = None
        for tid in fsb.grid.get((cx, cz), ()):
            if fsb.tri_mats[tid] != 0:
                continue
            y = fsb._bary_tri_y(fsb.tris[tid], wx_q, wz_q)
            if y is not None and (best is None or y > best):
                best = y
        return None if best is None else best - anc_y

    def _clamp_road_rel(bx_q, by_q, val, margin=0.018):
        fr = _fsb_asph_rel(bx_q, by_q)
        return min(val, fr + margin) if fr is not None else val

    # FULL POLY HAVEN PBR MATERIAL PALETTE (diff + normal + roughness maps, 512px baseline SOF0!)
    mats = [
        # 0  M_CONC: Crisp neutral white-grey precast concrete parapet panels (zero warm olive tint!)
        make_mat_img("PH11_WhiteConcrete", os.path.join(TEX_Z5, "z5_parkhaus_concrete_panel.jpg"),
                     upk.get_pbr_texture_path("concrete_wall_008_nor.jpg", max_dim=512),
                     roughness=0.80, normal_str=0.45),
        # 1  M_ASPH: Weathered mid-grey concrete/mastic asphalt on open upper parking deck (sRGB ~ 120,120,122, 1:1 compare_02!)
        upk.make_polyhaven_pbr_mat("PH11_RoofAsphalt", "concrete_wall_006_diff.jpg",
                                   "concrete_wall_006_nor.jpg", "concrete_wall_006_rough.jpg",
                                   tint=(1.31, 1.50, 1.77), roughness=0.90, normal_strength=0.44, max_dim=512),
        # 2  M_CDRK: Dark structural concrete plinth / foundation / wheelstops (Poly Haven concrete_wall_006 PBR!)
        upk.make_polyhaven_pbr_mat("PH11_ConcreteDark", "concrete_wall_006_diff.jpg",
                                   "concrete_wall_006_nor.jpg", "concrete_wall_006_rough.jpg",
                                   tint=(0.74, 0.75, 0.76), roughness=0.88, normal_strength=0.75, max_dim=512),
        # 3  M_WPLST: Crisp bright white stucco (Poly Haven painted_plaster_wall PBR, bright sunlit white!)
        upk.make_polyhaven_pbr_mat("PH11_WhitePlaster", "painted_plaster_wall_diff.jpg",
                                   "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                   tint=(1.54, 1.56, 1.58), roughness=0.86, normal_strength=0.60, max_dim=512),
        # 4  M_CPLST: Warm off-white clinic plaster (Poly Haven painted_plaster_wall PBR!)
        upk.make_polyhaven_pbr_mat("PH11_CreamPlaster", "painted_plaster_wall_diff.jpg",
                                   "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                   tint=(0.98, 0.95, 0.89), roughness=0.86, normal_strength=0.60, max_dim=512),
        # 5  M_ANTH: Matte architectural anthracite metal trim
        upk.make_polyhaven_pbr_mat("PH11_Anthracite", "concrete_wall_006_diff.jpg",
                                   "concrete_wall_006_nor.jpg", None,
                                   tint=(0.20, 0.22, 0.25), roughness=0.46, metallic=0.28, normal_strength=0.18, max_dim=512),
        # 6  M_GALV: Cool metallic galvanized steel w/ realistic mid-tone contrast against white wall (#5!)
        make_mat_solid("PH11_GalvSteel", (0.48, 0.52, 0.56), roughness=0.34, metallic=0.58, spec=0.52),
        # 7  M_SEAM: Standing-seam light blue-grey metal roof (Poly Haven corrugated_iron PBR!)
        upk.make_polyhaven_pbr_mat("PH11_StandingSeam", "corrugated_iron_diff.jpg",
                                   "corrugated_iron_nor.jpg", "corrugated_iron_rough.jpg",
                                   tint=(0.92, 1.02, 1.15), roughness=0.48, metallic=0.38, normal_strength=0.78, max_dim=512),
        # 8  M_FLAT: Dark grey-olive mossy gravel/sedum flat roof (Titan Tattoo / Gil Schwartz / Visviva, 1:1 sat!)
        upk.make_polyhaven_pbr_mat("PH11_FlatGravel", "park_dirt_diff.jpg",
                                   "park_dirt_nor.jpg", None,
                                   tint=(0.48, 0.52, 0.44),
                                   roughness=0.94, normal_strength=0.72, max_dim=512),
        # 9  M_OROOF: Orthopaedie am ZOB weathered matte warm taupe-grey gravel-bitumen roof (#15, 0 orange/brown!)
        upk.make_polyhaven_pbr_mat("PH11_OrthoTaupeGravel", "concrete_wall_006_diff.jpg",
                                   "concrete_wall_006_nor.jpg", "concrete_wall_006_rough.jpg",
                                   tint=(0.48, 0.41, 0.42),
                                   roughness=0.93, normal_strength=0.68, max_dim=512),
        # 10 M_WHT: Painted white parking stall markings & bollards
        make_mat_solid("PH11_WhiteStripe", (0.93, 0.94, 0.95), roughness=0.52, spec=0.22),
        # 11 M_SAUC: UFO saucer dish luminaire (sleek metallic silver-graphite dish matching compare_01!)
        make_mat_solid("PH11_SaucerDish", (0.20, 0.22, 0.26), roughness=0.30, metallic=0.72, spec=0.56),
        # 12 M_TRSG: Borderless deep royal/cobalt-blue '^P' & 'STADTMITTE' signs on SW trellis (v12!)
        make_mat_img("PH11_TrellisSigns", trellis_signs_v12_path, roughness=0.34, spec=0.40),
        # 13 M_RSGN: '1.8m' height clearance + '2 Std.' Parkscheibe sign on ramp
        make_mat_img("PH11_RampSigns", os.path.join(TEX_Z5, "z5_parkhaus_ramp_signs.png"), roughness=0.34, spec=0.42),
        # 14 M_ATLS: VisViva / Orthopaedie / Brandau / Hazard stripes atlas
        make_mat_img("PH11_ComplexAtlas", os.path.join(TEX_V7, "zob_v7_complex_atlas.png"), roughness=0.34, spec=0.42),
        # 15 M_GLED: Linear ceiling LED strips inside open parking decks
        make_mat_solid("PH11_GarageLED", (0.98, 0.99, 1.0), roughness=0.22,
                       emission=(0.96, 0.98, 1.0), emission_str=0.85),
        # 16 M_REV: Window reveal AO plaster
        make_mat_solid("PH11_RevealAO", (0.48, 0.49, 0.48), roughness=0.90, spec=0.10),
        # 17 M_THA7: Shared glass-only night-glowing THA7WindowAtlasDE
        twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.22, spec=0.64),
        # 18 M_SPAND: Shared opaque dark SpandrelPanelDE
        twk.make_spandrel_material("SpandrelPanelDE", color=(0.08, 0.10, 0.13), roughness=0.48, metallic=0.12),
        # 19 M_GDOOR: Shared opaque ribbed-steel GarageDoorSteelDE
        make_mat_img("GarageDoorSteelDE", os.path.join(TEX_Z5, "z5_garage_door_steel.jpg"), roughness=0.50, metallic=0.24, spec=0.38),
        # 20 M_HPAV: Cool grey German herringbone concrete brick pavers (Fischgraet-Verbundpflaster!)
        make_mat_img("PH11_RampPaver", os.path.join(TEX_Z5, "z5_herringbone_grey_paver.jpg"),
                     os.path.join(TEX_Z5, "z5_herringbone_grey_paver_nor.jpg"),
                     roughness=0.84, normal_str=0.72),
        # 21 M_RED: Red safety stripes on bollards & entry barriers
        make_mat_solid("PH11_RedAccent", (0.78, 0.14, 0.12), roughness=0.42, spec=0.36),
        # 22 M_YEL: Yellow bin lid for Gelbe Tonne (step_272.png!)
        make_mat_solid("PH11_BinYellow", (0.92, 0.74, 0.10), roughness=0.46, spec=0.32),
        # 23 M_GULLY: Cast-iron storm drain grate on rooftop deck & ramp
        make_mat_img("PH11_GullyGrate", upk.ensure_gully_grate_jpg(), roughness=0.62, metallic=0.45, spec=0.38),
        # 24 M_HCORE: Shaded hedge core along SW white shear wall base
        upk.make_polyhaven_pbr_mat("PH11_HedgeCorePH", "park_dirt_diff.jpg", "park_dirt_nor.jpg", tint=(0.24, 0.35, 0.19), roughness=0.96, normal_strength=0.65, max_dim=512),
        # 25 M_HLEAF: Alpha-MASK botanical foliage along SW white shear wall base (1:1 compare_01 left!)
        upk.make_organic_hedge_foliage_mat("PH11_HedgeLeafMask", tint=(0.94, 1.02, 0.90)),
        # 26 M_TREL: Weathered dark galvanized steel for horizontal-ladder trellis frames (bold contrast against white wall!)
        make_mat_solid("PH11_TrellisGalvWeathered", (0.15, 0.17, 0.19), roughness=0.46, metallic=0.42, spec=0.40),
        # 27 M_GRASS: Seamless Poly Haven park_grass matching ZobGroundV12_GrassVergePH 1:1
        upk.make_polyhaven_pbr_mat("PH12_GrassVergePH", "park_grass_diff.jpg", "park_grass_nor.jpg",
                                   tint=(0.86, 0.96, 0.80), roughness=0.94, normal_strength=0.72, max_dim=384),
        # 28 M_TERRA: Warm terracotta/salmon clinic stucco peeking at far-left of compare_01 + north courtyard
        upk.make_polyhaven_pbr_mat("PH12_TerracottaPlaster", "painted_plaster_wall_diff.jpg",
                                   "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                   tint=(0.88, 0.44, 0.31), roughness=0.86, normal_strength=0.55, max_dim=512),
        # 29 M_RD_ASPH: Dark charcoal road/interior asphalt sharing cached roof maps (0 extra image bytes!)
        upk.make_polyhaven_pbr_mat("PH13_StreetAsphalt", "concrete_wall_006_diff.jpg",
                                   "concrete_wall_006_nor.jpg", "concrete_wall_006_rough.jpg",
                                   tint=(1.31, 1.50, 1.77), base_color_factor=(0.24, 0.24, 0.25, 1.0),
                                   roughness=0.88, normal_strength=0.55, max_dim=512),
        # 30 M_ROOF_LINE: Faint weathered light-grey rooftop parking stall markings (sRGB ~ 144,145,147, 1:1 compare_02!)
        make_mat_solid("PH13_RoofStallLine", (0.27, 0.275, 0.28), roughness=0.88, spec=0.10),
        # 31 M_ROOF_WS: Subtle weathered mid-grey concrete rooftop wheelstops blending cleanly from 95m aerial
        make_mat_solid("PH13_RoofWheelstop", (0.21, 0.215, 0.22), roughness=0.90, spec=0.08),
        # 32 M_RAMP_SLAB: Smooth light-grey brushed concrete SW corner entrance ramp slab (0 extra image bytes!)
        make_mat_img_tinted("PH14_SwRampConcrete",
                            os.path.join(TEX_Z5, "z5_parkhaus_concrete_panel.jpg"),
                            upk.get_pbr_texture_path("concrete_wall_008_nor.jpg", max_dim=512),
                            roughness=0.84, base_color_factor=(0.56, 0.555, 0.54, 1.0), normal_str=0.50),
        # 33 M_BIGOS_GRAVEL: Weathered cool dark grey gravel flat roof on Praxis Bigos courtyard wing (#16)
        upk.make_polyhaven_pbr_mat("PH14_BigosDarkGravel", "park_dirt_diff.jpg",
                                   "park_dirt_nor.jpg", None,
                                   tint=(0.45, 0.46, 0.48),
                                   roughness=0.93, normal_strength=0.72, max_dim=512),
        # 34 M_RED_PAVER: Reddish-tan paved pedestrian courtyard passage north of Orthopaedie (0 extra image bytes!)
        make_mat_img_tinted("PH14_ReddishTanPaver",
                            os.path.join(TEX_Z5, "z5_parkhaus_concrete_panel.jpg"),
                            os.path.join(TEX_Z5, "z5_herringbone_grey_paver_nor.jpg"),
                            roughness=0.86, base_color_factor=(0.76, 0.36, 0.24, 1.0), normal_str=0.75),
        # 35 M_VINE_WOOD: Subtle weathered dark-taupe fine woody climbing vine stems on SW wall trellis (#0)
        make_mat_solid("PH15_WoodyVineStem", (0.21, 0.18, 0.14), roughness=0.92, spec=0.06),
        # 36 M_CONT_ORG: Bright terracotta-orange utility/kiosk container west of spiral stair (#20)
        make_mat_solid("PH15_ContainerOrange", (0.82, 0.25, 0.12), roughness=0.58, spec=0.26),
        # 37 M_BIN_BLUE: Blue paper recycling container lid/body (#11 Muellplatz)
        make_mat_solid("PH15_BinBlue", (0.10, 0.32, 0.68), roughness=0.46, spec=0.30),
        # 38 M_PROJ_LENS: Bright glass lens face on high-mast floodlight projectors (#4)
        make_mat_solid("PH15_ProjectorLens", (0.88, 0.92, 0.97), roughness=0.14, metallic=0.10, spec=0.72,
                       emission=(0.82, 0.88, 0.95), emission_str=0.18),
        # 39 M_ALU_SATIN: Bright satin-anodized silver aluminum for UFO rim, ribs & projector housings (#4)
        make_mat_solid("PH15_AluSatinSilver", (0.76, 0.79, 0.83), roughness=0.36, metallic=0.24, spec=0.52),
    ]
    (M_CONC, M_ASPH, M_CDRK, M_WPLST, M_CPLST, M_ANTH, M_GALV, M_SEAM, M_FLAT, M_OROOF,
     M_WHT, M_SAUC, M_TRSG, M_RSGN, M_ATLS, M_GLED, M_REV, M_THA7, M_SPAND, M_GDOOR,
     M_HPAV, M_RED, M_YEL, M_GULLY, M_HCORE, M_HLEAF, M_TREL, M_GRASS, M_TERRA,
     M_RD_ASPH, M_ROOF_LINE, M_ROOF_WS, M_RAMP_SLAB, M_BIGOS_GRAVEL, M_RED_PAVER,
     M_VINE_WOOD, M_CONT_ORG, M_BIN_BLUE, M_PROJ_LENS, M_ALU_SATIN) = range(40)

    # Exact aspect-matched UV regions in 1024x512 z5_parkhaus_trellis_signs_v12.png (Blender V=0 bottom, V=1 top)
    UV_TR_P = (256.0 / 1024.0, 1.0 - 326.0 / 512.0, 768.0 / 1024.0, 1.0 - 6.0 / 512.0)
    UV_TR_STADT = (8.0 / 1024.0, 1.0 - 510.0 / 512.0, 1016.0 / 1024.0, 1.0 - 330.0 / 512.0)
    UV_SIGN_18M = (0.008, 0.008, 0.492, 0.992)
    UV_SIGN_2STD = (0.508, 0.008, 0.992, 0.992)
    UV_VISVIVA = (0.004, 0.504, 0.996, 0.746)
    UV_ORTHO = (0.004, 0.254, 0.996, 0.496)
    UV_BRANDAU = (0.504, 0.129, 0.996, 0.246)
    UV_HAZARD = (0.004, 0.004, 0.496, 0.121)

    ab = ArchBuilder()
    Z_SK = -2.10

    # ==========================================================================
    # PART 1: CITY-PARKHAUS BAUNATAL - D'HUMY SPLIT-LEVEL 2-COVERED-TIER + OPEN ROOFTOP
    #         True 1:1 South Facade & TRUE 90-DEGREE ORTHOGONAL L-SHAPED SW ENTRANCE NOTCH
    #         (step_632_shot_1_parkhaus_foto1.png + step_632_shot_4_parkhaus_foto5.png +
    #          step_338_shot_1_sat_zob_parkhaus_95m.png):
    #         - Left portal jamb behind spiral stair: P_SW_L = (-20.95, -29.25)
    #         - Inner 90-degree orthogonal corner column: P_SW_M = (-15.65, -29.25) (w/ red-white warning stripes!)
    #         - Outer SW 90-degree South-facade corner pier: P_SW_R = (-15.65, -34.85)
    #           (Wing A runs due East-West facing South; Wing B turns an exact 90.0 degrees due South facing West!)
    #         - E-W South Concrete Parapet Facade runs East from (-15.65, -34.85) to (+35.60, -34.85),
    #           with SE setback return at py_se_cut = -30.65 out to px1 = +40.60!
    # ==========================================================================
    px0, px1 = -27.8, 40.6
    py0 = -34.85
    py1 = 3.2
    py_mid = -13.4
    px_step = 12.4
    px_sw_cut = -20.95
    py_sw_cut = -25.8
    px_sw_corner = -15.65
    py_sw_notch = -29.25
    P_SW_L = Vector((px_sw_cut, py_sw_notch, 0.0))
    P_SW_M = Vector((px_sw_corner, py_sw_notch, 0.0))
    P_SW_R = Vector((px_sw_corner, py0, 0.0))
    px_se_cut = 35.6
    py_se_cut = -30.65

    z_n_decks = (-0.98, 1.46, 3.90)
    z_sw_decks = (0.22, 2.68, 5.10)
    N_LV = 3
    ROOF_IDX = 2

    # 1A. Foundation plinths + rear separation wall + West/SW concrete wing walls
    #     (leave orthogonal 90-deg SW entrance portal P_SW_L..P_SW_M & West-facing bollard bay P_SW_M..P_SW_R open!)
    ab.add_box((px0, py_sw_cut, Z_SK), (px1, py1, z_n_decks[0] - 0.04), M_CDRK, skip_faces=("bottom",))
    ab.add_box((px_step, py0, Z_SK), (px_se_cut, py_mid, z_n_decks[0] - 0.04), M_CDRK, skip_faces=("bottom",))
    ab.add_box((px_se_cut, py_se_cut, Z_SK), (px1, py_mid, z_n_decks[0] - 0.04), M_CDRK, skip_faces=("bottom",))
    # Recessed dark concrete plinth under SW Band 1 (bx = -15.65 .. +5.95) where grass slopes toward central ramp
    ab.add_box((px_sw_corner + 0.16, py0 + 0.04, Z_SK), (5.95, py_mid, z_sw_decks[0] - 0.015), M_CDRK, skip_faces=("bottom",))
    # North separation wall: dark AO interior face below rooftop, bright precast concrete parapet above rooftop!
    ab.add_box((px0, py1 - 0.32, Z_SK), (px1, py1 + 0.04, z_n_decks[ROOF_IDX]), M_ANTH)
    ab.add_box((px0, py1 - 0.32, z_n_decks[ROOF_IDX]), (px1, py1 + 0.04, z_n_decks[ROOF_IDX] + 0.96), M_CONC, uv_scale=3.0)
    ab.add_box((px0 - 0.04, py1 - 0.36, z_n_decks[ROOF_IDX] + 0.96), (px1 + 0.04, py1 + 0.06, z_n_decks[ROOF_IDX] + 1.03), M_GALV)
    ab.add_box((px0, py_sw_cut - 0.25, Z_SK), (px0 + 0.42, py1, z_n_decks[ROOF_IDX] + 0.96), M_CONC, uv_scale=3.0)
    ab.add_box((px0, py_sw_cut - 0.25, Z_SK), (px_sw_cut - 2.6, py_sw_cut + 0.20, z_sw_decks[ROOF_IDX] + 0.96), M_CONC, uv_scale=3.0)

    # 1B. Covered parking decks (dark interior asphalt) & OPEN-AIR ROOFTOP PARKING DECKS (weathered mid-grey concrete/mastic!)
    for li, dz in enumerate(z_n_decks):
        is_roof = (li == ROOF_IDX)
        m_deck = M_ASPH if is_roof else M_RD_ASPH
        ab.add_quad(
            Vector((px0 + 0.18, py_mid, dz)), Vector((px1 - 0.18, py_mid, dz)),
            Vector((px1 - 0.18, py1 - 0.28, dz)), Vector((px0 + 0.18, py1 - 0.28, dz)),
            [(0, 0), ((px1 - px0) / 5.5, 0), ((px1 - px0) / 5.5, (py1 - py_mid) / 5.5), (0, (py1 - py_mid) / 5.5)],
            m_deck,
        )
        if li > 0:
            ab.add_quad(
                Vector((px1 - 0.18, py_mid, dz - 0.24)), Vector((px0 + 0.18, py_mid, dz - 0.24)),
                Vector((px0 + 0.18, py1 - 0.28, dz - 0.24)), Vector((px1 - 0.18, py1 - 0.28, dz - 0.24)),
                [(0, 0), (10, 0), (10, 3), (0, 3)], M_CDRK,
            )
            # Ceiling linear LED luminaires on underside of li==1 and li==2 slabs (lighting UG and 1.OG!)
            for lx_s in range(-22, 36, 9):
                ab.add_box((float(lx_s), -5.6, dz - 0.31), (float(lx_s) + 3.4, -5.35, dz - 0.24), M_GLED)
        if is_roof:
            add_parking_stall_row_ultra(ab, px0 + 1.2, px1 - 6.8, py1 - 0.45, py1 - 5.35, dz, M_ROOF_LINE, M_ROOF_WS, pitch=2.55)
            add_parking_stall_row_ultra(ab, -1.5, px1 - 6.8, py_mid + 0.35, py_mid + 5.15, dz, M_ROOF_LINE, M_ROOF_WS, pitch=2.55)
            for gx_r in (-16.0, -2.0, 12.0, 26.0):
                ab.add_quad(
                    Vector((gx_r - 0.22, -6.2, dz + 0.014)), Vector((gx_r + 0.22, -6.2, dz + 0.014)),
                    Vector((gx_r + 0.22, -5.76, dz + 0.014)), Vector((gx_r - 0.22, -5.76, dz + 0.014)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_GULLY,
                )

    for li, dz in enumerate(z_sw_decks):
        is_roof = (li == ROOF_IDX)
        m_deck = M_ASPH if is_roof else M_RD_ASPH
        # Main E-W SW deck slab strictly EAST of 90-degree notch line px_sw_corner (-15.65 .. +5.95 on EG, -15.65 .. +12.40 on 1.OG & Oberdeck)
        x_sw_1 = 5.95 if li == 0 else px_step
        ab.add_quad(
            Vector((px_sw_corner + 0.14, py0 + 0.18, dz)), Vector((x_sw_1, py0 + 0.18, dz)),
            Vector((x_sw_1, py_mid, dz)), Vector((px_sw_corner + 0.14, py_mid, dz)),
            [(0, 0), ((x_sw_1 - px_sw_corner) / 5.5, 0), ((x_sw_1 - px_sw_corner) / 5.5, (py_mid - py0) / 5.5), (0, (py_mid - py0) / 5.5)],
            m_deck,
        )
        if li == 0:
            # Sunken central-ramp lane floor continuing north from py0 to py_mid at -0.98 m (bx = 5.95 .. 12.4)
            ab.add_quad(
                Vector((5.95, py0 + 0.18, z_n_decks[0])), Vector((px_step, py0 + 0.18, z_n_decks[0])),
                Vector((px_step, py_mid, z_n_decks[0])), Vector((5.95, py_mid, z_n_decks[0])),
                [(0, 0), (1.4, 0), (1.4, 3.6), (0, 3.6)], M_RD_ASPH,
            )
            ab.add_box((5.75, py0 + 0.18, z_n_decks[0]), (6.02, py_mid, z_sw_decks[0] + 0.15), M_CDRK)
        if li > 0:
            # Orthogonal 90-degree L-shaped upper deck return strictly NORTH of py_sw_notch (-29.25 .. -13.40, bx = -20.95 .. -15.65)!
            # ZERO concrete triangles inside the 90-degree SW rectangle (bx < -15.65, by < -29.25)!
            cL = Vector((P_SW_L.x + 0.08, py_sw_notch + 0.16, dz))
            cM = Vector((px_sw_corner + 0.14, py_sw_notch + 0.16, dz))
            nL = Vector((P_SW_L.x + 0.08, py_mid, dz))
            nM = Vector((px_sw_corner + 0.14, py_mid, dz))
            ab.add_quad(cL, cM, nM, nL, [(0, 0), (1.0, 0), (1.0, 3.0), (0, 3.0)], m_deck)
            # Soffit undersides for 1.OG and Oberdeck slabs
            dz_u = dz - 0.24
            ab.add_quad(
                Vector((px_step, py0 + 0.18, dz_u)), Vector((px_sw_corner + 0.14, py0 + 0.18, dz_u)),
                Vector((px_sw_corner + 0.14, py_mid, dz_u)), Vector((px_step, py_mid, dz_u)),
                [(0, 0), (5, 0), (5, 3.6), (0, 3.6)], M_CDRK,
            )
            ab.add_quad(
                Vector((cM.x, cM.y, dz_u)), Vector((cL.x, cL.y, dz_u)),
                Vector((nL.x, nL.y, dz_u)), Vector((nM.x, nM.y, dz_u)),
                [(0, 0), (1, 0), (1, 3), (0, 3)], M_CDRK,
            )
            for lx_s in range(-18, 10, 7):
                ab.add_box((float(lx_s), -24.5, dz - 0.31), (float(lx_s) + 3.0, -24.25, dz - 0.24), M_GLED)
        if is_roof:
            add_parking_stall_row_ultra(ab, px_sw_corner + 0.7, px_step - 0.6, py0 + 0.45, py0 + 5.35, dz, M_ROOF_LINE, M_ROOF_WS, pitch=2.55)
            add_parking_stall_row_ultra(ab, px_sw_cut + 0.8, px_step - 0.6, py_mid - 0.45, py_mid - 5.25, dz, M_ROOF_LINE, M_ROOF_WS, pitch=2.55)
            for gx_r in (-13.5, -4.0, 5.5):
                ab.add_quad(
                    Vector((gx_r - 0.22, -24.2, dz + 0.014)), Vector((gx_r + 0.22, -24.2, dz + 0.014)),
                    Vector((gx_r + 0.22, -23.76, dz + 0.014)), Vector((gx_r - 0.22, -23.76, dz + 0.014)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_GULLY,
                )

    # Western sloped cross-ramp connecting North half UP (+1.20 m) to SW Raised half
    for li in range(N_LV):
        m_deck = M_ASPH if (li == ROOF_IDX) else M_RD_ASPH
        za, zb = z_n_decks[li], z_sw_decks[li]
        ab.add_quad(Vector((px0 + 0.35, py_sw_cut, zb)), Vector((px_sw_cut + 0.1, py_sw_cut, zb)),
                    Vector((px_sw_cut + 0.1, -19.2, zb)), Vector((px0 + 0.35, -19.2, zb)), [(0, 0), (1.5, 0), (1.5, 1.5), (0, 1.5)], m_deck)
        r00, r10 = Vector((px0 + 0.35, -19.2, zb)), Vector((px_sw_cut + 0.1, -19.2, zb))
        r11, r01 = Vector((px_sw_cut + 0.1, -12.2, za)), Vector((px0 + 0.35, -12.2, za))
        ab.add_quad(r00, r10, r11, r01, [(0, 0), (1.5, 0), (1.5, 1.5), (0, 1.5)], m_deck)
        if li > 0:
            ab.add_quad(r10 - Vector((0, 0, 0.24)), r00 - Vector((0, 0, 0.24)),
                        r01 - Vector((0, 0, 0.24)), r11 - Vector((0, 0, 0.24)), [(0, 0), (1, 0), (1, 1), (0, 1)], M_CONC)

    # South-East Half-Decks (sunken lower tier -0.98, 1.OG +1.46, open rooftop +3.90)
    _se_ramp_by_n = -17.7   # wz = -69.2 (south edge of SE internal ramp; matches INT deck cutout)
    _se_ramp_bx_e = 24.6    # wx = 666.3 (top of SE internal ramp)
    for li, dz in enumerate(z_n_decks):
        is_roof = (li == ROOF_IDX)
        m_deck = M_ASPH if is_roof else M_RD_ASPH
        if li == 0:
            # EG full SE slab (underneath ramp)
            ab.add_quad(Vector((px_step, py0 + 0.18, dz)), Vector((px_se_cut, py0 + 0.18, dz)),
                        Vector((px_se_cut, py_mid, dz)), Vector((px_step, py_mid, dz)), [(0, 0), (4.4, 0), (4.4, 3.6), (0, 3.6)], m_deck)
        else:
            # OG1 & Roof SE slab: cut clean ramp channel bx=12.4..24.6, by=-17.5..-13.4 (wz=-69.4..-73.5)
            ab.add_quad(Vector((px_step, py0 + 0.18, dz)), Vector((px_se_cut, py0 + 0.18, dz)),
                        Vector((px_se_cut, _se_ramp_by_n, dz)), Vector((px_step, _se_ramp_by_n, dz)),
                        [(0, 0), (4.4, 0), (4.4, 3.3), (0, 3.3)], m_deck)
            ab.add_quad(Vector((_se_ramp_bx_e, _se_ramp_by_n, dz)), Vector((px_se_cut, _se_ramp_by_n, dz)),
                        Vector((px_se_cut, py_mid, dz)), Vector((_se_ramp_bx_e, py_mid, dz)),
                        [(0, 0), (2.1, 0), (2.1, 0.75), (0, 0.75)], m_deck)
        ab.add_quad(Vector((px_se_cut, py_se_cut, dz)), Vector((px1 - 0.18, py_se_cut, dz)),
                    Vector((px1 - 0.18, py_mid, dz)), Vector((px_se_cut, py_mid, dz)), [(0, 0), (1.0, 0), (1.0, 2.8), (0, 2.8)], m_deck)
        if li > 0:
            if li >= 1:
                # OG1 & Roof soffits both cut cleanly over SE ramp channel bx=12.4..24.6, by=-17.5..-13.4
                ab.add_quad(Vector((px_se_cut, py0 + 0.18, dz - 0.24)), Vector((px_step, py0 + 0.18, dz - 0.24)),
                            Vector((px_step, _se_ramp_by_n, dz - 0.24)), Vector((px_se_cut, _se_ramp_by_n, dz - 0.24)),
                            [(0, 0), (4, 0), (4, 3.3), (0, 3.3)], M_CDRK)
                ab.add_quad(Vector((px_se_cut, _se_ramp_by_n, dz - 0.24)), Vector((_se_ramp_bx_e, _se_ramp_by_n, dz - 0.24)),
                            Vector((_se_ramp_bx_e, py_mid, dz - 0.24)), Vector((px_se_cut, py_mid, dz - 0.24)),
                            [(0, 0), (2, 0), (2, 0.75), (0, 0.75)], M_CDRK)
            for lx_s in (25.2, 31.0):
                ab.add_box((lx_s, -24.5, dz - 0.31), (lx_s + 3.0, -24.25, dz - 0.24), M_GLED)
        if is_roof:
            add_parking_stall_row_ultra(ab, px_step + 0.8, px_se_cut - 0.8, py0 + 0.45, py0 + 5.35, dz, M_ROOF_LINE, M_ROOF_WS, pitch=2.55)
            add_parking_stall_row_ultra(ab, 24.8, px1 - 1.2, py_mid - 0.45, py_mid - 5.25, dz, M_ROOF_LINE, M_ROOF_WS, pitch=2.55)

    # 1C. Central E-W Split-Level Dividing Wall (bright precast concrete panels matching West ramp bay!)
    ab.add_box((px_sw_cut - 0.10, py_mid - 0.24, z_n_decks[0]), (px_step + 0.22, py_mid + 0.24, z_n_decks[ROOF_IDX]), M_CONC, uv_scale=2.8)
    ab.add_box((px_sw_cut - 0.10, py_mid - 0.26, z_n_decks[ROOF_IDX]), (px_step + 0.22, py_mid + 0.26, z_sw_decks[ROOF_IDX] + 0.94), M_CONC, uv_scale=2.8)
    ab.add_box((px_sw_cut - 0.14, py_mid - 0.30, z_sw_decks[ROOF_IDX] + 0.94), (px_step + 0.26, py_mid + 0.30, z_sw_decks[ROOF_IDX] + 1.01), M_GALV)
    ab.add_box((px_step + 0.22, py_mid - 0.20, z_n_decks[ROOF_IDX]), (px1 - 11.5, py_mid + 0.20, z_n_decks[ROOF_IDX] + 0.82), M_CONC, uv_scale=2.8)
    ab.add_box((px_step + 0.22, py_mid - 0.24, z_n_decks[ROOF_IDX] + 0.82), (px1 - 11.5, py_mid + 0.24, z_n_decks[ROOF_IDX] + 0.89), M_GALV)
    # N-S dividing wall at px_step (by=-34.85..-13.4, wz=-52.05..-73.5)
    # Keep SE internal ramp channel by=-17.5..-13.4 (wz=-69.4..-73.5) 100% OPEN!
    eg_sof_bz = z_n_decks[1] - 0.24
    # 1) South segment wz=-52.05..-53.4 (by=py0..-33.5): solid EG..Roof
    ab.add_box((px_step - 0.20, py0, z_n_decks[0]), (px_step + 0.20, -33.5, z_n_decks[ROOF_IDX]), M_CONC)
    # 2) Above EG portal wz=-53.4..-67.4 (by=-33.5..-19.5): soffit at 210.85 up to Roof
    ab.add_box((px_step - 0.20, -33.5, eg_sof_bz), (px_step + 0.20, -19.5, z_n_decks[ROOF_IDX]), M_CONC)
    # 3) Solid segment south of SE ramp channel wz=-67.4..-69.4 (by=-19.5..-17.5): EG..Roof
    ab.add_box((px_step - 0.20, -19.5, z_n_decks[0]), (px_step + 0.20, -17.5, z_n_decks[ROOF_IDX]), M_CONC)
    # (by = -17.5 .. -13.4 / wz = -69.4 .. -73.5 is the OPEN SE Internal Ramp channel!)
    ab.add_box((px_step - 0.22, py0, z_n_decks[ROOF_IDX]), (px_step + 0.22, py_mid, z_sw_decks[ROOF_IDX] + 0.94), M_CONC, uv_scale=2.8)
    ab.add_box((px_step - 0.26, py0, z_sw_decks[ROOF_IDX] + 0.94), (px_step + 0.26, py_mid, z_sw_decks[ROOF_IDX] + 1.01), M_GALV)
    # Rooftop safety bollards flanking ramp opening & stair landings
    for bp_x, bp_y, bp_z in [
        (-20.2, -13.8, z_sw_decks[ROOF_IDX]), (-20.2, -18.8, z_sw_decks[ROOF_IDX]),
        (29.2, -13.4, z_n_decks[ROOF_IDX]), (38.8, -15.2, z_n_decks[ROOF_IDX]),
    ]:
        pb.add_cyl_uv(ab, Vector((bp_x, bp_y, bp_z)), Vector((bp_x, bp_y, bp_z + 0.86)), 0.085, 0.075, 8, M_CDRK)
        pb.add_cyl_uv(ab, Vector((bp_x, bp_y, bp_z + 0.66)), Vector((bp_x, bp_y, bp_z + 0.78)), 0.082, 0.082, 8, M_RED)

    # Sloped internal connecting ramps between split levels (2 half-story climbs: SW[0]->N[1], SW[1]->N[2])
    for li in range(N_LV - 1):
        za, zb = z_sw_decks[li], z_n_decks[li + 1]
        p0, p1 = Vector((12.6, _se_ramp_by_n, za)), Vector((24.6, _se_ramp_by_n, zb))
        p2, p3 = Vector((24.6, py_mid, zb)), Vector((12.6, py_mid, za))
        m_rmp = M_ASPH if (li == N_LV - 2) else M_RD_ASPH
        ab.add_quad(p0, p1, p2, p3, [(0, 0), (2.4, 0), (2.4, 0.8), (0, 0.8)], m_rmp)
    # Clean solid edge walls / guards around the SE internal ramp trench + connector slab
    # (closes under-ramp gaps and eliminates the 0.2m open slot between ramp channel and North/SE decks)
    ab.add_box((5.95, _se_ramp_by_n - 0.24, z_n_decks[0]), (12.62, _se_ramp_by_n, z_sw_decks[0]), M_CONC, uv_scale=2.4, skip_faces=("bottom",))
    ab.add_box((5.95, _se_ramp_by_n - 0.24, z_sw_decks[0]), (12.62, _se_ramp_by_n, z_sw_decks[0] + 0.74), M_CONC, uv_scale=2.4, skip_faces=("bottom",))
    # South & north trench walls x=654.3..666.3 (EG floor -> Roof level) + Roof guards
    ab.add_box((12.60, _se_ramp_by_n - 0.24, z_n_decks[0]), (24.60, _se_ramp_by_n, z_n_decks[ROOF_IDX]),
               M_CONC, uv_scale=2.4, skip_faces=("bottom", "top"))
    ab.add_box((12.60, _se_ramp_by_n - 0.24, z_n_decks[ROOF_IDX]), (24.60, _se_ramp_by_n, z_n_decks[ROOF_IDX] + 0.90),
               M_CONC, uv_scale=2.4)
    ab.add_box((12.60, py_mid, z_n_decks[0]), (24.60, py_mid + 0.24, z_n_decks[ROOF_IDX]),
               M_CONC, uv_scale=2.4, skip_faces=("bottom", "top"))
    ab.add_box((12.60, py_mid, z_n_decks[ROOF_IDX]), (24.60, py_mid + 0.24, z_n_decks[ROOF_IDX] + 0.90),
               M_CONC, uv_scale=2.4)

    # 1D. Clean Precast Concrete Columns (interior structural grid) + SLIM UNIFORM VERTICAL SOUTH-FACADE PIERS (#2 1:1!)
    # Interior structural columns (discrete grid strictly inside the building, NOT the exterior facade)
    col_xs_int = [-10.4, -5.0, 0.2, 5.4, 13.0, 21.2, 29.2, 37.8]
    col_ys_int = [-24.0, -13.4, -5.0, 2.5]
    for cx in col_xs_int:
        for cy in col_ys_int:
            if cx > px_se_cut - 0.4 and cy < py_se_cut:
                continue
            is_sw_col = (cx <= px_step and cy <= py_mid)
            z_top_c = (z_sw_decks[ROOF_IDX] if is_sw_col else z_n_decks[ROOF_IDX]) - 0.04
            z_bot_c = z_sw_decks[0] if is_sw_col else z_n_decks[0]
            ab.add_box((cx - 0.20, cy - 0.20, min(z_bot_c - 0.85, rel_h(cx, cy) - 0.80, rel_rd(cx, cy) - 0.80)), (cx + 0.20, cy + 0.20, z_top_c), M_CONC, uv_scale=2.2)

    # SLIM, UNIFORM VERTICAL CONCRETE PIERS (~0.36 m wide) STRICTLY ALIGNED ACROSS ALL FLOORS
    # along the Parkhaus long South facade (bx = px_sw_corner .. px_se_cut), flush-gridded with
    # the smooth precast white concrete spandrel bands (matching real_2_facade_pillars.png & foto2!)
    facade_pier_xs = [
        px_sw_corner, -11.65, -7.65, -3.65, 0.35, 4.35, px_step,
        16.8, 21.2, 25.6, 30.0, px_se_cut,
    ]
    pier_hw = 0.18  # 0.36 m wide uniform slim vertical concrete piers (#2)
    for cx in facade_pier_xs:
        z_top_pier = 6.02 if cx <= px_step + 0.05 else 4.84
        # Front face flush with spandrel band face (py0 - 0.165 vs py0 - 0.16) -> seamless clean grid
        ab.add_box((cx - pier_hw, py0 - 0.165, Z_SK), (cx + pier_hw, py0 + 0.30, z_top_pier), M_CONC, uv_scale=2.6)
    # Thin vertical galvanized facade rods running down the slim pier grid (1:1 real_2_facade_pillars.png!)
    for rpx in facade_pier_xs[1:-1]:
        z_t_r = 6.04 if rpx <= px_step + 0.05 else 4.86
        z_b_r = 0.96 if (5.6 <= rpx <= 12.6) else -0.85
        pb.add_cyl_uv(ab, Vector((rpx, py0 - 0.20, z_b_r)), Vector((rpx, py0 - 0.20, z_t_r)), 0.028, 0.028, 6, M_GALV)
    # Crisp neutral galvanized pier nose trim on the outer 90-deg SW corner pier P_SW_R
    ab.add_box((px_sw_corner - 0.21, py0 - 0.22, 6.02), (px_sw_corner + 0.21, py0 + 0.34, 6.08), M_GALV)

    # Left jamb pier P_SW_L behind spiral staircase & orthogonal 90-degree inner corner column P_SW_M
    # (with red-and-white diagonal Warnschraffur stripes matching step_632_shot_1 & shot_4!)
    ab.add_box((P_SW_L.x - 0.20, P_SW_L.y - 0.22, Z_SK), (P_SW_L.x + 0.22, P_SW_L.y + 0.34, z_sw_decks[ROOF_IDX] + 0.62), M_CONC, uv_scale=2.2)
    ab.add_box((P_SW_M.x - 0.19, P_SW_M.y - 0.20, Z_SK), (P_SW_M.x + 0.22, P_SW_M.y + 0.28, z_sw_decks[ROOF_IDX] - 0.02), M_CONC, uv_scale=2.2)
    # Red/white diagonal warning bands on South & West faces of inner 90-degree corner column P_SW_M
    for z_ws_base in (0.92, 2.74):
        for si_w in range(6):
            z_w0 = z_ws_base + si_w * 0.11
            z_w1 = z_w0 + 0.11
            m_ws = M_RED if (si_w % 2 == 0) else M_WHT
            # South face (-Y)
            ab.add_quad(
                Vector((P_SW_M.x - 0.18, P_SW_M.y - 0.205, z_w0)),
                Vector((P_SW_M.x + 0.18, P_SW_M.y - 0.205, min(z_ws_base + 0.66, z_w0 + 0.09))),
                Vector((P_SW_M.x + 0.18, P_SW_M.y - 0.205, min(z_ws_base + 0.66, z_w1 + 0.09))),
                Vector((P_SW_M.x - 0.18, P_SW_M.y - 0.205, z_w1)),
                [(0, 0), (1, 0), (1, 1), (0, 1)], m_ws,
            )
            # West face (-X)
            ab.add_quad(
                Vector((P_SW_M.x - 0.195, P_SW_M.y + 0.18, z_w0)),
                Vector((P_SW_M.x - 0.195, P_SW_M.y - 0.18, min(z_ws_base + 0.66, z_w0 + 0.09))),
                Vector((P_SW_M.x - 0.195, P_SW_M.y - 0.18, min(z_ws_base + 0.66, z_w1 + 0.09))),
                Vector((P_SW_M.x - 0.195, P_SW_M.y + 0.18, z_w1)),
                [(0, 0), (1, 0), (1, 1), (0, 1)], m_ws,
            )

    # 1E. Smooth WHITE PRECAST CONCRETE PARAPET BANDS + 3D VERTICAL EXPANSION JOINTS (1:1 compare_01 & step_632_shot_1..4!)
    def add_precast_parapet_run_x(sx0, sx1, y_c, z_bot_p, z_top_p, panel_len=4.0, face_sgn=-1.0):
        ab.add_box((sx0, y_c - 0.16, z_bot_p), (sx1, y_c + 0.18, z_top_p), M_CONC, uv_scale=3.4)
        xj = sx0 + panel_len
        while xj < sx1 - 0.9:
            ab.add_box((xj - 0.024, y_c + face_sgn * 0.172, z_bot_p + 0.02),
                       (xj + 0.024, y_c + face_sgn * 0.140, z_top_p - 0.02), M_CDRK)
            xj += panel_len

    # SW South Facade: EXACTLY 3 WHITE PRECAST CONCRETE BANDS STARTING AT OUTER 90-DEGREE SW CORNER PIER bx = -15.65!
    sw_band_z = [
        (0.02, 1.18, [(px_sw_corner, 5.85)]),
        (2.44, 3.60, [(px_sw_corner, px_step)]),
        (4.86, 6.02, [(px_sw_corner, px_step)]),
    ]
    for li, (zb_p, zt_p, runs) in enumerate(sw_band_z):
        for sx0, sx1 in runs:
            add_precast_parapet_run_x(sx0, sx1, py0, zb_p, zt_p, panel_len=4.0)
            if li == ROOF_IDX:
                ab.add_box((sx0 - 0.04, py0 - 0.20, zt_p), (sx1 + 0.04, py0 + 0.22, zt_p + 0.06), M_GALV)
                ab.add_cyl(Vector((sx0, py0, zt_p + 0.18)), Vector((sx1, py0, zt_p + 0.18)), 0.022, 0.022, 6, M_GALV)

    # TRUE 90-DEGREE ORTHOGONAL L-SHAPED SW ENTRANCE PORTAL BEAMS & DARK STABGELAENDER RAILINGS:
    #   - East-West (South-facing) portal span along y = py_sw_notch (-29.25) from P_SW_L (-20.95) to P_SW_M (-15.65)
    #   - North-South (West-facing) 90-degree return along x = px_sw_corner (-15.65) from P_SW_M (-29.25) to P_SW_R (-34.85)
    # 1) East-West (South-facing) 1.OG portal lintel beam + Stabgelaender + recessed Oberdeck concrete ramp parapet:
    ab.add_box((P_SW_L.x + 0.10, py_sw_notch - 0.16, 2.26), (P_SW_M.x + 0.16, py_sw_notch + 0.22, 2.68), M_CONC, uv_scale=2.4)
    add_stabgelaender_railing(
        ab,
        Vector((P_SW_L.x + 0.22, py_sw_notch - 0.04, 2.68)),
        Vector((P_SW_M.x - 0.24, py_sw_notch - 0.04, 2.68)),
        1.06, M_ANTH, picket_pitch=0.125, n_out_override=Vector((0.0, -1.0, 0.0)),
    )
    ab.add_box((P_SW_L.x + 0.10, py_sw_notch - 0.14, 4.70), (P_SW_M.x + 0.16, py_sw_notch + 0.22, 5.10), M_CONC, uv_scale=2.4)
    add_stabgelaender_railing(
        ab,
        Vector((P_SW_L.x + 0.22, py_sw_notch - 0.04, 5.10)),
        Vector((P_SW_M.x - 0.24, py_sw_notch - 0.04, 5.10)),
        0.98, M_ANTH, picket_pitch=0.125, n_out_override=Vector((0.0, -1.0, 0.0)),
    )
    # Recessed inner upper concrete ramp/parapet beam behind Wing A (1:1 step_632_shot_1 & shot_4!)
    ab.add_box((P_SW_L.x + 0.35, py_sw_notch + 0.85, 5.10), (P_SW_M.x + 1.80, py_sw_notch + 1.22, 5.76), M_CONC, uv_scale=2.8)

    # 2) North-South (90-degree West-facing!) 1.OG & Oberdeck concrete edge beams + Stabgelaender railings along x = px_sw_corner:
    ab.add_box((px_sw_corner - 0.16, py0 + 0.16, 2.30), (px_sw_corner + 0.22, py_sw_notch - 0.16, 2.68), M_CONC, uv_scale=2.4)
    add_stabgelaender_railing(
        ab,
        Vector((px_sw_corner - 0.04, py_sw_notch - 0.24, 2.68)),
        Vector((px_sw_corner - 0.04, py0 + 0.26, 2.68)),
        1.06, M_ANTH, picket_pitch=0.125, n_out_override=Vector((-1.0, 0.0, 0.0)),
    )
    ab.add_box((px_sw_corner - 0.16, py0 + 0.16, 4.70), (px_sw_corner + 0.22, py_sw_notch - 0.16, 5.10), M_CONC, uv_scale=2.4)
    add_stabgelaender_railing(
        ab,
        Vector((px_sw_corner - 0.04, py_sw_notch - 0.24, 5.10)),
        Vector((px_sw_corner - 0.04, py0 + 0.26, 5.10)),
        0.98, M_ANTH, picket_pitch=0.125, n_out_override=Vector((-1.0, 0.0, 0.0)),
    )
    # Recessed inner rooftop split-level parapet behind SW notch
    ab.add_box((-18.5, -25.8, z_sw_decks[ROOF_IDX]), (-11.5, -25.4, 5.96), M_CONC, uv_scale=2.8)

    # SE South Facade (bx = 12.4 .. 35.6): half-story lower D'Humy split-level!
    #   Ground opening (-0.65 .. +1.22 m) + Middle Band A (+1.22 .. +2.38 m) + Top Roof Parapet Band B (+3.66 .. +4.84 m)!
    ab.add_box((12.55, py0 - 0.12, Z_SK), (px_se_cut, py0 + 0.16, -0.58), M_CDRK)
    se_band_z = [
        (1.22, 2.38),
        (3.66, 4.84),
    ]
    for bi, (zb_p, zt_p) in enumerate(se_band_z):
        is_top_se = (bi == 1)
        add_precast_parapet_run_x(px_step, px_se_cut, py0, zb_p, zt_p, panel_len=4.0)
        ab.add_box((px_se_cut, py_se_cut - 0.16, zb_p), (px1, py_se_cut + 0.16, zt_p), M_CONC, uv_scale=3.4)
        if is_top_se:
            ab.add_box((px_step - 0.02, py0 - 0.20, zt_p), (px_se_cut + 0.04, py0 + 0.22, zt_p + 0.06), M_GALV)
            ab.add_cyl(Vector((px_step, py0, zt_p + 0.18)), Vector((px_se_cut, py0, zt_p + 0.18)), 0.022, 0.022, 6, M_GALV)
            ab.add_box((px_se_cut, py_se_cut - 0.20, zt_p), (px1 + 0.04, py_se_cut + 0.20, zt_p + 0.06), M_GALV)
    # Full-height precast concrete corner wall on SE setback return (1:1 step_632_shot_3 far left!)
    ab.add_box((px_se_cut - 0.18, py0 - 0.16, Z_SK), (px_se_cut + 0.18, py_se_cut + 0.16, 3.66), M_CONC, uv_scale=3.2)

    # East Facade (bx = 40.6, 1:1 step_632_shot_3!) & West Facade (bx = -27.8)
    ab.add_box((px1 - 0.14, py_se_cut, Z_SK), (px1 + 0.14, -1.2, -0.62), M_CDRK)
    ab.add_box((px0 - 0.14, py_sw_cut, Z_SK), (px0 + 0.14, py1, 0.18), M_CDRK)
    for bi, (zb_p, zt_p) in enumerate(se_band_z):
        is_top_ew = (bi == 1)
        if not is_top_ew:
            ab.add_box((px1 - 0.16, py_se_cut, zb_p), (px1 + 0.16, -1.2, zt_p), M_CONC, uv_scale=3.4)
        else:
            # Stepped-up left corner roof parapet south of East stair landing + main East roof parapet (step_632_shot_3!)
            ab.add_box((px1 - 0.16, py_se_cut, zb_p), (px1 + 0.16, -17.6, zt_p + 0.34), M_CONC, uv_scale=3.4)
            ab.add_box((px1 - 0.20, py_se_cut, zt_p + 0.34), (px1 + 0.20, -17.6, zt_p + 0.40), M_GALV)
            ab.add_box((px1 - 0.16, -14.8, zb_p), (px1 + 0.16, -1.2, zt_p), M_CONC, uv_scale=3.4)
            ab.add_box((px1 - 0.20, -14.8, zt_p), (px1 + 0.20, -1.2, zt_p + 0.06), M_GALV)
        ab.add_box((px0 - 0.16, py_sw_cut, zb_p), (px0 + 0.16, py1, zt_p), M_CONC, uv_scale=3.4)
        if is_top_ew:
            ab.add_box((px0 - 0.20, py_sw_cut, zt_p), (px0 + 0.20, py1, zt_p + 0.06), M_GALV)

    for dpx in (-15.35, -7.8, 0.4, 17.5, 26.2, 34.4):
        z_t_p = 6.05 if dpx <= px_step else 4.88
        z_b_p = 1.00 if (5.6 <= dpx <= 12.6) else -1.35
        z_b_p = min(z_b_p, -2.40)
        pb.add_cyl_uv(ab, Vector((dpx, py0 - 0.20, z_b_p)), Vector((dpx, py0 - 0.20, z_t_p)), 0.038, 0.038, 6, M_GALV)
    for fpx in (12.2, 35.4):
        z_base_fp = 6.05 if fpx <= px_step else 4.88
        pb.add_cyl_uv(ab, Vector((fpx, py0 - 0.18, z_base_fp - 0.4)), Vector((fpx, py0 - 0.18, z_base_fp + 2.65)), 0.030, 0.016, 6, M_GALV)

    # 1F. SOUTH-CENTRAL SLOPED ACCESS RAMP (bx = 6.0 .. 12.4) INTO SUNKEN LOWER DECK (-0.98 m, TRUE 1.8m CLEARANCE!)
    rx0, rx1 = 6.0, 12.4
    ry_in, ry_out = py0 + 1.2, -42.8
    z_rin = z_n_decks[0]
    z_rout = rel_rd(0.5 * (rx0 + rx1), ry_out) + 0.018
    n_rseg = 6
    for si in range(n_rseg):
        t0, t1 = si / float(n_rseg), (si + 1) / float(n_rseg)
        ya = ry_out * (1.0 - t0) + ry_in * t0
        yb = ry_out * (1.0 - t1) + ry_in * t1
        za = z_rout * (1.0 - t0) + z_rin * t0
        zb = z_rout * (1.0 - t1) + z_rin * t1
        ab.add_quad(Vector((rx0, ya, za)), Vector((rx1, ya, za)), Vector((rx1, yb, zb)), Vector((rx0, yb, zb)),
                    [(0, t0 * 2.6), (1.8, t0 * 2.6), (1.8, t1 * 2.6), (0, t1 * 2.6)], M_HPAV)
        xm_r = 0.5 * (rx0 + rx1)
        ab.add_quad(Vector((xm_r - 0.05, ya, za + 0.024)), Vector((xm_r + 0.05, ya, za + 0.024)),
                    Vector((xm_r + 0.05, yb, zb + 0.024)), Vector((xm_r - 0.05, yb, zb + 0.024)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHT)
        for wx_w in (rx0 - 0.22, rx1 + 0.22):
            ha, hb = 0.14 + t0 * 1.05, 0.14 + t1 * 1.05
            w_l, w_r = wx_w - 0.18, wx_w + 0.18
            ab.add_quad(Vector((w_l, ya, za + ha)), Vector((w_r, ya, za + ha)),
                        Vector((w_r, yb, zb + hb)), Vector((w_l, yb, zb + hb)), [(0, 0), (1, 0), (1, 1), (0, 1)], M_CONC)
            ab.add_quad(Vector((w_r, ya, Z_SK)), Vector((w_r, yb, Z_SK)),
                        Vector((w_r, yb, zb + hb)), Vector((w_r, ya, za + ha)), [(0, 0), (1, 0), (1, 1), (0, 1)], M_CONC)
            ab.add_quad(Vector((w_l, yb, Z_SK)), Vector((w_l, ya, Z_SK)),
                        Vector((w_l, ya, za + ha)), Vector((w_l, yb, zb + hb)), [(0, 0), (1, 0), (1, 1), (0, 1)], M_CONC)
    # Cast-iron drainage channel grate across ramp portal entrance
    ab.add_quad(Vector((rx0 + 0.1, py0 - 0.45, z_rin + 0.024)), Vector((rx1 - 0.1, py0 - 0.45, z_rin + 0.024)),
                Vector((rx1 - 0.1, py0 - 0.05, z_rin + 0.024)), Vector((rx0 + 0.1, py0 - 0.05, z_rin + 0.024)),
                [(0, 0), (10, 0), (10, 1), (0, 1)], M_GULLY)

    # Ramp portal jambs + TRUE 1.8m clearance white concrete lintel (+0.96..+1.70 m above -0.98 m floor!) + guardrail
    ab.add_box((rx0 - 0.50, py0 - 0.22, Z_SK), (rx0, py0 + 0.40, 2.46), M_CONC, uv_scale=2.4)
    ab.add_box((rx1, py0 - 0.22, Z_SK), (rx1 + 0.45, py0 + 0.40, 2.40), M_CONC, uv_scale=2.4)
    ab.add_box((rx0 - 0.15, py0 - 0.20, 0.96), (rx1 + 0.15, py0 + 0.35, 1.70), M_CONC, uv_scale=2.4)
    ab.add_cyl(Vector((rx0, py0 - 0.08, 1.88)), Vector((rx1, py0 - 0.08, 1.88)), 0.022, 0.022, 6, M_GALV)
    for rx_p in (rx0 + 0.8, rx0 + 2.4, rx0 + 4.0, rx0 + 5.6):
        pb.add_cyl_uv(ab, Vector((rx_p, py0 - 0.08, 1.70)), Vector((rx_p, py0 - 0.08, 1.90)), 0.014, 0.014, 5, M_GALV)
    # Ivy bush cluster draping left ramp retaining wall corner (1:1 step_632_shot_2!)
    z5h.add_organic_trimmed_hedge_full(
        ab.bm, ab.uv, (4.4, py0 - 0.65), (5.85, py0 - 0.35), rel_h,
        width=1.10, height=1.35, core_mat_idx=M_HCORE, leaf_mat_idx=M_HLEAF, seed=5117, leaf_card_size=0.42,
    )

    sp_x, sp_y = rx1 + 0.85, -38.4
    sp_z = max(rel_h(sp_x, sp_y), z_rout + 0.22)
    sp_z_bot = min(rel_rd(sp_x, sp_y), rel_h(sp_x, sp_y)) - 0.90
    pb.add_cyl_uv(ab, Vector((sp_x, sp_y, sp_z_bot)), Vector((sp_x, sp_y, sp_z + 2.75)), 0.036, 0.036, 8, M_GALV)
    ab.add_box((sp_x - 0.33, sp_y - 0.02, sp_z + 1.96), (sp_x + 0.33, sp_y + 0.03, sp_z + 2.62), M_GALV)
    pb.add_uv_quad(ab, (sp_x - 0.32, sp_y - 0.032, sp_z + 1.97), (sp_x + 0.32, sp_y - 0.032, sp_z + 1.97),
                   (sp_x + 0.32, sp_y - 0.032, sp_z + 2.61), (sp_x - 0.32, sp_y - 0.032, sp_z + 2.61), UV_SIGN_18M, M_RSGN)
    ab.add_box((sp_x - 0.30, sp_y - 0.02, sp_z + 1.18), (sp_x + 0.30, sp_y + 0.03, sp_z + 1.88), M_GALV)
    pb.add_uv_quad(ab, (sp_x - 0.29, sp_y - 0.032, sp_z + 1.19), (sp_x + 0.29, sp_y - 0.032, sp_z + 1.19),
                   (sp_x + 0.29, sp_y - 0.032, sp_z + 1.87), (sp_x - 0.29, sp_y - 0.032, sp_z + 1.87), UV_SIGN_2STD, M_RSGN)
    lp_x, lp_y = rx0 - 1.15, -38.4
    lp_z = max(rel_h(lp_x, lp_y), z_rout + 0.22)
    lp_z_bot = min(rel_rd(lp_x, lp_y), rel_h(lp_x, lp_y)) - 0.90
    pb.add_cyl_uv(ab, Vector((lp_x, lp_y, lp_z_bot)), Vector((lp_x, lp_y, lp_z + 2.25)), 0.034, 0.034, 8, M_GALV)
    ab.add_box((lp_x - 0.30, lp_y - 0.02, lp_z + 1.58), (lp_x + 0.30, lp_y + 0.02, lp_z + 2.12), M_GALV)

    # 1G. SW CORNER HORIZONTAL WHITE SHEAR WALL + SPIRAL STAIRCASE + UFO MAST + V-ANGLED TRELLISES!
    # Comments #0, #2 & #3: 100% HORIZONTAL top edge in 3D (z_top = 8.85 m constant at both ends!).
    # Generous bare white stucco wall visible to the LEFT (~42% of visible wall width) AND noticeably
    # ABOVE (~25% higher on the left) the compact 3-bay steel trellis (#0 1:1 real_0_left_trellis_wall.png!).
    sw_wx0, sw_wx1 = -29.45, -23.55
    sw_wy_n, sw_wy_s = -29.85, -31.05
    z_sw_wall_top = 8.65
    z_sw_gnd = rel_rd(-22.8, -38.0) + 0.04
    w_p0b = Vector((sw_wx0, sw_wy_s, Z_SK))
    w_p1b = Vector((sw_wx1, sw_wy_n, Z_SK))
    w_p1t = Vector((sw_wx1, sw_wy_n, z_sw_wall_top))
    w_p0t = Vector((sw_wx0, sw_wy_s, z_sw_wall_top))
    ab.add_quad(w_p0b, w_p1b, w_p1t, w_p0t, [(0, 0), (2.6, 0), (2.6, 2.8), (0, 2.8)], M_WPLST)
    ab.add_quad(w_p1b + Vector((0, 0.42, 0)), w_p0b + Vector((0, 0.42, 0)),
                w_p0t + Vector((0, 0.42, 0)), w_p1t + Vector((0, 0.42, 0)), [(0, 0), (2.6, 0), (2.6, 2.8), (0, 2.8)], M_WPLST)
    ab.add_quad(w_p0t, w_p1t, w_p1t + Vector((0, 0.42, 0)), w_p0t + Vector((0, 0.42, 0)), [(0, 0), (2.6, 0), (2.6, 0.2), (0, 0.2)], M_GALV)
    ab.add_box((sw_wx0, sw_wy_s, Z_SK), (sw_wx0 + 0.42, -25.4, z_sw_wall_top), M_WPLST, uv_scale=3.0)
    ab.add_box((sw_wx1 - 0.36, sw_wy_n, Z_SK), (sw_wx1 + 0.06, -25.6, z_sw_wall_top), M_WPLST, uv_scale=3.0)
    # Orange-red utility/kiosk container west of spiral stair (1:1 step_338 sat #20, clear of c1!)
    z_cont = plaza_grass_z(-29.8, -36.5) + 0.02
    ab.add_box((-31.4, -39.8, z_cont - 0.25), (-28.5, -33.6, z_cont + 0.08), M_CONC)
    ab.add_box((-31.15, -39.4, z_cont + 0.08), (-28.75, -33.9, z_cont + 2.48), M_CONT_ORG)
    ab.add_box((-31.22, -39.48, z_cont + 2.44), (-28.68, -33.82, z_cont + 2.58), M_CONT_ORG)
    ab.add_box((-31.24, -39.50, z_cont + 2.42), (-31.14, -33.80, z_cont + 2.60), M_WHT)

    # Helical galvanized steel spiral escape staircase (#5 & #6: clean permanent base w/ ZERO Bauzaun fence,
    # dense vertical baluster pickets on every tread, and clean tangential East landing bridges into 1.OG & Oberdeck!)
    sx_tw, sy_tw = -22.8, -30.4
    z_ufo = 11.55
    pb.add_cyl_uv(ab, Vector((sx_tw, sy_tw, Z_SK)), Vector((sx_tw, sy_tw, z_ufo + 0.92)), 0.23, 0.175, 14, M_GALV)
    # Permanent flush circular concrete pad & bolted galvanized mast base flange (#6)
    pb.add_cyl_uv(ab, Vector((sx_tw, sy_tw, Z_SK)), Vector((sx_tw, sy_tw, z_sw_gnd + 0.045)), 1.90, 1.88, 20, M_RAMP_SLAB)
    pb.add_cyl_uv(ab, Vector((sx_tw, sy_tw, z_sw_gnd + 0.045)), Vector((sx_tw, sy_tw, z_sw_gnd + 0.11)), 0.36, 0.34, 14, M_GALV)

    n_steps = 35
    z_st0, z_st1 = z_sw_gnd + 0.055, z_sw_decks[ROOF_IDX] + 0.02
    r_st_in, r_st_out = 0.24, 1.80
    # Crisp permanent concrete lawn-edging curb along west edge of herringbone apron (#6)
    ab.add_box((-25.30, -42.85, Z_SK), (-25.16, -31.80, z_sw_gnd + 0.025), M_CONC)
    a_start_st = -1.80 * math.pi
    a_span_st = 3.84 * math.pi  # ends at +2.04*pi (+7.2 deg = East into landing bridge!)
    prev_rail = None
    prev_outer = None
    for si in range(n_steps):
        t_s = si / float(n_steps - 1)
        a0 = a_start_st + t_s * a_span_st
        a1 = a0 + (a_span_st / float(n_steps)) * 1.15
        zs_step = z_st0 + t_s * (z_st1 - z_st0)
        p_i0 = Vector((sx_tw + math.cos(a0) * r_st_in,  sy_tw + math.sin(a0) * r_st_in,  zs_step))
        p_o0 = Vector((sx_tw + math.cos(a0) * r_st_out, sy_tw + math.sin(a0) * r_st_out, zs_step))
        p_o1 = Vector((sx_tw + math.cos(a1) * r_st_out, sy_tw + math.sin(a1) * r_st_out, zs_step))
        p_i1 = Vector((sx_tw + math.cos(a1) * r_st_in,  sy_tw + math.sin(a1) * r_st_in,  zs_step))
        ab.add_quad(p_i0, p_o0, p_o1, p_i1, [(0, 0), (1, 0), (1, 1), (0, 1)], M_GALV)
        ab.add_quad(p_i1 - Vector((0, 0, 0.03)), p_o1 - Vector((0, 0, 0.03)),
                    p_o0 - Vector((0, 0, 0.03)), p_i0 - Vector((0, 0, 0.03)), [(0, 0), (1, 0), (1, 1), (0, 1)], M_ANTH)
        ab.add_quad(p_o0, p_o1, p_o1 - Vector((0, 0, 0.12)), p_o0 - Vector((0, 0, 0.12)), [(0, 0), (1, 0), (1, 1), (0, 1)], M_GALV)
        if si == 0:
            ab.add_quad(p_i0, p_o0, Vector((p_o0.x, p_o0.y, z_sw_gnd + 0.01)), Vector((p_i0.x, p_i0.y, z_sw_gnd + 0.01)),
                        [(0, 0), (1, 0), (1, 1), (0, 1)], M_GALV)
        # Two crisp vertical galvanized baluster pickets per tread (~16 cm pitch, 1:1 real photo #5!)
        for sub_b in (0.0, 0.5):
            if si == n_steps - 1 and sub_b > 0.1:
                continue
            ab_ang = a0 + sub_b * (a_span_st / float(n_steps - 1))
            zb_ang = zs_step + sub_b * ((z_st1 - z_st0) / float(n_steps - 1))
            pb_bot = Vector((sx_tw + math.cos(ab_ang) * (r_st_out - 0.03), sy_tw + math.sin(ab_ang) * (r_st_out - 0.03), zb_ang - 0.04))
            pb_top = Vector((sx_tw + math.cos(ab_ang) * (r_st_out - 0.03), sy_tw + math.sin(ab_ang) * (r_st_out - 0.03), zb_ang + 1.04))
            pb.add_cyl_uv(ab, pb_bot, pb_top, 0.011, 0.011, 4, M_GALV)
        rail_pt = Vector((sx_tw + math.cos(a0) * (r_st_out - 0.03), sy_tw + math.sin(a0) * (r_st_out - 0.03), zs_step + 1.04))
        if prev_rail is not None:
            pb.add_cyl_uv(ab, prev_rail, rail_pt, 0.025, 0.025, 6, M_GALV)
            if prev_outer is not None:
                pb.add_cyl_uv(ab, prev_outer - Vector((0, 0, 0.05)), p_o0 - Vector((0, 0, 0.05)), 0.024, 0.024, 5, M_GALV)
        prev_rail = rail_pt
        prev_outer = p_o0

    # Clean horizontal galvanized landing bridges at 1.OG (+2.68 m) and Oberdeck (+5.10 m) starting OUTSIDE
    # the spiral radius (bx >= sx_tw + r_st_out - 0.04) with vertical-picket Stabgelaender so ZERO rail bars cross! (#5)
    br_x1 = P_SW_L.x + 0.34
    for li_b, dz_b in enumerate(z_sw_decks[1:]):
        by_b0 = sy_tw - 0.08 if li_b == 1 else sy_tw + 0.15
        by_b1 = P_SW_L.y + 1.06
        ab.add_box((sx_tw + 0.32, by_b0, dz_b - 0.13), (br_x1, by_b1, dz_b + 0.02), M_GALV)
        add_stabgelaender_railing(
            ab,
            Vector((sx_tw + r_st_out - 0.03, by_b0 + 0.03, dz_b + 0.02)),
            Vector((br_x1 - 0.06, by_b0 + 0.03, dz_b + 0.02)),
            1.02, M_GALV, picket_pitch=0.14, n_out_override=Vector((0.0, -1.0, 0.0)),
        )
        add_stabgelaender_railing(
            ab,
            Vector((sx_tw + r_st_out - 0.03, by_b1 - 0.03, dz_b + 0.02)),
            Vector((br_x1 - 0.06, by_b1 - 0.03, dz_b + 0.02)),
            1.02, M_GALV, picket_pitch=0.14, n_out_override=Vector((0.0, 1.0, 0.0)),
        )

    # Iconic futuristic UFO high-mast floodlight head (#4: 1:1 step_632_shot_1_parkhaus_foto1.png!):
    #   - Slightly tilted (~5 deg toward SE ramp plaza) shallow metallic reflector saucer:
    #     TRUE SOLID DOWNWARD-FACING dark grey-slate segmented underside (visible from c1!) +
    #     UPWARD-FACING gleaming satin-silver rim & upper dome (visible from c2!),
    #     8 crisp proud satin-silver radial structural T-ribs + 8 tapered perimeter spikes + top lightning finial!
    #   - Around mast neck underneath: galvanized collar ring + 5 angled satin-silver rectangular
    #     asymmetric floodlight projector housings w/ bright glass lenses, U-yoke brackets & diagonal struts!
    ufo_tilt_x = math.radians(-5.0)
    ufo_tilt_y = math.radians(-4.0)
    ca_ux, sa_ux = math.cos(ufo_tilt_x), math.sin(ufo_tilt_x)
    ca_uy, sa_uy = math.cos(ufo_tilt_y), math.sin(ufo_tilt_y)

    def _ufo_pt(lx, ly, lz):
        y1 = ly * ca_ux - lz * sa_ux
        z1 = ly * sa_ux + lz * ca_ux
        x2 = lx * ca_uy + z1 * sa_uy
        z2 = -lx * sa_uy + z1 * ca_uy
        return Vector((sx_tw + x2, sy_tw + y1, z_ufo + z2))

    n_uf = 24
    # 1) Downward-facing (-Z normal!) dark graphite-slate reflector dish underside + bright silver outer rim
    under_rings = [
        (0.20, -0.32, M_ALU_SATIN),
        (0.46, -0.16, M_SAUC),
        (1.36,  0.14, M_SAUC),
        (2.12,  0.37, M_SAUC),
        (2.32,  0.44, M_ALU_SATIN),
    ]
    for pi_u in range(len(under_rings) - 1):
        r0_u, z0_u, _ = under_rings[pi_u]
        r1_u, z1_u, m_seg_u = under_rings[pi_u + 1]
        for si_u in range(n_uf):
            a0_u = 2.0 * math.pi * si_u / float(n_uf)
            a1_u = 2.0 * math.pi * (si_u + 1) / float(n_uf)
            q0 = _ufo_pt(math.cos(a0_u) * r0_u, math.sin(a0_u) * r0_u, z0_u)
            q1 = _ufo_pt(math.cos(a1_u) * r0_u, math.sin(a1_u) * r0_u, z0_u)
            q2 = _ufo_pt(math.cos(a1_u) * r1_u, math.sin(a1_u) * r1_u, z1_u)
            q3 = _ufo_pt(math.cos(a0_u) * r1_u, math.sin(a0_u) * r1_u, z1_u)
            # Winding (q0, q1, q2, q3) has normal pointing strictly DOWNWARD (-Z) toward c1!
            ab.add_quad(q0, q1, q2, q3, [(0, 0), (1, 0), (1, 1), (0, 1)], m_seg_u)

    # 2) Outer rim vertical edge & Upward-facing (+Z normal!) satin-silver upper saucer dome (for c2 aerial!)
    upper_rings = [
        (2.32, 0.44),
        (2.26, 0.53),
        (1.42, 0.72),
        (0.42, 0.86),
        (0.03, 0.90),
    ]
    for pi_u in range(len(upper_rings) - 1):
        r0_u, z0_u = upper_rings[pi_u]
        r1_u, z1_u = upper_rings[pi_u + 1]
        for si_u in range(n_uf):
            a0_u = 2.0 * math.pi * si_u / float(n_uf)
            a1_u = 2.0 * math.pi * (si_u + 1) / float(n_uf)
            q0 = _ufo_pt(math.cos(a0_u) * r0_u, math.sin(a0_u) * r0_u, z0_u)
            q1 = _ufo_pt(math.cos(a1_u) * r0_u, math.sin(a1_u) * r0_u, z0_u)
            q2 = _ufo_pt(math.cos(a1_u) * r1_u, math.sin(a1_u) * r1_u, z1_u)
            q3 = _ufo_pt(math.cos(a0_u) * r1_u, math.sin(a0_u) * r1_u, z1_u)
            ab.add_quad(q0, q1, q2, q3, [(0, 0), (1, 0), (1, 1), (0, 1)], M_ALU_SATIN)
    # Central top vertical corona/lightning spike
    pb.add_cyl_uv(ab, _ufo_pt(0.0, 0.0, 0.88), _ufo_pt(0.0, 0.0, 1.74), 0.022, 0.006, 6, M_ALU_SATIN)

    # 8 crisp bright satin-silver radial structural ribs across dark underside + 8 perimeter spikes
    for ri_u in range(8):
        au = ri_u * (2.0 * math.pi / 8.0) + math.radians(12.0)
        ca_r, sa_r = math.cos(au), math.sin(au)
        p_hub_u = _ufo_pt(ca_r * 0.22, sa_r * 0.22, -0.35)
        p_mid_u = _ufo_pt(ca_r * 1.35, sa_r * 1.35, 0.08)
        p_rim_u = _ufo_pt(ca_r * 2.30, sa_r * 2.30, 0.41)
        p_tip_u = _ufo_pt(ca_r * 3.12, sa_r * 3.12, 0.58)
        add_steel_bar(ab, p_hub_u, p_mid_u, Vector((0.0, 0.0, -1.0)), 0.052, 0.075, M_ALU_SATIN)
        add_steel_bar(ab, p_mid_u, p_rim_u, Vector((0.0, 0.0, -1.0)), 0.045, 0.064, M_ALU_SATIN)
        pb.add_cyl_uv(ab, p_rim_u, p_tip_u, 0.028, 0.007, 6, M_ALU_SATIN)
        if ri_u % 2 == 0:
            p_neck_s = Vector((sx_tw + ca_r * 0.21, sy_tw + sa_r * 0.21, z_ufo - 1.50))
            pb.add_cyl_uv(ab, p_neck_s, p_mid_u, 0.024, 0.020, 6, M_ALU_SATIN)

    # Mast-neck satin-silver conical shroud + mounting collar rings + 5 silver-grey die-cast floodlight projectors (#4)!
    pb.add_cyl_uv(ab, Vector((sx_tw, sy_tw, z_ufo - 1.54)), Vector((sx_tw, sy_tw, z_ufo - 0.36)), 0.24, 0.38, 14, M_ALU_SATIN)
    for z_col_r in (z_ufo - 1.50, z_ufo - 0.94):
        pb.add_cyl_uv(ab, Vector((sx_tw, sy_tw, z_col_r - 0.05)), Vector((sx_tw, sy_tw, z_col_r + 0.05)), 0.30, 0.30, 14, M_ALU_SATIN)
    for pi_f in range(5):
        af = pi_f * (2.0 * math.pi / 5.0) + math.radians(24.0)
        r_dir = Vector((math.cos(af), math.sin(af), 0.0))
        t_dir = Vector((-math.sin(af), math.cos(af), 0.0))
        p_brk0 = Vector((sx_tw, sy_tw, z_ufo - 1.18)) + r_dir * 0.28
        p_brk1 = Vector((sx_tw, sy_tw, z_ufo - 0.96)) + r_dir * 0.60
        add_steel_bar(ab, p_brk0, p_brk1, Vector((0.0, 0.0, 1.0)), 0.058, 0.040, M_ALU_SATIN)
        for sgn_y in (-1.0, 1.0):
            py_a = p_brk1 + t_dir * (sgn_y * 0.22)
            add_steel_bar(ab, p_brk1, py_a, Vector((0.0, 0.0, 1.0)), 0.030, 0.030, M_ALU_SATIN)
            add_steel_bar(ab, py_a, py_a + r_dir * 0.08 + Vector((0.0, 0.0, 0.13)), t_dir, 0.028, 0.028, M_ALU_SATIN)
        p_hc = p_brk1 + r_dir * 0.10 + Vector((0.0, 0.0, 0.15))
        u_aim = (-r_dir * 0.50 + Vector((0.0, 0.0, 0.86))).normalized()
        v_len = (r_dir * 0.86 + Vector((0.0, 0.0, 0.50))).normalized()
        hw_p, hl_p, hd_p = 0.20, 0.25, 0.088
        c00 = p_hc - t_dir * hw_p - v_len * hl_p - u_aim * hd_p
        c10 = p_hc + t_dir * hw_p - v_len * hl_p - u_aim * hd_p
        c11 = p_hc + t_dir * hw_p + v_len * hl_p - u_aim * hd_p
        c01 = p_hc - t_dir * hw_p + v_len * hl_p - u_aim * hd_p
        f00 = c00 + u_aim * (2.0 * hd_p)
        f10 = c10 + u_aim * (2.0 * hd_p)
        f11 = c11 + u_aim * (2.0 * hd_p)
        f01 = c01 + u_aim * (2.0 * hd_p)
        uv1 = [(0, 0), (1, 0), (1, 1), (0, 1)]
        ab.add_quad(c10, c00, c01, c11, uv1, M_ALU_SATIN)
        ab.add_quad(c00, c10, f10, f00, uv1, M_ALU_SATIN)
        ab.add_quad(c10, c11, f11, f10, uv1, M_ALU_SATIN)
        ab.add_quad(c11, c01, f01, f11, uv1, M_ALU_SATIN)
        ab.add_quad(c01, c00, f00, f01, uv1, M_ALU_SATIN)
        ab.add_quad(f00, f10, f11, f01, uv1, M_ALU_SATIN)
        l00 = p_hc - t_dir * (hw_p * 0.82) - v_len * (hl_p * 0.82) + u_aim * (hd_p + 0.006)
        l10 = p_hc + t_dir * (hw_p * 0.82) - v_len * (hl_p * 0.82) + u_aim * (hd_p + 0.006)
        l11 = p_hc + t_dir * (hw_p * 0.82) + v_len * (hl_p * 0.82) + u_aim * (hd_p + 0.006)
        l01 = p_hc - t_dir * (hw_p * 0.82) + v_len * (hl_p * 0.82) + u_aim * (hd_p + 0.006)
        ab.add_quad(l00, l10, l11, l01, uv1, M_PROJ_LENS)

    # Deep shadowed interior back & side walls for the SW entrance ramp channel
    # (only along the exterior approach z=-57.5..-61.1; interior connector x=620.85..626.05 is 100% open)
    ab.add_box((-21.35, py_sw_notch - 0.15, Z_SK), (-20.85, py_sw_cut + 0.05, z_sw_decks[1] - 0.22), M_CDRK)
    # West exterior facade wall of SW bay / ramp canyon along x=626.05 for z=-52.05..-61.1
    # (stops cleanly at the SW ramp portal z=-61.1 so connector <-> SW-EG stays open!)
    ab.add_box((px_sw_corner - 0.23, py0 + 0.02, Z_SK), (px_sw_corner + 0.08, py_sw_cut + 0.05, z_sw_decks[1] - 0.24), M_CONC, uv_scale=2.8)

    # ==========================================================================
    # TRUE 90-DEGREE ORTHOGONAL SW ENTRANCE RAMP, HERRINGBONE DRIVEWAY, ACO KASTENRINNE,
    # SMOOTH LIGHT-GREY BRUSHED CONCRETE RAMP SLAB, & 2 N-S BOLLARDS UNDER WEST-FACING WING B
    # (1:1 step_632_shot_1_parkhaus_foto1.png + step_632_shot_4_parkhaus_foto5.png + step_338_shot_1_sat_zob_parkhaus_95m.png!)
    # ==========================================================================
    drv_x0 = -25.18
    drv_y_throat, drv_y_south, drv_y_seam = -44.28, -42.86, -35.22
    chan_w = 0.24  # 24 cm dark cast-iron ACO Kastenrinne slotted grate
    lip_w = 0.065  # 6.5 cm concrete edging cheek lips

    def _drv_x_right(_by_q):
        """Orthogonal N-S right edge of SW approach driveway aligned straight North into outer 90-deg corner P_SW_R!"""
        return px_sw_corner

    def _sw_drv_z(bx_q, by_q):
        if by_q <= drv_y_throat + 0.06:
            return _clamp_road_rel(bx_q, by_q, rel_rd(bx_q, by_q) + 0.012, 0.016)
        if by_q <= drv_y_south:
            return _clamp_road_rel(bx_q, by_q, rel_rd(bx_q, by_q) + 0.026, 0.016)
        # Stay cleanly +2.5..+3.5 cm above zob_plaza_ground's crowned SW apron (+0.364..+0.395) -> 0 Z-fight!
        zg = plaza_grass_z(bx_q, by_q) + 0.032
        t_up = max(0.0, min(1.0, (by_q - drv_y_south) / max(1e-4, (-39.0 - drv_y_south))))
        z_crown = 0.376 + 0.036 * t_up - 0.005 * max(0.0, by_q - (-39.0))
        z_base = max(zg, z_crown)
        ts = max(0.0, min(1.0, (-41.55 - by_q) / (-41.55 - drv_y_south)))
        z_south = rel_rd(bx_q, drv_y_south) + 0.026
        return _clamp_road_rel(bx_q, by_q, z_base * (1.0 - ts) + z_south * ts, 0.016)

    # Uninterrupted herringbone ramp apron south of the ACO Kastenrinne (by = -44.28 .. -35.285)
    drv_ys = [drv_y_throat, drv_y_throat + 0.14, -43.50, -42.86, -41.10, -39.20, -37.25, drv_y_seam - lip_w]
    n_xdiv = 7
    uv_hp = 0.52
    for iy_d in range(len(drv_ys) - 1):
        ya, yb = drv_ys[iy_d], drv_ys[iy_d + 1]
        xr_a, xr_b = _drv_x_right(ya), _drv_x_right(yb)
        for ix_d in range(n_xdiv):
            u0, u1 = ix_d / float(n_xdiv), (ix_d + 1) / float(n_xdiv)
            xa0 = drv_x0 + (xr_a - drv_x0) * u0
            xa1 = drv_x0 + (xr_a - drv_x0) * u1
            xb1 = drv_x0 + (xr_b - drv_x0) * u1
            xb0 = drv_x0 + (xr_b - drv_x0) * u0
            p00 = Vector((xa0, ya, _sw_drv_z(xa0, ya)))
            p10 = Vector((xa1, ya, _sw_drv_z(xa1, ya)))
            p11 = Vector((xb1, yb, _sw_drv_z(xb1, yb)))
            p01 = Vector((xb0, yb, _sw_drv_z(xb0, yb)))
            ab.add_quad(
                p00, p10, p11, p01,
                [(xa0 * uv_hp, ya * uv_hp), (xa1 * uv_hp, ya * uv_hp),
                 (xb1 * uv_hp, yb * uv_hp), (xb0 * uv_hp, yb * uv_hp)],
                M_HPAV,
            )
        if yb <= drv_y_south + 0.02:
            ab.add_quad(Vector((drv_x0 - 0.06, ya, rel_rd(drv_x0, ya) + 0.007)),
                        Vector((drv_x0, ya, _sw_drv_z(drv_x0, ya))),
                        Vector((drv_x0, yb, _sw_drv_z(drv_x0, yb))),
                        Vector((drv_x0 - 0.06, yb, rel_rd(drv_x0, yb) + 0.007)),
                        [(0, 0), (0.1, 0), (0.1, 0.5), (0, 0.5)], M_HPAV)
            ab.add_quad(Vector((xr_a, ya, _sw_drv_z(xr_a, ya))),
                        Vector((xr_a + 0.06, ya, rel_rd(xr_a, ya) + 0.007)),
                        Vector((xr_b + 0.06, yb, rel_rd(xr_b, yb) + 0.007)),
                        Vector((xr_b, yb, _sw_drv_z(xr_b, yb))),
                        [(0, 0), (0.1, 0), (0.1, 0.5), (0, 0.5)], M_HPAV)

    # Transverse ACO Kastenrinne linear drainage channel spanning from spiral stair fence (-22.45)
    # straight East across to the outer 90-degree SW corner column P_SW_R (-15.65, -34.85)!
    y_ch_s0 = drv_y_seam - lip_w
    y_ch_s1 = drv_y_seam
    y_ch_n0 = drv_y_seam + chan_w
    y_ch_n1 = y_ch_n0 + lip_w
    xr_seam = px_sw_corner
    ch_xs = [-22.45, -20.75, -19.05, -17.35, xr_seam]
    # Cover west strip (-25.18 .. -22.45) cleanly in herringbone pavers up to fence/hedge
    xa_w, xb_w = drv_x0, -22.45
    ya_w, yb_w = y_ch_s0, -31.80
    ab.add_quad(
        Vector((xa_w, ya_w, _sw_drv_z(xa_w, ya_w))),
        Vector((xb_w, ya_w, _sw_drv_z(xb_w, ya_w))),
        Vector((xb_w, yb_w, _sw_drv_z(xb_w, yb_w))),
        Vector((xa_w, yb_w, _sw_drv_z(xa_w, yb_w))),
        [(xa_w * uv_hp, ya_w * uv_hp), (xb_w * uv_hp, ya_w * uv_hp),
         (xb_w * uv_hp, yb_w * uv_hp), (xa_w * uv_hp, yb_w * uv_hp)],
        M_HPAV,
    )
    for ic in range(len(ch_xs) - 1):
        xa, xb = ch_xs[ic], ch_xs[ic + 1]
        za = _sw_drv_z(xa, drv_y_seam)
        zb = _sw_drv_z(xb, drv_y_seam)
        ab.add_quad(Vector((xa, y_ch_s0, za)), Vector((xb, y_ch_s0, zb)),
                    Vector((xb, y_ch_s1 - 0.018, zb + 0.005)), Vector((xa, y_ch_s1 - 0.018, za + 0.005)),
                    [(0, 0), (2, 0), (2, 0.2), (0, 0.2)], M_CONC)
        ab.add_quad(Vector((xa, y_ch_s1 - 0.018, za + 0.004)), Vector((xb, y_ch_s1 - 0.018, zb + 0.004)),
                    Vector((xb, y_ch_s1, zb - 0.012)), Vector((xa, y_ch_s1, za - 0.012)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_ANTH)
        u_gr = (xb - xa) / 0.24
        ab.add_quad(Vector((xa, y_ch_s1, za - 0.014)), Vector((xb, y_ch_s1, zb - 0.014)),
                    Vector((xb, y_ch_n0, zb - 0.014)), Vector((xa, y_ch_n0, za - 0.014)),
                    [(0, 0), (u_gr, 0), (u_gr, 1.0), (0, 1.0)], M_GULLY)
        ab.add_box((xb - 0.012, y_ch_s1, zb - 0.016), (xb + 0.012, y_ch_n0, zb + 0.003), M_ANTH)
        ab.add_quad(Vector((xa, y_ch_n0, za - 0.012)), Vector((xb, y_ch_n0, zb - 0.012)),
                    Vector((xb, y_ch_n0 + 0.018, zb + 0.005)), Vector((xa, y_ch_n0 + 0.018, za + 0.005)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_ANTH)
        ab.add_quad(Vector((xa, y_ch_n0 + 0.018, za + 0.005)), Vector((xb, y_ch_n0 + 0.018, zb + 0.005)),
                    Vector((xb, y_ch_n1, zb + 0.004)), Vector((xa, y_ch_n1, za + 0.004)),
                    [(0, 0), (2, 0), (2, 0.2), (0, 0.2)], M_CONC)

    # Orthogonal 90-degree rectangular smooth light-grey brushed concrete ramp forecourt slab (M_RAMP_SLAB)
    # filling the entire L-notch north of the ACO Kastenrinne (bx = -22.45 .. -15.65, by = y_ch_n1 .. py_sw_notch)!
    z_apron_in = 0.425
    notch_xs = [-22.45, -20.85, -19.10, -17.35, px_sw_corner]
    for ia in range(len(notch_xs) - 1):
        xs0, xs1 = notch_xs[ia], notch_xs[ia + 1]
        za0 = _sw_drv_z(xs0, drv_y_seam) + 0.004
        zb0 = _sw_drv_z(xs1, drv_y_seam) + 0.004
        y_n_end = -31.80 if xs1 <= -20.80 else (py_sw_notch + 0.12)
        ab.add_quad(
            Vector((xs0, y_ch_n1, za0)), Vector((xs1, y_ch_n1, zb0)),
            Vector((xs1, y_n_end, z_apron_in)), Vector((xs0, y_n_end, z_apron_in)),
            [((xs0 + 22.45) * 0.35, 0.0), ((xs1 + 22.45) * 0.35, 0.0),
             ((xs1 + 22.45) * 0.35, 2.0), ((xs0 + 22.45) * 0.35, 2.0)],
            M_RAMP_SLAB,
        )
    # Subtle N-S painted white concrete guide stripe leading toward the inner 90-deg corner column P_SW_M
    ab.add_quad(
        Vector((P_SW_M.x - 0.15, y_ch_n1 + 0.40, _sw_drv_z(P_SW_M.x, drv_y_seam) + 0.016)),
        Vector((P_SW_M.x - 0.05, y_ch_n1 + 0.40, _sw_drv_z(P_SW_M.x, drv_y_seam) + 0.016)),
        Vector((P_SW_M.x - 0.05, py_sw_notch - 0.30, z_apron_in + 0.012)),
        Vector((P_SW_M.x - 0.15, py_sw_notch - 0.30, z_apron_in + 0.012)),
        [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHT,
    )
    # Smooth concrete SW entrance ramp descending from the forecourt (z=-57.77, 210.055)
    # to SW-EG level (z=-61.1, 209.850) and continuing flat into INT connector deck!
    for si_r in range(3):
        t0, t1 = si_r / 3.0, (si_r + 1) / 3.0
        by_a = (py_sw_notch + 0.12) + (py_sw_cut - (py_sw_notch + 0.12)) * t0
        by_b = (py_sw_notch + 0.12) + (py_sw_cut - (py_sw_notch + 0.12)) * t1
        z_a = z_apron_in + (z_sw_decks[0] + 0.002 - z_apron_in) * t0
        z_b = z_apron_in + (z_sw_decks[0] + 0.002 - z_apron_in) * t1
        ab.add_quad(
            Vector((px_sw_cut + 0.10, by_a, z_a)),
            Vector((px_sw_corner - 0.20, by_a, z_a)),
            Vector((px_sw_corner - 0.20, by_b, z_b)),
            Vector((px_sw_cut + 0.10, by_b, z_b)),
            [(0, t0 * 2.0), (1.8, t0 * 2.0), (1.8, t1 * 2.0), (0, t1 * 2.0)], M_RAMP_SLAB,
        )
    # Retaining guard wall along north edge of connector facing the low utility notch (z=-67.7)
    ab.add_box((px_sw_cut + 0.10, -19.20, z_n_decks[0]), (px_sw_corner - 0.20, -18.96, z_sw_decks[0] + 0.95), M_CONC, uv_scale=2.4)
    # Low orthogonal E-W white concrete cheek kerb inside outer SW corner column P_SW_R
    ab.add_box((px_sw_corner - 0.10, py0 + 0.04, Z_SK), (px_sw_corner + 2.80, py0 + 0.28, z_apron_in + 0.26), M_CONC)

    # Crisp 11 cm weathered light-grey concrete Rasenbordstein lawn-edging curb along orthogonal N-S east edge
    # (bx = px_sw_corner = -15.65) + seamless PH12_GrassVergePH lawn strictly EAST of curb/P_SW_R!
    curb_ys = [-42.86, -41.10, -39.20, -37.25, drv_y_seam, py0 + 0.02]
    curb_w_ed = 0.11
    for iy_c in range(len(curb_ys) - 1):
        ya, yb = curb_ys[iy_c], curb_ys[iy_c + 1]
        xla = _drv_x_right(min(ya, drv_y_seam))
        xlb = _drv_x_right(min(yb, drv_y_seam))
        xra, xrb = xla + curb_w_ed, xlb + curb_w_ed
        za = _sw_drv_z(xla, min(ya, drv_y_seam)) + 0.016
        zb = _sw_drv_z(xlb, min(yb, drv_y_seam)) + 0.016
        ab.add_quad(Vector((xla, ya, za)), Vector((xra, ya, za)),
                    Vector((xrb, yb, zb)), Vector((xlb, yb, zb)), [(0, 0), (0.2, 0), (0.2, 1.2), (0, 1.2)], M_CONC)
        ab.add_quad(Vector((xlb, yb, zb - 0.38)), Vector((xla, ya, za - 0.38)),
                    Vector((xla, ya, za)), Vector((xlb, yb, zb)), [(0, 0), (1, 0), (1, 0.4), (0, 0.4)], M_CONC)
        ab.add_quad(Vector((xra, ya, za - 0.38)), Vector((xrb, yb, zb - 0.38)),
                    Vector((xrb, yb, zb)), Vector((xra, ya, za)), [(0, 0), (1, 0), (1, 0.4), (0, 0.4)], M_CONC)
        # Matching green grass lawn strictly EAST of Rasenbordstein (bx = xra/xrb .. +5.65, south of py0 = -34.85)
        g_xr = 5.65
        g_xm_a, g_xm_b = 0.5 * (xra + g_xr), 0.5 * (xrb + g_xr)
        zgm_a = plaza_grass_z(g_xm_a, ya) + 0.010
        zgm_b = plaza_grass_z(g_xm_b, yb) + 0.010
        zga_r = plaza_grass_z(g_xr, ya) + 0.004
        zgb_r = plaza_grass_z(g_xr, yb) + 0.004
        ab.add_quad(
            Vector((xra, ya, za - 0.005)), Vector((g_xm_a, ya, zgm_a)),
            Vector((g_xm_b, yb, zgm_b)), Vector((xrb, yb, zb - 0.005)),
            [(xra * 0.35, ya * 0.35), (g_xm_a * 0.35, ya * 0.35),
             (g_xm_b * 0.35, yb * 0.35), (xrb * 0.35, yb * 0.35)],
            M_GRASS,
        )
        ab.add_quad(
            Vector((g_xm_a, ya, zgm_a)), Vector((g_xr, ya, zga_r)),
            Vector((g_xr, yb, zgb_r)), Vector((g_xm_b, yb, zgm_b)),
            [(g_xm_a * 0.35, ya * 0.35), (g_xr * 0.35, ya * 0.35),
             (g_xr * 0.35, yb * 0.35), (g_xm_b * 0.35, yb * 0.35)],
            M_GRASS,
        )
        ab.add_quad(Vector((g_xr, ya, zga_r - 0.30)), Vector((g_xr, yb, zgb_r - 0.30)),
                    Vector((g_xr, yb, zgb_r)), Vector((g_xr, ya, zga_r)), [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], M_CDRK)
    # West edge downward skirt along bx = -25.18 + matching west grass shoulder (-28.8 .. -25.18)
    w_ys = [-42.86, -40.00, -37.00, -34.00, -31.80]
    for iy_w in range(len(w_ys) - 1):
        ya, yb = w_ys[iy_w], w_ys[iy_w + 1]
        za = _sw_drv_z(drv_x0, ya)
        zb = _sw_drv_z(drv_x0, yb)
        ab.add_quad(Vector((drv_x0, yb, za - 0.35)), Vector((drv_x0, ya, za - 0.35)),
                    Vector((drv_x0, ya, za + 0.012)), Vector((drv_x0, yb, zb + 0.012)),
                    [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], M_CONC)
        gx_w0 = -28.80
        zwa = plaza_grass_z(gx_w0, ya) + 0.006
        zwb = plaza_grass_z(gx_w0, yb) + 0.006
        ab.add_quad(
            Vector((gx_w0, ya, zwa)), Vector((drv_x0, ya, za + 0.008)),
            Vector((drv_x0, yb, zb + 0.008)), Vector((gx_w0, yb, zwb)),
            [(gx_w0 * 0.35, ya * 0.35), (drv_x0 * 0.35, ya * 0.35),
             (drv_x0 * 0.35, yb * 0.35), (gx_w0 * 0.35, yb * 0.35)],
            M_GRASS,
        )

    # 2 prominent white-and-red bollards aligned North-South between inner 90-deg corner column P_SW_M
    # and outer SW South-facade column P_SW_R (directly under the 90-deg West-facing trellis Wing B!)
    for t_bl in (0.34, 0.68):
        p_bl = P_SW_M.lerp(P_SW_R, t_bl) + Vector((-0.08, 0.0, 0.0))
        pb.add_cyl_uv(ab, Vector((p_bl.x, p_bl.y, min(z_apron_in - 0.20, rel_rd(p_bl.x, p_bl.y) - 0.40, rel_h(p_bl.x, p_bl.y) - 0.40))), Vector((p_bl.x, p_bl.y, z_apron_in + 0.88)), 0.052, 0.052, 8, M_WHT)
        for z_rs in (0.48, 0.70):
            pb.add_cyl_uv(ab, Vector((p_bl.x, p_bl.y, z_apron_in + z_rs)), Vector((p_bl.x, p_bl.y, z_apron_in + z_rs + 0.11)), 0.056, 0.056, 8, M_RED)

    # 1.45 m foreground green shrub hedge at FAR-LEFT ground in front of bare white wall (1:1 compare_01 left!)
    z5h.add_organic_trimmed_hedge_full(
        ab.bm, ab.uv, (-29.95, -32.15), (-27.65, -31.65), rel_h,
        width=1.08, height=1.42, core_mat_idx=M_HCORE, leaf_mat_idx=M_HLEAF, seed=5109, leaf_card_size=0.48,
    )

    # ==========================================================================
    # FORENSIC TRELLIS UPGRADE v17 (#0, #1, #2, #3 - Cycle 5 1:1 REAL match!):
    #   1) LEFT HORIZONTAL-LADDER GALVANIZED TRELLIS (#0):
    #      Grounded to bottom (z=0.15 m behind ground bush) and rising high up the white SW wall
    #      (z=7.35 m -> only ~1.3 m bare white wall above top rail!), compact 3-bay ladder grid
    #      extending right up against spiral stair column, subtle ~8-9 deg leftward outward rake,
    #      11 bold horizontal ladder rails + fine vertical wire rods, sparse weathered woody tendrils!
    # ==========================================================================
    z_trL_bot, z_trL_top = 0.15, 7.35
    trL_p0_b = Vector((-26.60, -31.22, z_trL_bot))
    trL_p1_b = Vector((-24.15, -30.30, z_trL_bot))
    # Subtle ~8-9 deg leftward outward cant (~1.42-1.62m over 7.20m height) matching REAL 1:1!
    trL_cant0 = Vector((-1.62, -0.34, 0.0))
    trL_cant1 = Vector((-1.42, -0.34, 0.0))
    trL_h = z_trL_top - z_trL_bot
    trL_n_out = (trL_p1_b - trL_p0_b).cross(Vector((0.0, 0.0, 1.0))).normalized()
    if trL_n_out.y > 0.0:
        trL_n_out = -trL_n_out

    def _trL_pt(u_f, v_f):
        base = trL_p0_b.lerp(trL_p1_b, u_f)
        cant_u = trL_cant0.lerp(trL_cant1, u_f)
        return base + cant_u * v_f + Vector((0.0, 0.0, trL_h * v_f))

    n_mull_L = 4  # 3 compact horizontal-ladder bays matching real_0_left_trellis_wall.png!
    for mi in range(n_mull_L):
        uf = mi / float(n_mull_L - 1)
        add_steel_bar(ab, _trL_pt(uf, 0.0), _trL_pt(uf, 1.0), trL_n_out, 0.088, 0.118, M_TREL)
        for vf_br in (0.06, 0.36, 0.66, 0.96):
            p_fr = _trL_pt(uf, vf_br)
            bx_wl = max(sw_wx0 + 0.08, min(sw_wx1 - 0.08, p_fr.x + 0.26 * vf_br))
            t_wx = max(0.0, min(1.0, (bx_wl - sw_wx0) / (sw_wx1 - sw_wx0)))
            y_wall = sw_wy_s + (sw_wy_n - sw_wy_s) * t_wx
            p_wl = Vector((bx_wl, y_wall + 0.03, p_fr.z - 0.02))
            add_steel_bar(ab, p_wl, p_fr, Vector((1.0, 0.0, 0.0)), 0.052, 0.062, M_TREL, caps=False)
        if mi < n_mull_L - 1:
            for sub_i in range(1, 6):
                uf_s = (mi + sub_i / 6.0) / float(n_mull_L - 1)
                add_steel_bar(ab, _trL_pt(uf_s, 0.0), _trL_pt(uf_s, 1.0), trL_n_out, 0.012, 0.012, M_TREL, caps=False)
    n_rows_L = 11  # BOLD thick horizontal ladder rails (~11 rails matching real_0!)
    for hi in range(n_rows_L + 1):
        vf = hi / float(n_rows_L)
        is_top_h = (hi == n_rows_L)
        is_heavy_h = (hi in (0, 5, n_rows_L))
        bh_w = 0.082 if is_top_h else (0.060 if is_heavy_h else 0.044)
        bh_d = 0.090 if is_top_h else (0.062 if is_heavy_h else 0.046)
        add_steel_bar(ab, _trL_pt(0.0, vf), _trL_pt(1.0, vf), trL_n_out, bh_d, bh_w, M_TREL)

    # Natural sparse weathered woody vine tendrils clinging organically to the steel bars (#0)
    # NO artificial square green leaf patches floating on mid-trellis!
    import random as _rnd_v
    rng_v = _rnd_v.Random(20260422)
    for root_u in (0.04, 0.09, 0.15, 0.23, 0.32, 0.41, 0.50, 0.59, 0.68, 0.77, 0.86, 0.94):
        u_cur = root_u
        v_cur = -0.02
        v_max = rng_v.uniform(0.38, 0.78)
        n_seg_v = 15
        r_stem = rng_v.uniform(0.0065, 0.0110)
        drift = rng_v.uniform(-0.028, 0.028)
        for svi in range(n_seg_v):
            v_nxt = v_cur + (v_max + 0.03) / float(n_seg_v)
            wiggle = 0.028 * math.sin(svi * 1.45 + root_u * 9.0) + drift + rng_v.uniform(-0.020, 0.020)
            u_nxt = max(0.02, min(0.98, u_cur + wiggle))
            pa = _trL_pt(u_cur, max(0.0, v_cur)) + trL_n_out * (0.016 + 0.006 * (svi % 2))
            if v_cur < 0.0:
                pa = pa - Vector((0.0, 0.0, 0.18))
            pb_v = _trL_pt(u_nxt, v_nxt) + trL_n_out * (0.017 + 0.006 * ((svi + 1) % 2))
            r1 = max(0.0032, r_stem * (1.0 - 0.65 * (svi / float(n_seg_v))))
            r2 = max(0.0026, r_stem * (1.0 - 0.65 * ((svi + 1) / float(n_seg_v))))
            pb.add_cyl_uv(ab, pa, pb_v, r1, r2, 4, M_VINE_WOOD)
            if svi >= 1 and rng_v.random() < 0.68:
                u_lat = max(0.02, min(0.98, u_nxt + rng_v.choice([-1.0, 1.0]) * rng_v.uniform(0.030, 0.085)))
                v_lat = min(0.95, v_nxt + rng_v.uniform(0.015, 0.060))
                p_lat = _trL_pt(u_lat, v_lat) + trL_n_out * 0.015
                pb.add_cyl_uv(ab, pb_v, p_lat, r2 * 0.78, 0.0022, 4, M_VINE_WOOD)
            u_cur, v_cur = u_nxt, v_nxt

    # ==========================================================================
    #   2) TRUE 90-DEGREE L-SHAPED GALVANIZED TRELLIS OVER SW PORTAL & BOLLARD BAY (#0, #2, #3):
    #      - 5-ROW STRUCTURAL GRID (N_TREL_ROWS = 5) rising gently toward outer corner P_SW_R:
    #          * Row 0..1 & Row 1..2: fine vertical Stabgitter sub-wires (Row 1..2 frames dark 1.OG opening = #3!);
    #          * Row 2..3: 'STADTMITTE' fascia across bays 2..4 (z ~ 4.82..5.66 m, right above #3!);
    #          * Row 3..4 & Row 4..5: OPEN structural cells (fill #0 box!), with '^P' mounted INSIDE
    #            the top-right corner cell (u = 0.754..0.994, v = 4.025/5..4.980/5, z ~ 6.60..7.50 m)!
    # ==========================================================================
    pA0 = Vector((-20.95, -29.56, 0.0))
    pA1 = Vector((-15.82, -29.56, 0.0))
    pB1 = Vector((-15.48, -35.82, 0.0))

    zA_bot0, z_crease_bot, zB_bot1 = 3.04, 3.22, 3.52
    zA_top0, z_crease_top, zB_top1 = 6.56, 7.02, 8.16
    cantA0 = Vector((0.0, -1.34, 0.0))
    cant_crease = Vector((-1.38, -1.34, 0.0))
    cantB1 = Vector((-1.38, -0.34, 0.0))
    N_TREL_ROWS = 5

    def _wing_frame(pa, pb_end, zb0, zb1, zt0, zt1, cant0, cant1, n_bays, n_out_w,
                    skip_first_post=False, wire_skip_cells=()):
        n_out_w = n_out_w.normalized()

        def _wpt(uf, vf):
            cant_u = cant0.lerp(cant1, uf)
            xy = pa.lerp(pb_end, uf) + cant_u * vf
            zb = zb0 + (zb1 - zb0) * uf
            zt = zt0 + (zt1 - zt0) * uf
            z = zb + (zt - zb) * vf
            return Vector((xy.x, xy.y, z))

        for mi in range(n_bays + 1):
            if not (skip_first_post and mi == 0):
                uf = mi / float(n_bays)
                add_steel_bar(ab, _wpt(uf, 0.0), _wpt(uf, 1.0), n_out_w, 0.074, 0.102, M_TREL)
            if mi < n_bays:
                # Fine vertical Stabgitter sub-bars ONLY in the lower 3 rows (rows 0, 1, 2)!
                for ri_w in range(3):
                    if (mi, ri_w) in wire_skip_cells:
                        continue
                    vf0 = ri_w / float(N_TREL_ROWS)
                    vf1 = (ri_w + 1) / float(N_TREL_ROWS)
                    for sub_i in range(1, 8):
                        uf_s = (mi + sub_i / 8.0) / float(n_bays)
                        add_steel_bar(ab, _wpt(uf_s, vf0), _wpt(uf_s, vf1), n_out_w, 0.013, 0.013, M_TREL, caps=False)
        for hi in range(N_TREL_ROWS + 1):
            vf = hi / float(N_TREL_ROWS)
            is_edge_h = (hi in (0, N_TREL_ROWS))
            add_steel_bar(
                ab, _wpt(0.0, vf), _wpt(1.0, vf), n_out_w,
                0.068 if is_edge_h else 0.040,
                0.056 if is_edge_h else 0.034,
                M_TREL,
            )
        return _wpt, n_out_w

    _wptA, _nA = _wing_frame(
        pA0, pA1, zA_bot0, z_crease_bot, zA_top0, z_crease_top, cantA0, cant_crease,
        n_bays=3, n_out_w=Vector((0.0, -1.0, 0.0)),
    )
    _wptB, _nB = _wing_frame(
        pA1, pB1, z_crease_bot, zB_bot1, z_crease_top, zB_top1, cant_crease, cantB1,
        n_bays=4, n_out_w=Vector((-1.0, 0.0, 0.0)), skip_first_post=True,
        wire_skip_cells=((2, 2), (3, 2)),
    )
    # Long horizontal galvanized standoff brackets tying P_SW_L, P_SW_M, and P_SW_R out to the flaring L-trellis!
    for vf_cr in (0.0, 2.0 / 5.0, 3.0 / 5.0, 4.0 / 5.0):
        p_lj = _wptA(0.0, vf_cr)
        add_steel_bar(ab, Vector((P_SW_L.x, P_SW_L.y, min(5.96, p_lj.z))), p_lj, Vector((1.0, 0.0, 0.0)), 0.056, 0.056, M_TREL, caps=False)
        p_cr = _wptA(1.0, vf_cr)
        add_steel_bar(ab, Vector((P_SW_M.x - 0.14, P_SW_M.y - 0.14, min(5.80, p_cr.z))), p_cr, Vector((0.0, 0.0, 1.0)), 0.062, 0.062, M_TREL, caps=False)
        p_pr = _wptB(0.985, vf_cr)
        add_steel_bar(ab, Vector((P_SW_R.x - 0.12, P_SW_R.y, min(6.00, p_pr.z))), p_pr, Vector((0.0, 1.0, 0.0)), 0.062, 0.062, M_TREL, caps=False)

    def _add_sign_plate(q0, q1, q2, q3, n_front, uv_rect, thickness=0.030):
        """Mounts a crisp 3D double-sided aluminum sign plate (borderless cobalt front + dark anthracite rear/rim)."""
        ab.add_quad(
            q0, q1, q2, q3,
            [(uv_rect[0], uv_rect[1]), (uv_rect[2], uv_rect[1]),
             (uv_rect[2], uv_rect[3]), (uv_rect[0], uv_rect[3])],
            M_TRSG,
        )
        bk = -n_front * thickness
        b0, b1, b2, b3 = q0 + bk, q1 + bk, q2 + bk, q3 + bk
        uv_s = [(0, 0), (1, 0), (1, 1), (0, 1)]
        ab.add_quad(b1, b0, b3, b2, uv_s, M_ANTH)
        ab.add_quad(q3, q2, b2, b3, uv_s, M_ANTH)
        ab.add_quad(q0, b0, b1, q1, uv_s, M_ANTH)
        ab.add_quad(b0, q0, q3, b3, uv_s, M_ANTH)
        ab.add_quad(q1, b1, b2, q2, uv_s, M_ANTH)

    # Comment #3 (1:1): Frameless royal-blue WIDE LANDSCAPE parallelogram '^P' sign box mounted ON THE
    # FRONT/TOP-RIGHT of Wing B, PROTRUDING TO THE RIGHT past rightmost vertical steel post (~0.45 m overhang)
    # AND RISING ABOVE the sloped trellis top rail into the sky!
    # Wide landscape aspect (~1.87 m horizontal span x ~1.04 m height -> ~1.65-1.75:1 screen aspect),
    # strictly plumb left/right edges, top/bottom parallel to sloped trellis top rail,
    # white '^P' glyph strictly UPRIGHT (0 deg tilt) with smaller centered margins & flat 16-deg roof arch!
    u_pL, u_pR = 0.765, 1.125
    h_sign_p = 1.04
    z_lift_p = 0.12
    # Push cleanly in front of posts (west by 0.16 m) so no steel bar crosses the sign face
    off_p_front = Vector((-0.16, -0.02, 0.0))
    z_rail_L = 7.02 * (1.0 - u_pL) + 8.16 * u_pL
    z_rail_R = 7.02 * (1.0 - u_pR) + 8.16 * u_pR
    p_p_tl = _wptB(u_pL, 1.0) + off_p_front + Vector((0.0, 0.0, z_lift_p - 0.04))
    p_p_tr = _wptB(u_pR, 1.0) + off_p_front + Vector((0.0, 0.0, z_lift_p - 0.04))
    # Strictly plumb left/right edges, parallel top/bottom matching rail slope
    p_p_tr.z = p_p_tl.z + (z_rail_R - z_rail_L)
    p_p_bl = Vector((p_p_tl.x, p_p_tl.y, p_p_tl.z - h_sign_p))
    p_p_br = Vector((p_p_tr.x, p_p_tr.y, p_p_tr.z - h_sign_p))
    _add_sign_plate(p_p_bl, p_p_br, p_p_tr, p_p_tl, _nB, UV_TR_P, thickness=0.032)
    # Thin vertical lightning rod rising cleanly from outer top-right corner post above '^P'
    p_ant = _wptB(0.985, 1.0)
    pb.add_cyl_uv(ab, p_ant - Vector((0.0, 0.0, 0.12)), p_ant + Vector((0.0, 0.0, 1.68)), 0.015, 0.006, 6, M_GALV)

    # Comment #1 (1:1): Slim elongated royal-blue 'STADTMITTE' fascia sign (~5.5:1 width:height),
    # mounted ON THE FRONT FACE of Wing B (off_sg = _nB * 0.145 -> cleanly IN FRONT of all steel posts,
    # ZERO vertical steel post cutting across STADT|MITTE!), height ~0.56 m (matching ~1 horizontal row),
    # spanning the rightmost 2 bays (u = 0.43 .. 1.02) with wider/bolder white sans-serif text!
    u_s0, u_s1 = 0.43, 1.02
    off_sg = _nB * 0.145
    h_stadt = 0.56
    vf_st = 0.455
    p_s0_bot = _wptB(u_s0, vf_st) + off_sg
    p_s1_bot = _wptB(u_s1, vf_st) + off_sg
    p_s0_top = Vector((p_s0_bot.x, p_s0_bot.y, p_s0_bot.z + h_stadt))
    p_s1_top = Vector((p_s1_bot.x, p_s1_bot.y, p_s1_bot.z + h_stadt))
    _add_sign_plate(
        p_s0_bot, p_s1_bot, p_s1_top, p_s0_top,
        _nB, UV_TR_STADT, thickness=0.032,
    )

    # 1H. STRAIGHT EXTERIOR GALVANIZED STEEL STAIRCASES (East 1:1 step_632_shot_3 + West facade!)
    z_e_gnd = rel_h(px1 + 1.2, -5.0)
    add_straight_exterior_stair(ab, Vector((px1 + 0.22, -4.5, z_e_gnd + 0.04)),
                                Vector((px1 + 0.22, -14.9, z_n_decks[ROOF_IDX] + 0.02)),
                                stair_w=1.40, out_dir=Vector((1.0, 0.0, 0.0)), mat_galv=M_GALV, mat_anth=M_ANTH, n_steps=25)
    # Rooftop safety gate frame at East stair landing cut in parapet (1:1 step_632_shot_3!)
    for gy_g in (-17.5, -14.9):
        pb.add_cyl_uv(ab, Vector((px1, gy_g, z_n_decks[ROOF_IDX])), Vector((px1, gy_g, z_n_decks[ROOF_IDX] + 1.65)), 0.022, 0.022, 5, M_GALV)
    pb.add_cyl_uv(ab, Vector((px1, -17.5, z_n_decks[ROOF_IDX] + 1.62)), Vector((px1, -14.9, z_n_decks[ROOF_IDX] + 1.62)), 0.020, 0.020, 5, M_GALV)

    z_w_gnd = rel_h(px0 - 1.2, -21.5)
    add_straight_exterior_stair(ab, Vector((px0 - 0.22, -21.5, z_w_gnd + 0.04)),
                                Vector((px0 - 0.22, -11.5, z_n_decks[ROOF_IDX] + 0.02)),
                                stair_w=1.32, out_dir=Vector((-1.0, 0.0, 0.0)), mat_galv=M_GALV, mat_anth=M_ANTH, n_steps=22)

    # 1I. NE CORNER ENCLOSED WHITE-PLASTERED STAIR/ELEVATOR CORE (step_632_shot_3 right!)
    cx0, cx1 = 35.2, 41.2
    cy0, cy1 = -1.2, 5.2
    cz_top = z_n_decks[ROOF_IDX] + 3.85  # +7.75 m, rising ~2.9 m above +4.84 m East roof parapet (1:1 step_632_shot_3!)
    ab.add_box((cx0, cy0, Z_SK), (cx1, cy1, cz_top), M_WPLST, uv_scale=3.0, skip_faces=("bottom",))
    add_hipped_pavilion(ab, cx0, cx1, cy0, cy1, cz_top - 0.10, cz_top, cz_top + 1.28, M_WPLST, M_SEAM, M_ANTH, M_GALV, overhang=0.40)
    twk.add_tha7_recessed_window(
        ab, Vector((cx1, cy0, 0.0)), Vector((0.0, 1.0, 0.0)), 2.3, 3.3, z_n_decks[ROOF_IDX] + 1.45, z_n_decks[ROOF_IDX] + 2.45,
        M_THA7, M_REV, M_GALV, variant="win_bath", seed=5191, mode="surface", depth=0.20, has_sill=True,
    )
    twk.add_tha7_recessed_window(
        ab, Vector((cx0, cy0, 0.0)), Vector((1.0, 0.0, 0.0)), 2.2, 3.6, z_n_decks[ROOF_IDX] + 1.45, z_n_decks[ROOF_IDX] + 2.45,
        M_THA7, M_REV, M_GALV, variant="win_2pane", seed=5192, mode="surface", depth=0.20, has_sill=True,
    )
    ab.add_quad(
        Vector((cx1 + 0.02, cy0 + 1.2, z_e_gnd - 0.80)), Vector((cx1 + 0.02, cy0 + 3.2, z_e_gnd - 0.80)),
        Vector((cx1 + 0.02, cy0 + 3.2, z_e_gnd + 2.25)), Vector((cx1 + 0.02, cy0 + 1.2, z_e_gnd + 2.25)),
        [(0, 0), (1, 0), (1, 1), (0, 1)], M_GDOOR,
    )

    # --------------------------------------------------------------------------
    # Live .fsb GM_ASPHALT triangle guard so every ground/parking quad stays 100% clear of live .fsb asphalt!
    # --------------------------------------------------------------------------
    import json as _json_pv
    import numpy as _np_pv
    _lm_pv = _json_pv.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    _gmasks_pv = []
    for _eb in _lm_pv.get("buildings", []):
        _gm = _eb.get("groundMask")
        if isinstance(_gm, dict) and "minX" in _gm:
            _gmasks_pv.append((float(_gm["minX"]), float(_gm["maxX"]), float(_gm["minZ"]), float(_gm["maxZ"])))
    _live_asph_pv = []
    for _ix, _iz in [(400, 399), (400, 400), (401, 399), (401, 400), (402, 399), (402, 400)]:
        _pf = os.path.join(rc.FSB_CACHE, f"{_ix}_{_iz}.fsb")
        if not os.path.exists(_pf):
            continue
        _hdr, _pay = fsu._read_fsb(_pf)
        _secs = _hdr["sections"]
        _tcx, _tcz = float(_hdr["cx"]), float(_hdr["cz"])
        _gp = fsu._decode_section(_pay, _secs["ground_pos"]).reshape(-1, 3)
        _wxa, _wza = _tcx + _gp[:, 0] * 0.02, _tcz + _gp[:, 2] * 0.02
        _gi = fsu._decode_section(_pay, _secs["ground_idx"]).reshape(-1, 3)
        _ga = fsu._decode_section(_pay, _secs["ground_a8"])
        for _kt in range(len(_gi)):
            if int(_ga[_gi[_kt, 0]]) not in (0, 13):
                continue
            _tr = _gi[_kt]
            _x0, _x1, _x2 = float(_wxa[_tr[0]]), float(_wxa[_tr[1]]), float(_wxa[_tr[2]])
            _z0, _z1, _z2 = float(_wza[_tr[0]]), float(_wza[_tr[1]]), float(_wza[_tr[2]])
            if max(_x0, _x1, _x2) < 545.0 or min(_x0, _x1, _x2) > 725.0 or max(_z0, _z1, _z2) < -145.0 or min(_z0, _z1, _z2) > -20.0:
                continue
            _cxt, _czt = (_x0 + _x1 + _x2) / 3.0, (_z0 + _z1 + _z2) / 3.0
            if any(g[0] <= _cxt <= g[1] and g[2] <= _czt <= g[3] for g in _gmasks_pv):
                continue
            _live_asph_pv.append((min(_x0, _x1, _x2), max(_x0, _x1, _x2), min(_z0, _z1, _z2), max(_z0, _z1, _z2),
                                  _x0, _z0, _x1, _z1, _x2, _z2))

    def _hits_fsb_asph_local(bx_q, by_q, pad=0.16):
        wx_q, wz_q = ax_w + bx_q, az_w - by_q
        for dx_p, dz_p in ((0.0, 0.0), (-pad, 0.0), (pad, 0.0), (0.0, -pad), (0.0, pad)):
            qx, qz = wx_q + dx_p, wz_q + dz_p
            for xmin, xmax, zmin, zmax, x0t, z0t, x1t, z1t, x2t, z2t in _live_asph_pv:
                if xmin <= qx <= xmax and zmin <= qz <= zmax:
                    d0 = (qx - x1t) * (z0t - z1t) - (x0t - x1t) * (qz - z1t)
                    d1 = (qx - x2t) * (z1t - z2t) - (x1t - x2t) * (qz - z2t)
                    d2 = (qx - x0t) * (z2t - z0t) - (x2t - x0t) * (qz - z0t)
                    if not (((d0 < 0) or (d1 < 0) or (d2 < 0)) and ((d0 > 0) or (d1 > 0) or (d2 > 0))):
                        return True
        return False

    def _fsb_rd_west_bx(by_q):
        """Finds exact West edge bx of live .fsb Rudolf-Diesel-Strasse asphalt at local by_q."""
        wz_q = az_w - by_q
        wmin = -73.0
        for xmin, xmax, zmin, zmax, x0t, z0t, x1t, z1t, x2t, z2t in _live_asph_pv:
            if xmax < 580.0 and (zmin - 0.8) <= wz_q <= (zmax + 0.8):
                wmin = min(wmin, xmin - ax_w)
        return wmin

    # ==========================================================================
    # 1J. COMMENT #17: CALIBRATED JOHANN-SIEGMUND-SCHUCKERT-STRASSE EAST LANE & WIDE TREE BELT
    #     - Narrow ~2.0 m grass verge along Parkhaus East wall (bx = 40.6 .. 42.6, 1:1 step_338 sat!)
    #     - Clean ~5.6 m dark-asphalt lane (bx = 42.6 .. 48.2) curving NE past Visviva Sports,
    #       with 3 perpendicular white-lined parking stalls only up at Visviva East (by = 10..20)!
    #     - Opens up the full ~15.5 m lush dark-green garden & tree belt (bx = 48.4 .. 63.5) east of road!
    # ==========================================================================
    def _js_z(bx_e, by_e):
        return rel_h(bx_e, by_e) + 0.055

    ev_ys = [-34.5, -28.0, -21.0, -14.0, -7.0, -1.0, 3.2]
    for iy_e in range(len(ev_ys) - 1):
        ya, yb = ev_ys[iy_e], ev_ys[iy_e + 1]
        xa, xb = px1 - 0.05, 42.55
        ab.add_quad(
            Vector((xa, ya, _js_z(xa, ya) + 0.04)), Vector((xb, ya, _js_z(xb, ya) + 0.045)),
            Vector((xb, yb, _js_z(xb, yb) + 0.045)), Vector((xa, yb, _js_z(xa, yb) + 0.04)),
            [(0, ya * 0.35), (0.8, ya * 0.35), (0.8, yb * 0.35), (0, yb * 0.35)], M_GRASS,
        )

    js_nodes = [
        # (by, x_road_L, x_road_R, x_park_L, x_park_R)
        (-34.8, 42.2, 47.8, 42.2, 47.8),
        (-28.0, 42.4, 48.0, 42.4, 48.0),
        (-20.0, 42.4, 48.0, 42.4, 48.0),
        (-11.0, 42.4, 48.0, 42.4, 48.0),
        (-3.0,  42.6, 48.2, 42.6, 48.2),
        (3.0,   47.4, 53.2, 44.6, 53.2),
        (6.0,   51.4, 57.2, 45.8, 62.0),
        (17.5,  51.8, 57.6, 45.8, 62.4),
        (26.8,  52.2, 58.0, 46.2, 62.6),
    ]
    for k_js in range(len(js_nodes) - 1):
        ya, xrLa, xrRa, xpLa, xpRa = js_nodes[k_js]
        yb, xrLb, xrRb, xpLb, xpRb = js_nodes[k_js + 1]
        v_len = (yb - ya) * 0.38
        zLa, zRa = _js_z(xrLa, ya), _js_z(xrRa, ya)
        zLb, zRb = _js_z(xrLb, yb), _js_z(xrRb, yb)
        ab.add_quad(
            Vector((xrLa, ya, zLa)), Vector((xrRa, ya, zRa)),
            Vector((xrRb, yb, zRb)), Vector((xrLb, yb, zLb)),
            [(0, 0), (1.5, 0), (1.5, v_len), (0, v_len)], M_RD_ASPH,
        )
        if xpLa < xrLa - 0.15 or xpLb < xrLb - 0.15:
            zpLa, zpLb = _js_z(xpLa, ya) + 0.012, _js_z(xpLb, yb) + 0.012
            ab.add_quad(
                Vector((xpLa, ya, zpLa)), Vector((xrLa, ya, zLa + 0.004)),
                Vector((xrLb, yb, zLb + 0.004)), Vector((xpLb, yb, zpLb)),
                [(0, 0), (1.2, 0), (1.2, v_len), (0, v_len)], M_RD_ASPH,
            )
        if xpRa > xrRa + 0.15 or xpRb > xrRb + 0.15:
            zpRa, zpRb = _js_z(xpRa, ya) + 0.012, _js_z(xpRb, yb) + 0.012
            ab.add_quad(
                Vector((xrRa, ya, zRa + 0.004)), Vector((xpRa, ya, zpRa)),
                Vector((xpRb, yb, zpRb)), Vector((xrRb, yb, zRb + 0.004)),
                [(0, 0), (1.2, 0), (1.2, v_len), (0, v_len)], M_RD_ASPH,
            )
        for side_sgn, xca, xcb in [(-1.0, xpLa, xpLb), (+1.0, xpRa, xpRb)]:
            cw = 0.20 * side_sgn
            zca, zcb = _js_z(xca, ya), _js_z(xcb, yb)
            xl0, xr0 = min(xca, xca + cw), max(xca, xca + cw)
            xl1, xr1 = min(xcb, xcb + cw), max(xcb, xcb + cw)
            ab.add_quad(Vector((xl0, ya, zca + 0.10)), Vector((xr0, ya, zca + 0.10)),
                        Vector((xr1, yb, zcb + 0.10)), Vector((xl1, yb, zcb + 0.10)),
                        [(0, 0), (0.2, 0), (0.2, v_len), (0, v_len)], M_CONC)
        # Wide lush green garden belt east of Schuckert-Strasse out to bx = 63.6 (< 64.1 .fsb asphalt!)
        xg_end = 63.6
        if xpRa + 0.20 < xg_end and xpRb + 0.20 < xg_end:
            ab.add_quad(
                Vector((xpRa + 0.20, ya, _js_z(xpRa + 0.20, ya) + 0.08)),
                Vector((xg_end, ya, rel_h(xg_end, ya) + 0.025)),
                Vector((xg_end, yb, rel_h(xg_end, yb) + 0.025)),
                Vector((xpRb + 0.20, yb, _js_z(xpRb + 0.20, yb) + 0.08)),
                [(0, ya * 0.32), (3.6, ya * 0.32), (3.6, yb * 0.32), (0, yb * 0.32)], M_GRASS,
            )

    # Comment #9 ("where is parking 1" - TOP-RIGHT along Johann-Siegmund-Schuckert-Str. east of Visviva Sports!):
    # Full perpendicular paved parking rows on BOTH west side (8 stalls right along Visviva Sports east facade)
    # and east side (6 stalls) of Schuckert-Strasse (strictly west of live .fsb 705.8 -> 0 road_hits!)
    stalls_visviva_w = [6.2 + k * 2.52 for k in range(9)]  # 8 perpendicular stalls (by = 6.2 .. 26.36)
    for idx_sw, py_st in enumerate(stalls_visviva_w):
        zs_p = _js_z(48.8, py_st) + 0.026
        ab.add_quad(Vector((46.15, py_st - 0.085, zs_p)), Vector((51.35, py_st - 0.085, zs_p)),
                    Vector((51.35, py_st + 0.085, zs_p)), Vector((46.15, py_st + 0.085, zs_p)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHT)
        if idx_sw < len(stalls_visviva_w) - 1:
            ym_sw = 0.5 * (py_st + stalls_visviva_w[idx_sw + 1])
            z_ws = _js_z(46.65, ym_sw) + 0.015
            ab.add_box((46.48, ym_sw - 0.85, z_ws - 0.80), (46.72, ym_sw + 0.85, z_ws + 0.11), M_CONC)
    # Continuous white aisle guide line along east edge of Visviva perpendicular parking bays
    ab.add_quad(
        Vector((51.28, 6.15, _js_z(51.35, 6.15) + 0.025)), Vector((51.44, 6.15, _js_z(51.35, 6.15) + 0.025)),
        Vector((51.84, 26.40, _js_z(51.80, 26.40) + 0.025)), Vector((51.68, 26.40, _js_z(51.80, 26.40) + 0.025)),
        [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHT,
    )
    stalls_visviva_e = [6.6 + k * 2.60 for k in range(8)]  # 7 perpendicular stalls on east side of Schuckert-Str.
    for py_se in stalls_visviva_e:
        zs_pe = _js_z(59.8, py_se) + 0.026
        ab.add_quad(Vector((57.55, py_se - 0.085, zs_pe)), Vector((62.15, py_se - 0.085, zs_pe)),
                    Vector((62.15, py_se + 0.085, zs_pe)), Vector((57.55, py_se + 0.085, zs_pe)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHT)
    for gx_j, gy_j in [(42.95, -24.5), (42.95, -10.5), (47.85, -15.5), (52.15, 14.5)]:
        zg_j = _js_z(gx_j, gy_j) + 0.016
        ab.add_quad(Vector((gx_j - 0.22, gy_j - 0.24, zg_j)), Vector((gx_j + 0.22, gy_j - 0.24, zg_j)),
                    Vector((gx_j + 0.22, gy_j + 0.24, zg_j)), Vector((gx_j - 0.22, gy_j + 0.24, zg_j)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_GULLY)
        ab.add_box((gx_j - 0.22, gy_j - 0.24, zg_j - 0.60), (gx_j + 0.22, gy_j + 0.24, zg_j - 0.002), M_ANTH)

    # Multi-layered lush dark-green shrub & garden understory across the wide east buffer (#17, keeping #9 parking open!)
    for h_p0, h_p1, h_w, h_h, h_sd in [
        ((49.6, -33.5), (51.2, -18.5), 3.40, 2.35, 5401),
        ((50.8, -18.0), (52.0, -2.5),  3.20, 2.15, 5402),
        ((52.2, -2.0),  (58.8, 5.2),   3.40, 2.25, 5403),
        ((55.8, -31.0), (58.2, -14.0), 4.20, 2.65, 5405),
        ((56.4, -12.5), (60.4, 4.5),   4.00, 2.45, 5406),
    ]:
        z5h.add_organic_trimmed_hedge_full(
            ab.bm, ab.uv, h_p0, h_p1, rel_h,
            width=h_w, height=h_h, core_mat_idx=M_HCORE, leaf_mat_idx=M_HLEAF, seed=h_sd, leaf_card_size=0.96,
        )

    z_js = rel_h(44.2, -39.0) + 0.04
    for bjx in (43.0, 44.6, 46.2):
        pb.add_cyl_uv(ab, Vector((bjx, -39.5, min(z_js - 0.20, rel_rd(bjx, -39.5) - 0.40, rel_h(bjx, -39.5) - 0.40))), Vector((bjx, -39.5, z_js + 0.90)), 0.042, 0.042, 8, M_WHT)
        for z_rb in (0.48, 0.72):
            pb.add_cyl_uv(ab, Vector((bjx, -39.5, z_js + z_rb)), Vector((bjx, -39.5, z_js + z_rb + 0.12)), 0.045, 0.045, 8, M_RED)
    z_vk = rel_h(41.8, -32.5)
    ab.add_box((41.4, -33.2, z_vk - 0.30), (42.1, -32.0, z_vk + 0.22), M_CDRK)
    ab.add_box((41.45, -33.15, z_vk + 0.22), (42.05, -32.05, z_vk + 1.32), M_CONC)
    upk.add_muelltonne_row(ab.bm, ab.uv, (42.2, -34.2, z_vk + 0.02), math.radians(15.0), 2, M_ANTH, [M_ANTH, M_YEL])

    # ==========================================================================
    # PART 2: COMMENT #16 - EXACT 1:1 SATELLITE NORTHERN COMMERCIAL COMPLEX ROOFS
    #         (Praxis Bigos + Titan Tattoo + Gil Schwartz + Visviva Sports NE Cluster)
    #         Calibrated to compact true north extent by = +18.2 .. +21.0 so lush green park
    #         canopy frames the top ~22% of compare_02 1:1 with REAL!
    # ==========================================================================
    # Northern green park lawn & shrub understory framing top of compare_02 (bx = -66.0 .. +50.0, by = 16.5 .. 42.5)
    np_xs = [-66.0, -52.5, -38.0, -24.0, -10.0, 4.0, 18.0, 32.0, 46.5]
    np_ys = [16.5, 22.5, 31.0, 42.0]
    for ix_np in range(len(np_xs) - 1):
        xa_n, xb_n = np_xs[ix_np], np_xs[ix_np + 1]
        for iy_np in range(len(np_ys) - 1):
            ya_n, yb_n = np_ys[iy_np], np_ys[iy_np + 1]
            if xa_n < -53.2 and yb_n <= 26.2:
                continue  # Keep Parking 2 (#10) unobstructed up to by = 25.8!
            if xa_n >= 45.0 and yb_n <= 27.0:
                continue  # Keep Visviva east Schuckert-Str. Parking 1 (#9) unobstructed!
            if any(_hits_fsb_asph_local(qx, qy, pad=0.25) for qx, qy in [(xa_n, ya_n), (xb_n, ya_n), (xb_n, yb_n), (xa_n, yb_n)]):
                continue
            ab.add_quad(
                Vector((xa_n, ya_n, rel_h(xa_n, ya_n) + 0.035)),
                Vector((xb_n, ya_n, rel_h(xb_n, ya_n) + 0.035)),
                Vector((xb_n, yb_n, rel_h(xb_n, yb_n) + 0.035)),
                Vector((xa_n, yb_n, rel_h(xa_n, yb_n) + 0.035)),
                [(xa_n * 0.3, ya_n * 0.3), (xb_n * 0.3, ya_n * 0.3), (xb_n * 0.3, yb_n * 0.3), (xa_n * 0.3, yb_n * 0.3)],
                M_GRASS,
            )
    for nh_0, nh_1, nh_sd in [
        ((-50.5, 20.2), (-20.0, 21.2), 5611),
        ((-18.0, 21.0), (8.0, 21.6),   5612),
        ((10.0, 19.2),  (34.0, 20.2),  5613),
    ]:
        z5h.add_organic_trimmed_hedge_full(
            ab.bm, ab.uv, nh_0, nh_1, rel_h,
            width=4.10, height=3.05, core_mat_idx=M_HCORE, leaf_mat_idx=M_HLEAF, seed=nh_sd, leaf_card_size=1.15,
        )

    # 1) PRAXIS BIGOS NW COMPLEX (bx = -53.2 .. -29.8, by = +4.45 .. +18.2):
    bg_hx0, bg_hx1 = -53.2, -41.6
    bg_cx0, bg_cx1 = -41.6, -29.8
    bg_y_can0, bg_y_can1 = 4.45, 5.40
    bg_y_hall1, bg_y_court1 = 18.20, 17.40

    add_pitched_gable_pavilion(
        ab, bg_hx0, bg_hx1, bg_y_can1, bg_y_hall1,
        Z_SK, 8.85, 10.95, M_WPLST, M_SEAM, M_ANTH, M_GALV,
        ridge_along_y=True, overhang=0.38,
    )
    z_bg_ct = 7.92
    cop_bg = 0.36
    ab.add_box((bg_cx0 - 0.10, bg_y_can1, Z_SK), (bg_cx1 + 0.15, bg_y_court1, z_bg_ct), M_WPLST, uv_scale=3.0, skip_faces=("bottom",))
    ab.add_box((bg_cx0 - 0.06, bg_y_can1 - 0.06, z_bg_ct), (bg_cx1 + 0.06, bg_y_can1 - 0.06 + cop_bg, z_bg_ct + 0.34), M_WHT)
    ab.add_box((bg_cx0 - 0.06, bg_y_court1 + 0.06 - cop_bg, z_bg_ct), (bg_cx1 + 0.06, bg_y_court1 + 0.06, z_bg_ct + 0.34), M_WHT)
    ab.add_box((bg_cx0 - 0.06, bg_y_can1 + cop_bg - 0.06, z_bg_ct), (bg_cx0 - 0.06 + cop_bg, bg_y_court1 - cop_bg + 0.06, z_bg_ct + 0.34), M_WHT)
    ab.add_box((bg_cx1 + 0.06 - cop_bg, bg_y_can1 + cop_bg - 0.06, z_bg_ct), (bg_cx1 + 0.06, bg_y_court1 - cop_bg + 0.06, z_bg_ct + 0.34), M_WHT)
    ab.add_box((bg_cx0 + 0.24, bg_y_can1 + 0.24, z_bg_ct + 0.04), (bg_cx1 - 0.20, 7.05, z_bg_ct + 0.24), M_SEAM)
    ab.add_quad(
        Vector((bg_cx0 + 0.24, 7.05, z_bg_ct + 0.14)),
        Vector((bg_cx1 - 0.24, 7.05, z_bg_ct + 0.14)),
        Vector((bg_cx1 - 0.24, bg_y_court1 - 0.24, z_bg_ct + 0.14)),
        Vector((bg_cx0 + 0.24, bg_y_court1 - 0.24, z_bg_ct + 0.14)),
        [(0, 0), (3.2, 0), (3.2, 3.8), (0, 3.8)], M_BIGOS_GRAVEL,
    )
    for skx_b, sky_b in [(-37.8, 10.2), (-34.6, 14.4)]:
        ab.add_box((skx_b - 0.42, sky_b - 0.42, z_bg_ct + 0.14), (skx_b + 0.42, sky_b + 0.42, z_bg_ct + 0.35), M_CONC)
    ab.add_box((-37.2, 8.2, z_bg_ct + 0.14), (-36.95, 16.0, z_bg_ct + 0.26), M_GALV)

    z_bg_can = 5.18
    ab.add_box((bg_hx0, bg_y_can0, Z_SK), (bg_cx1 + 0.10, bg_y_can1 + 0.12, z_bg_can - 0.24), M_WPLST, uv_scale=3.0, skip_faces=("bottom",))
    ab.add_box((bg_hx0 - 0.08, bg_y_can0 - 0.08, z_bg_can - 0.24), (bg_cx1 + 0.08, bg_y_can1 + 0.05, z_bg_can), M_WHT)

    # 2) WEST-CENTRAL N-S STANDING-SEAM BLUE-GREY CONNECTOR HALL (bx = -29.8 .. -19.6, by = 1.0 .. 19.2) + SW L-STEP
    add_pitched_gable_pavilion(ab, -29.8, -19.6, 1.0, 19.2, Z_SK, 9.20, 11.55, M_WPLST, M_SEAM, M_ANTH, M_GALV, ridge_along_y=True, overhang=0.38)
    ab.add_box((-32.2, 0.4, Z_SK), (-27.0, 5.4, 8.75), M_WPLST, uv_scale=3.0, skip_faces=("bottom",))
    ab.add_box((-32.32, 0.28, 8.75), (-26.88, 5.52, 9.02), M_WHT)
    ab.add_quad(Vector((-32.08, 0.50, 9.05)), Vector((-27.12, 0.50, 9.05)),
                Vector((-27.12, 5.30, 9.05)), Vector((-32.08, 5.30, 9.05)), [(0, 0), (2.0, 0), (2.0, 1.8), (0, 1.8)], M_SEAM)

    # 3) TITAN TATTOO & GIL SCHWARTZ CENTER COURTYARD COMPLEX (bx = -19.6 .. +7.8, by = 3.2 .. 18.8):
    ab.add_box((-19.6, 9.2, Z_SK), (6.2, 18.8, 8.55), M_WPLST, uv_scale=3.0, skip_faces=("bottom",))
    ab.add_box((-19.6, 17.4, 8.55), (6.2, 18.8, 8.98), M_SEAM)
    ab.add_box((4.4, 15.2, 8.55), (6.2, 18.8, 8.98), M_SEAM)
    ab.add_box((-19.65, 18.65, 8.55), (6.25, 18.88, 9.06), M_WHT)
    ab.add_box((6.05, 15.2, 8.55), (6.28, 18.88, 9.06), M_WHT)
    ab.add_box((4.4, 10.8, Z_SK), (7.8, 15.2, 8.45), M_WPLST, uv_scale=3.0, skip_faces=("bottom",))
    ab.add_quad(
        Vector((-19.3, 10.8, 8.68)), Vector((4.4, 10.8, 8.68)),
        Vector((4.4, 17.4, 8.68)), Vector((-19.3, 17.4, 8.68)),
        [(0, 0), (6.5, 0), (6.5, 2.2), (0, 2.2)], M_FLAT,
    )
    ab.add_quad(
        Vector((4.3, 10.8, 8.58)), Vector((7.6, 10.8, 8.58)),
        Vector((7.6, 15.1, 8.58)), Vector((4.3, 15.1, 8.58)),
        [(0, 0), (1.2, 0), (1.2, 1.5), (0, 1.5)], M_FLAT,
    )
    for sk_tx, sk_ty in [(-14.2, 13.6), (-9.6, 14.8), (-4.8, 13.5), (0.6, 14.6)]:
        ab.add_box((sk_tx - 0.34, sk_ty - 0.34, 8.68), (sk_tx + 0.34, sk_ty + 0.34, 8.88), M_WHT)

    # Central E-W light blue-grey standing-seam corridor roof (by = 9.0 .. 10.9)
    add_pitched_gable_pavilion(ab, -19.5, 7.9, 9.0, 10.9, 7.20, 8.95, 9.42, M_WPLST, M_SEAM, M_WHT, M_GALV, ridge_along_y=False, overhang=0.16)

    # Recessed Gil Schwartz planted west courtyard (-19.2 .. -12.6, by = 4.9 .. 9.0, z = 4.65 m) + dark mossy roof (-12.6 .. +7.7)
    ab.add_box((-19.4, 4.9, Z_SK), (-12.5, 9.0, 4.60), M_WPLST, uv_scale=2.8, skip_faces=("bottom",))
    ab.add_quad(Vector((-19.2, 5.0, 4.64)), Vector((-12.6, 5.0, 4.64)),
                Vector((-12.6, 8.9, 4.64)), Vector((-19.2, 8.9, 4.64)), [(0, 0), (2.2, 0), (2.2, 1.4), (0, 1.4)], M_HPAV)
    z5h.add_organic_trimmed_hedge_full(
        ab.bm, ab.uv, (-18.4, 6.8), (-13.6, 7.4), lambda _x, _y: 4.64,
        width=1.70, height=1.25, core_mat_idx=M_HCORE, leaf_mat_idx=M_HLEAF, seed=5621, leaf_card_size=0.62,
    )
    ab.add_box((-12.6, 4.9, Z_SK), (7.8, 9.0, 7.55), M_WPLST, uv_scale=3.0, skip_faces=("bottom",))
    ab.add_box((-12.7, 4.8, 7.55), (-12.35, 9.0, 7.82), M_WHT)
    ab.add_quad(
        Vector((-12.35, 5.05, 7.64)), Vector((7.65, 5.05, 7.64)),
        Vector((7.65, 8.90, 7.64)), Vector((-12.35, 8.90, 7.64)),
        [(0, 0), (5.5, 0), (5.5, 1.4), (0, 1.4)], M_FLAT,
    )

    # Narrow south ribbed skylight gallery along Parkhaus North parapet (bx = -19.4 .. +7.8, by = 3.2 .. 4.95)
    ab.add_box((-19.5, 3.2, Z_SK), (7.8, 4.98, 7.05), M_WPLST, uv_scale=3.0, skip_faces=("bottom",))
    ab.add_box((-19.55, 3.08, 7.05), (7.85, 5.02, 7.28), M_WHT)
    ab.add_quad(
        Vector((-19.4, 3.24, 7.30)), Vector((7.7, 3.24, 7.30)),
        Vector((7.7, 4.88, 7.30)), Vector((-19.4, 4.88, 7.30)),
        [(0, 0), (9.0, 0), (9.0, 0.8), (0, 0.8)], M_CONC,
    )
    xr_g = -18.2
    while xr_g < 7.2:
        ab.add_box((xr_g - 0.04, 3.18, 7.28), (xr_g + 0.04, 4.94, 7.37), M_GALV)
        xr_g += 1.85

    # 4) CENTER-EAST SHORTER N-S STANDING-SEAM BLUE-GREY GABLE PAVILION (bx = +7.8 .. +17.4, by = 3.2 .. 16.8)
    add_pitched_gable_pavilion(ab, 7.8, 17.4, 3.2, 16.8, Z_SK, 9.05, 11.35, M_WPLST, M_SEAM, M_ANTH, M_GALV, ridge_along_y=True, overhang=0.36)

    # 5) VISVIVA SPORTS EAST DARK MOSSY-GRAVEL WING + RECESSED WHITE-RIMMED RECTANGULAR LIGHTWELL ATRIUM
    #    (bx = +17.4 .. +35.0, by = 5.0 .. 16.8; lightwell at bx = +26.0 .. +32.0, by = 9.0 .. 12.6!)
    ve_x0, ve_x1 = 17.4, 35.0
    lw_x0, lw_x1, lw_y0, lw_y1 = 26.0, 32.0, 9.0, 12.6
    ab.add_box((ve_x0, 7.0, Z_SK), (lw_x0, 15.4, 8.35), M_WPLST, uv_scale=3.0, skip_faces=("bottom",))
    ab.add_box((lw_x1, 7.0, Z_SK), (ve_x1, 15.4, 8.35), M_WPLST, uv_scale=3.0, skip_faces=("bottom",))
    ab.add_box((lw_x0, 7.0, Z_SK), (lw_x1, lw_y0, 8.35), M_WPLST, uv_scale=3.0, skip_faces=("bottom",))
    ab.add_box((lw_x0, lw_y1, Z_SK), (lw_x1, 15.4, 8.35), M_WPLST, uv_scale=3.0, skip_faces=("bottom",))
    ab.add_quad(Vector((lw_x0, lw_y0, 4.80)), Vector((lw_x1, lw_y0, 4.80)),
                Vector((lw_x1, lw_y1, 4.80)), Vector((lw_x0, lw_y1, 4.80)), [(0, 0), (1, 0), (1, 1), (0, 1)], M_ANTH)
    ab.add_box((lw_x0 - 0.26, lw_y0 - 0.26, 8.35), (lw_x1 + 0.26, lw_y0 + 0.04, 8.68), M_WHT)
    ab.add_box((lw_x0 - 0.26, lw_y1 - 0.04, 8.35), (lw_x1 + 0.26, lw_y1 + 0.26, 8.68), M_WHT)
    ab.add_box((lw_x0 - 0.26, lw_y0 + 0.04, 8.35), (lw_x0 + 0.04, lw_y1 - 0.04, 8.68), M_WHT)
    ab.add_box((lw_x1 - 0.04, lw_y0 + 0.04, 8.35), (lw_x1 + 0.26, lw_y1 - 0.04, 8.68), M_WHT)
    for rx_a, rx_b, ry_a, ry_b in [
        (ve_x0 + 0.15, lw_x0 - 0.22, 7.2, 15.3),
        (lw_x1 + 0.22, ve_x1 - 0.15, 7.2, 15.3),
        (lw_x0 - 0.22, lw_x1 + 0.22, 7.2, lw_y0 - 0.22),
        (lw_x0 - 0.22, lw_x1 + 0.22, lw_y1 + 0.22, 15.3),
    ]:
        ab.add_quad(
            Vector((rx_a, ry_a, 8.44)), Vector((rx_b, ry_a, 8.44)),
            Vector((rx_b, ry_b, 8.44)), Vector((rx_a, ry_b, 8.44)),
            [(0, 0), ((rx_b - rx_a) / 3.2, 0), ((rx_b - rx_a) / 3.2, (ry_b - ry_a) / 3.2), (0, (ry_b - ry_a) / 3.2)],
            M_FLAT,
        )
    ab.add_box((ve_x0, 15.3, Z_SK), (ve_x1, 16.8, 8.75), M_SEAM, skip_faces=("bottom",))
    ab.add_box((ve_x0 - 0.05, 16.65, 8.70), (ve_x1 + 0.05, 16.88, 8.88), M_WHT)
    ab.add_box((ve_x0, 4.9, Z_SK), (28.2, 7.2, 7.65), M_WPLST, uv_scale=3.0, skip_faces=("bottom",))
    ab.add_box((ve_x0, 4.8, 7.65), (28.2, 7.2, 7.90), M_SEAM)
    ab.add_box((ve_x0, 3.2, Z_SK), (28.2, 4.9, 7.05), M_WPLST, uv_scale=3.0, skip_faces=("bottom",))
    ab.add_box((ve_x0, 3.1, 7.05), (28.2, 4.95, 7.28), M_WHT)

    # 6) NE MULTI-FACETED STANDING-SEAM BLUE-GREY CORNER COMPLEX (Visviva Sports NE + SE Stepping Hip Wing!)
    vx0, vx1 = 35.0, 45.4
    vy0, vy1 = 7.0, 17.0
    add_pitched_gable_pavilion(ab, vx0, vx1, vy0, vy1, Z_SK, 9.05, 11.50, M_WPLST, M_SEAM, M_ANTH, M_GALV, ridge_along_y=True, overhang=0.36)
    add_hipped_pavilion(ab, 30.8, 41.6, 2.8, 11.6, Z_SK, 9.10, 11.40, M_WPLST, M_SEAM, M_ANTH, M_GALV, overhang=0.36)
    add_pitched_gable_pavilion(ab, 28.0, 36.4, -1.2, 7.8, Z_SK, 8.75, 10.85, M_WPLST, M_SEAM, M_ANTH, M_GALV, ridge_along_y=True, overhang=0.34)
    ab.add_box((vx0 - 0.06, vy0 - 0.06, 4.15), (vx1 + 0.06, vy1 + 0.06, 4.52), M_SPAND)

    # Facade windows on Bigos, Ladenpassage, and Visviva Sports
    add_facade_tha7_windows(
        ab, Vector((bg_hx0, bg_y_hall1, 0.0)), Vector((0.0, -1.0, 0.0)), bg_y_hall1 - bg_y_can1,
        [1.15, 5.05], 2.10, 1.55, 5, M_THA7, M_REV, M_GALV, M_CONC, seed=5241, kind="office",
    )
    add_facade_tha7_windows(
        ab, Vector((bg_hx0, bg_y_can0, 0.0)), Vector((1.0, 0.0, 0.0)), bg_cx1 - bg_hx0,
        [1.10], 2.05, 1.85, 6, M_THA7, M_REV, M_GALV, M_CONC, seed=5242, kind="office",
    )
    add_facade_tha7_windows(ab, Vector((vx0, vy0, 0.0)), Vector((1.0, 0.0, 0.0)), vx1 - vx0,
                            [1.15, 5.15], 2.15, 1.95, 3, M_THA7, M_REV, M_GALV, M_CONC, seed=5201, kind="office")
    add_facade_tha7_windows(ab, Vector((vx1, vy0, 0.0)), Vector((0.0, 1.0, 0.0)), vy1 - vy0,
                            [1.15, 5.15], 2.20, 1.65, 3, M_THA7, M_REV, M_GALV, M_CONC, seed=5202, kind="office")
    add_facade_tha7_windows(ab, Vector((7.8, 3.2, 0.0)), Vector((1.0, 0.0, 0.0)), 9.6,
                            [5.20], 2.15, 1.80, 3, M_THA7, M_REV, M_GALV, M_CONC, seed=5204, kind="office")
    add_facade_tha7_windows(ab, Vector((-19.2, 3.2, 0.0)), Vector((1.0, 0.0, 0.0)), 26.5,
                            [5.05], 2.15, 1.65, 7, M_THA7, M_REV, M_GALV, M_CONC, seed=5205, kind="office")
    ab.add_box((vx1 - 0.04, 8.8, 3.82), (vx1 + 1.45, 15.2, 4.10), M_CONC)
    for ty_r in (9.4, 12.0, 14.6):
        pb.add_cyl_uv(ab, Vector((vx1 + 0.04, ty_r, 5.15)), Vector((vx1 + 1.35, ty_r, 4.06)), 0.022, 0.022, 6, M_GALV)
    ab.add_box((vx1 + 0.02, 9.2, 7.25), (vx1 + 0.16, 15.0, 8.95), M_ANTH)
    pb.add_uv_quad(ab, (vx1 + 0.17, 9.3, 7.30), (vx1 + 0.17, 14.9, 7.30),
                   (vx1 + 0.17, 14.9, 8.90), (vx1 + 0.17, 9.3, 8.90), UV_VISVIVA, M_ATLS)

    # Reddish-tan paved pedestrian courtyard passage separating Orthopaedie (oy1=-0.20) & Bigos (by=+4.45)
    psg_xs = [-66.5, -54.2, -44.6, -31.8, -27.7]
    for ip_s in range(len(psg_xs) - 1):
        xa, xb = psg_xs[ip_s], psg_xs[ip_s + 1]
        ya, yb = -0.22, bg_y_can0 + 0.05
        if _hits_fsb_asph_local(xa, ya) or _hits_fsb_asph_local(xa, yb):
            continue
        ab.add_quad(
            Vector((xa, ya, rel_h(xa, ya) + 0.055)),
            Vector((xb, ya, rel_h(xb, ya) + 0.055)),
            Vector((xb, yb, rel_h(xb, yb) + 0.055)),
            Vector((xa, yb, rel_h(xa, yb) + 0.055)),
            [(xa * 0.45, ya * 0.45), (xb * 0.45, ya * 0.45), (xb * 0.45, yb * 0.45), (xa * 0.45, yb * 0.45)],
            M_RED_PAVER,
        )
        for yc_p in (ya + 0.08, yb - 0.08):
            ab.add_quad(
                Vector((xa, yc_p - 0.07, rel_h(xa, yc_p) + 0.068)),
                Vector((xb, yc_p - 0.07, rel_h(xb, yc_p) + 0.068)),
                Vector((xb, yc_p + 0.07, rel_h(xb, yc_p) + 0.068)),
                Vector((xa, yc_p + 0.07, rel_h(xa, yc_p) + 0.068)),
                [(0, 0), (2, 0), (2, 0.2), (0, 0.2)], M_CONC,
            )

    # ==========================================================================
    # PART 2C: COMMENT #10 ("where is parking 2") & COMMENT #9 ("where is parking 1")
    #   - #10 (Parking 2): Wide unobstructed dark-asphalt perpendicular parking lot immediately
    #     west of Praxis Bigos (bx = -68.4 .. -53.5 -> wx = 573.3 .. 588.2, strictly east of
    #     live .fsb Rudolf-Diesel-Str. asphalt max 571.80 -> 0 road_hits!), with 8 bright white
    #     perpendicular parking stalls, 3D concrete wheelstops, drive aisle & entrance throat!
    #   - #9 (Parking 1): 3 recessed dark-asphalt perpendicular parking bays along the WEST side
    #     of Rudolf-Diesel-Strasse (strictly west of live .fsb GM_ASPHALT -> 0 road_hits!) with
    #     crisp white perpendicular stall lines, wheelstops & concrete curbs!
    # ==========================================================================
    pk_x_w, pk_x_e = -68.30, -53.55
    pk_ys = [4.45, 10.2, 15.8, 20.6, 25.85]
    for ip_k in range(len(pk_ys) - 1):
        ya, yb = pk_ys[ip_k], pk_ys[ip_k + 1]
        z00 = rel_h(pk_x_w, ya) + 0.055
        z10 = rel_h(pk_x_e, ya) + 0.055
        z11 = rel_h(pk_x_e, yb) + 0.055
        z01 = rel_h(pk_x_w, yb) + 0.055
        v_uv_k = (yb - ya) / 4.2
        ab.add_quad(
            Vector((pk_x_w, ya, z00)), Vector((pk_x_e, ya, z10)),
            Vector((pk_x_e, yb, z11)), Vector((pk_x_w, yb, z01)),
            [(0, 0), (3.2, 0), (3.2, v_uv_k), (0, v_uv_k)], M_RD_ASPH,
        )
        ab.add_quad(
            Vector((pk_x_e, ya, z10 + 0.05)), Vector((bg_hx0 + 0.02, ya, z10 + 0.05)),
            Vector((bg_hx0 + 0.02, yb, z11 + 0.05)), Vector((pk_x_e, yb, z11 + 0.05)),
            [(0, 0), (0.3, 0), (0.3, v_uv_k), (0, v_uv_k)], M_CONC,
        )
        if not (15.6 <= ya and yb <= 20.8):
            ab.add_quad(
                Vector((pk_x_w - 0.18, ya, z00 + 0.085)), Vector((pk_x_w, ya, z00 + 0.085)),
                Vector((pk_x_w, yb, z01 + 0.085)), Vector((pk_x_w - 0.18, yb, z01 + 0.085)),
                [(0, 0), (0.2, 0), (0.2, v_uv_k), (0, v_uv_k)], M_CONC,
            )
    for yc_end in (4.45, 25.85):
        zc_w = rel_h(pk_x_w, yc_end) + 0.085
        zc_e = rel_h(pk_x_e, yc_end) + 0.085
        ab.add_quad(
            Vector((pk_x_w - 0.18, yc_end - 0.10, zc_w)), Vector((pk_x_e, yc_end - 0.10, zc_e)),
            Vector((pk_x_e, yc_end + 0.10, zc_e)), Vector((pk_x_w - 0.18, yc_end + 0.10, zc_w)),
            [(0, 0), (3.2, 0), (3.2, 0.2), (0, 0.2)], M_CONC,
        )
    # 8 bright white perpendicular parking stalls spanning FULL height of #10 (by = 4.85 .. 25.45) along west half!
    st_w_x0, st_w_x1 = -68.10, -62.50
    for st_wy0, st_wy1, n_bg_w in [(4.85, 15.45, 4), (20.45, 25.45, 2)]:
        st_wdy = (st_wy1 - st_wy0) / float(n_bg_w)
        for ksi in range(n_bg_w + 1):
            ys_k = st_wy0 + ksi * st_wdy
            zs_w = rel_h(st_w_x0, ys_k) + 0.075
            zs_e = rel_h(st_w_x1, ys_k) + 0.075
            ab.add_quad(
                Vector((st_w_x0, ys_k - 0.085, zs_w)), Vector((st_w_x1, ys_k - 0.085, zs_e)),
                Vector((st_w_x1, ys_k + 0.085, zs_e)), Vector((st_w_x0, ys_k + 0.085, zs_w)),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHT,
            )
            ab.add_quad(
                Vector((st_w_x1 - 0.08, ys_k - 0.30, zs_e)), Vector((st_w_x1 + 0.08, ys_k - 0.30, zs_e)),
                Vector((st_w_x1 + 0.08, ys_k + 0.30, zs_e)), Vector((st_w_x1 - 0.08, ys_k + 0.30, zs_e)),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHT,
            )
            if ksi < n_bg_w:
                ym_ws = ys_k + 0.5 * st_wdy
                z_ws = rel_h(st_w_x0 + 0.65, ym_ws) + 0.058
                ab.add_box((st_w_x0 + 0.55, ym_ws - 0.80, z_ws), (st_w_x0 + 0.72, ym_ws + 0.80, z_ws + 0.075), M_CONC)
    n_bg_e = 5
    st_ey0, st_ey1 = 4.95, 17.75
    st_edy = (st_ey1 - st_ey0) / float(n_bg_e)
    for ksi in range(n_bg_e + 1):
        ys_k = st_ey0 + ksi * st_edy
        zs_w = rel_h(-58.65, ys_k) + 0.074
        zs_e = rel_h(pk_x_e - 0.04, ys_k) + 0.074
        ab.add_quad(
            Vector((-58.65, ys_k - 0.075, zs_w)), Vector((pk_x_e - 0.04, ys_k - 0.075, zs_e)),
            Vector((pk_x_e - 0.04, ys_k + 0.075, zs_e)), Vector((-58.65, ys_k + 0.075, zs_w)),
            [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHT,
        )

    # #9: Flush +1.8 cm dark-asphalt resurfacing patch over the baked .fsb white 'DE'/'30' marking artifact
    # on Rudolf-Diesel-Strasse (wx = 563.5..566.3, wz = -91.3..-87.3 -> bx = -78.2..-75.4, by = +0.4..+4.4, 0 road_hits!)
    de_x0, de_x1, de_y0, de_y1 = -78.20, -75.40, 0.40, 4.40
    ab.add_quad(
        Vector((de_x0, de_y0, rel_h(de_x0, de_y0) + 0.018)),
        Vector((de_x1, de_y0, rel_h(de_x1, de_y0) + 0.018)),
        Vector((de_x1, de_y1, rel_h(de_x1, de_y1) + 0.018)),
        Vector((de_x0, de_y1, rel_h(de_x0, de_y1) + 0.018)),
        [(0, 0), (0.8, 0), (0.8, 1.2), (0, 1.2)], M_RD_ASPH,
    )

    # #9 (Parking 1): Recessed dark-asphalt perpendicular parking pockets along WEST side of Rudolf-Diesel-Strasse
    # (strictly west of live .fsb GM_ASPHALT -> 0 road_hits!)
    for p1_y0, p1_y1, n_p1 in [(-41.0, -21.5, 8), (-16.5, 10.5, 11), (13.5, 39.5, 11)]:
        dy_p1 = (p1_y1 - p1_y0) / float(n_p1)
        for ip1 in range(n_p1):
            ya1 = p1_y0 + ip1 * dy_p1
            yb1 = ya1 + dy_p1
            xw_e_a = _fsb_rd_west_bx(ya1) - 0.14
            xw_e_b = _fsb_rd_west_bx(yb1) - 0.14
            xw_e = min(xw_e_a, xw_e_b)
            xw_w = xw_e - 5.20
            if any(_hits_fsb_asph_local(qx, qy, pad=0.06) for qx, qy in [(xw_w, ya1), (xw_e, ya1), (xw_e, yb1), (xw_w, yb1)]):
                continue
            z00 = rel_h(xw_w, ya1) + 0.048
            z10 = rel_h(xw_e, ya1) + 0.042
            z11 = rel_h(xw_e, yb1) + 0.042
            z01 = rel_h(xw_w, yb1) + 0.048
            ab.add_quad(
                Vector((xw_w, ya1, z00)), Vector((xw_e, ya1, z10)),
                Vector((xw_e, yb1, z11)), Vector((xw_w, yb1, z01)),
                [(0, 0), (1.4, 0), (1.4, 0.7), (0, 0.7)], M_RD_ASPH,
            )
            ab.add_quad(
                Vector((xw_w - 1.45, ya1, z00 + 0.065)), Vector((xw_w, ya1, z00 + 0.065)),
                Vector((xw_w, yb1, z01 + 0.065)), Vector((xw_w - 1.45, yb1, z01 + 0.065)),
                [(0, 0), (0.6, 0), (0.6, 0.7), (0, 0.7)], M_CONC,
            )
            # Crisp white perpendicular stall stripe + eastern entrance tick visible on left edge of compare_02!
            ab.add_quad(
                Vector((xw_w + 0.10, ya1 - 0.09, z00 + 0.018)), Vector((xw_e - 0.04, ya1 - 0.09, z10 + 0.018)),
                Vector((xw_e - 0.04, ya1 + 0.09, z10 + 0.018)), Vector((xw_w + 0.10, ya1 + 0.09, z00 + 0.018)),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHT,
            )
            ab.add_quad(
                Vector((xw_e - 0.22, ya1, z10 + 0.017)), Vector((xw_e - 0.06, ya1, z10 + 0.017)),
                Vector((xw_e - 0.06, yb1, z11 + 0.017)), Vector((xw_e - 0.22, yb1, z11 + 0.017)),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHT,
            )
            if ip1 == n_p1 - 1:
                ab.add_quad(
                    Vector((xw_w + 0.10, yb1 - 0.09, z01 + 0.018)), Vector((xw_e - 0.04, yb1 - 0.09, z11 + 0.018)),
                    Vector((xw_e - 0.04, yb1 + 0.09, z11 + 0.018)), Vector((xw_w + 0.10, yb1 + 0.09, z01 + 0.018)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHT,
                )

    # Seamless landscaped grass verge & concrete sidewalk east of Rudolf-Diesel-Str. west of Orthopaedie (#14 understory)
    ow_ys = [-41.5, -33.0, -25.4, -18.0, -10.0, -2.0, 4.40]
    for iow in range(len(ow_ys) - 1):
        ya, yb = ow_ys[iow], ow_ys[iow + 1]
        xw_l = -68.4
        xw_r = -58.5 if yb <= -25.0 else -55.45
        if not any(_hits_fsb_asph_local(xw_l, qy, pad=0.15) for qy in (ya, yb)):
            ab.add_quad(
                Vector((xw_l, ya, rel_h(xw_l, ya) + 0.036)),
                Vector((xw_r, ya, rel_h(xw_r, ya) + 0.045)),
                Vector((xw_r, yb, rel_h(xw_r, yb) + 0.045)),
                Vector((xw_l, yb, rel_h(xw_l, yb) + 0.036)),
                [(xw_l * 0.35, ya * 0.35), (xw_r * 0.35, ya * 0.35), (xw_r * 0.35, yb * 0.35), (xw_l * 0.35, yb * 0.35)],
                M_GRASS,
            )
        if yb > -25.0:
            ab.add_quad(
                Vector((-55.45, ya, rel_h(-55.45, ya) + 0.052)),
                Vector((-54.15, ya, rel_h(-54.15, ya) + 0.052)),
                Vector((-54.15, yb, rel_h(-54.15, yb) + 0.052)),
                Vector((-55.45, yb, rel_h(-55.45, yb) + 0.052)),
                [(0, 0), (0.6, 0), (0.6, (yb - ya) * 0.4), (0, (yb - ya) * 0.4)], M_CONC,
            )
    # Continuous lush 3D understory shrub/hedge belt along east side of Rudolf-Diesel-Str. (#14)
    for hp0_w, hp1_w, hw_w, hh_w, hsd_w in [
        ((-64.20, -40.5), (-63.80, -24.0), 3.10, 2.25, 5503),
        ((-63.60, -23.8), (-63.40, -10.0), 3.10, 2.35, 5504),
        ((-63.40, -9.8),  (-63.20, 3.8),   3.10, 2.35, 5505),
    ]:
        z5h.add_organic_trimmed_hedge_full(
            ab.bm, ab.uv, hp0_w, hp1_w, rel_h,
            width=hw_w, height=hh_w, core_mat_idx=M_HCORE, leaf_mat_idx=M_HLEAF, seed=hsd_w, leaf_card_size=0.96,
        )

    # ==========================================================================
    # PART 3: COMMENTS #15, #11 & #7 - "ORTHOPAEDIE AM ZOB" ASYMMETRIC H-PLAN,
    #         WEATHERED MATTE TAUPE-GREY GRAVEL ROOFS, PAVED MUELLPLATZ (#11) &
    #         DETAILED TERRACOTTA SE FACADE CORNER (#7)!
    # ==========================================================================
    ox0, ox1 = -54.2, -31.8
    ox_w1 = -44.6   # West wing east wall (9.6 m wide)
    ox_e0 = -41.6   # East wing west wall (9.8 m wide, central H-bridge = 3.0 m)
    oy0_e, oy1 = -25.4, -0.2
    oy0_w = -19.8   # Asymmetric H-plan: East wing extends 5.6 m further south than West wing!
    z_oc_fl, z_oc_top = 0.35, 8.15
    cop_w = 0.40    # Wide bright-white 40 cm perimeter parapet copings (1:1 step_338 sat!)

    def _add_flat_roof_with_white_coping(rx_a, rx_b, ry_a, ry_b, z_top_r, roof_mat=M_OROOF):
        zc0, zc1 = z_top_r, z_top_r + 0.38
        ab.add_box((rx_a - 0.08, ry_a - 0.08, zc0), (rx_b + 0.08, ry_a + cop_w - 0.08, zc1), M_WHT)
        ab.add_box((rx_a - 0.08, ry_b - cop_w + 0.08, zc0), (rx_b + 0.08, ry_b + 0.08, zc1), M_WHT)
        ab.add_box((rx_a - 0.08, ry_a + cop_w - 0.08, zc0), (rx_a + cop_w - 0.08, ry_b - cop_w + 0.08, zc1), M_WHT)
        ab.add_box((rx_b - cop_w + 0.08, ry_a + cop_w - 0.08, zc0), (rx_b + 0.08, ry_b - cop_w + 0.08, zc1), M_WHT)
        zr_g = z_top_r + 0.15
        ia, ib = rx_a + cop_w - 0.08, rx_b - cop_w + 0.08
        ja, jb = ry_a + cop_w - 0.08, ry_b - cop_w + 0.08
        ab.add_quad(
            Vector((ia, ja, zr_g)), Vector((ib, ja, zr_g)),
            Vector((ib, jb, zr_g)), Vector((ia, jb, zr_g)),
            [(0, 0), ((ib - ia) / 3.2, 0), ((ib - ia) / 3.2, (jb - ja) / 3.2), (0, (jb - ja) / 3.2)],
            roof_mat,
        )

    # 1) West Wing w/ distinctive bright light-grey/white recessed SE rooftop terrace & stepped south entrance bay!
    ab.add_box((ox0, oy0_w, Z_SK), (ox_w1, oy1, z_oc_top), M_CPLST, uv_scale=3.0, skip_faces=("bottom",))
    _add_flat_roof_with_white_coping(ox0, ox_w1, oy0_w, oy1, z_oc_top, M_OROOF)
    # Recessed bright light-grey SE rooftop terrace zone on West Wing (bx = -48.5 .. -44.6, by = -19.8 .. -12.6, 1:1 sat!)
    ab.add_box((-48.6, oy0_w - 0.05, z_oc_top + 0.14), (ox_w1 + 0.06, -12.6, z_oc_top + 0.34), M_CONC)
    ab.add_box((-48.65, -12.75, z_oc_top + 0.14), (ox_w1 + 0.06, -12.50, z_oc_top + 0.42), M_WHT)
    # Stepped lower white south entrance projection on West Wing (bx = -51.4 .. -44.6, by = -21.8 .. -19.8)
    ab.add_box((-51.4, -21.8, Z_SK), (ox_w1 + 0.10, oy0_w + 0.10, 4.65), M_WPLST, uv_scale=3.0, skip_faces=("bottom",))
    _add_flat_roof_with_white_coping(-51.4, ox_w1 + 0.05, -21.8, oy0_w + 0.05, 4.65, M_CONC)

    # 2) Central H-Connecting Bridge w/ smooth light-grey flat roof (NOT gravel-brown! 1:1 sat!)
    ab.add_box((ox_w1 - 0.10, -17.2, Z_SK), (ox_e0 + 0.10, -7.8, z_oc_top - 0.95), M_WPLST, uv_scale=3.0, skip_faces=("bottom",))
    _add_flat_roof_with_white_coping(ox_w1 - 0.05, ox_e0 + 0.05, -17.2, -7.8, z_oc_top - 0.95, M_CONC)

    # 3) East Wing (asymmetric L-stepped north-west notch + longer south reach to oy0_e = -25.4 + south grey canopy!)
    ab.add_box((ox_e0, oy0_e, Z_SK), (-39.8, -7.8, z_oc_top), M_CPLST, uv_scale=3.0, skip_faces=("bottom",))
    ab.add_box((-39.8, oy0_e, Z_SK), (ox1, oy1, z_oc_top), M_CPLST, uv_scale=3.0, skip_faces=("bottom",))
    _add_flat_roof_with_white_coping(ox_e0, ox1, oy0_e, -7.8, z_oc_top, M_OROOF)
    _add_flat_roof_with_white_coping(-39.8, ox1, -8.1, oy1, z_oc_top, M_OROOF)
    # Cover internal coping seam between (-39.8..ox1) north & south halves cleanly
    ab.add_quad(
        Vector((-39.4, -8.25, z_oc_top + 0.16)), Vector((ox1 - 0.32, -8.25, z_oc_top + 0.16)),
        Vector((ox1 - 0.32, -7.35, z_oc_top + 0.16)), Vector((-39.4, -7.35, z_oc_top + 0.16)),
        [(0, 0), (2.4, 0), (2.4, 0.3), (0, 0.3)], M_OROOF,
    )
    # Stepped lower light-grey south terrace/canopy along East Wing south face (by = -26.6 .. -25.4)
    ab.add_box((ox_e0 + 0.2, -26.65, 3.85), (ox1 - 0.2, oy0_e + 0.10, 4.22), M_CONC)
    ab.add_box((ox_e0 + 0.14, -26.72, 4.18), (ox1 - 0.14, -26.52, 4.32), M_WHT)

    # Subtle rooftop drainage seam lines & small skylight domes on Orthopaedie roofs (#15 1:1!)
    ab.add_box((-49.6, -12.2, z_oc_top + 0.15), (-49.45, -0.6, z_oc_top + 0.20), M_CONC)
    ab.add_box((-35.8, -24.8, z_oc_top + 0.15), (-35.65, -0.6, z_oc_top + 0.20), M_CONC)
    for sk_x, sk_y in [(-50.8, -6.2), (-51.0, -14.8), (-36.4, -5.2), (-36.6, -18.2)]:
        ab.add_box((sk_x - 0.32, sk_y - 0.32, z_oc_top + 0.15), (sk_x + 0.32, sk_y + 0.32, z_oc_top + 0.32), M_WHT)

    # 4) COMMENT #7: ARCHITECTURAL UPGRADE OF ORTHOPAEDIE SE TERRACOTTA FACADE CORNER PEEKING AT FAR-LEFT OF COMPARE_01!
    #    - Warm terracotta-salmon plaster wall w/ light-grey concrete lower corner pilaster/plinth,
    #    - Deep recessed dark-framed clinic windows w/ crisp projecting white sills & lintel trim,
    #    - Overhanging white profiled eaves soffit + dark anthracite fascia + half-round galvanized gutter
    #      + curved zinc swan-neck rainwater downpipe dropping down the SE corner, topped by matte dark-grey roof!
    se_x0, se_x1 = ox1 - 0.10, -29.32
    se_y0, se_y1 = -25.10, -20.80
    z_se_eave = 5.88
    ab.add_box((se_x0, se_y0, Z_SK), (se_x1, se_y1, z_se_eave), M_TERRA, uv_scale=2.8, skip_faces=("bottom",))
    # Light-grey stone/concrete corner quoin pilaster & ground plinth on lower story (1:1 crop_01_ufo_stair_wall.jpg far-left!)
    ab.add_box((se_x1 - 0.36, se_y0 - 0.04, Z_SK), (se_x1 + 0.04, se_y0 + 0.42, 2.72), M_CONC)
    ab.add_box((se_x0, se_y0 - 0.03, Z_SK), (se_x1 + 0.03, se_y1 + 0.03, 0.72), M_CONC)
    # Crisp overhanging white eaves soffit + dark anthracite upper fascia trim + matte dark-grey flat roof top
    ab.add_box((se_x0 - 0.10, se_y0 - 0.34, z_se_eave), (se_x1 + 0.34, se_y1 + 0.28, z_se_eave + 0.18), M_WHT)
    ab.add_box((se_x0 - 0.12, se_y0 - 0.38, z_se_eave + 0.18), (se_x1 + 0.38, se_y1 + 0.32, z_se_eave + 0.30), M_ANTH)
    ab.add_quad(
        Vector((se_x0, se_y0 - 0.28, z_se_eave + 0.31)), Vector((se_x1 + 0.28, se_y0 - 0.28, z_se_eave + 0.31)),
        Vector((se_x1 + 0.28, se_y1 + 0.22, z_se_eave + 0.31)), Vector((se_x0, se_y1 + 0.22, z_se_eave + 0.31)),
        [(0, 0), (1.2, 0), (1.2, 1.5), (0, 1.5)], M_FLAT,
    )
    # Galvanized gutter along south & east eaves + curved zinc swan-neck downpipe down SE corner!
    pb.add_cyl_uv(ab, Vector((se_x0, se_y0 - 0.38, z_se_eave + 0.16)), Vector((se_x1 + 0.38, se_y0 - 0.38, z_se_eave + 0.16)), 0.055, 0.055, 6, M_GALV)
    pb.add_cyl_uv(ab, Vector((se_x1 + 0.38, se_y0 - 0.38, z_se_eave + 0.16)), Vector((se_x1 + 0.38, se_y1 + 0.28, z_se_eave + 0.16)), 0.055, 0.055, 6, M_GALV)
    p_dp_top = Vector((se_x1 + 0.32, se_y0 - 0.30, z_se_eave + 0.12))
    p_dp_elb = Vector((se_x1 + 0.07, se_y0 - 0.07, z_se_eave - 0.22))
    p_dp_bot = Vector((se_x1 + 0.07, se_y0 - 0.07, -0.35))
    pb.add_cyl_uv(ab, p_dp_top, p_dp_elb, 0.044, 0.042, 8, M_GALV)
    pb.add_cyl_uv(ab, p_dp_elb, p_dp_bot, 0.042, 0.042, 8, M_GALV)
    for z_clp in (1.2, 2.8, 4.4):
        ab.add_box((se_x1 - 0.02, se_y0 - 0.11, z_clp - 0.03), (se_x1 + 0.12, se_y0 + 0.02, z_clp + 0.03), M_ANTH)
    # White inter-story cornice band + crisp corner window trim on SE corner (#7)
    ab.add_box((se_x0 - 0.04, se_y0 - 0.06, 2.72), (se_x1 + 0.08, se_y1 + 0.06, 2.86), M_WHT)
    for z_w0, z_w1 in [(1.05, 2.52), (3.24, 4.88)]:
        twk.add_tha7_recessed_window(
            ab, Vector((se_x0 + 0.10, se_y0, 0.0)), Vector((1.0, 0.0, 0.0)), 0.45, 2.10, z_w0, z_w1,
            M_THA7, M_REV, M_WHT, variant="win_2pane", seed=5319, mode="surface", depth=0.18, has_sill=True,
        )
        twk.add_tha7_recessed_window(
            ab, Vector((se_x1, se_y0, 0.0)), Vector((0.0, 1.0, 0.0)), 0.28, 2.35, z_w0, z_w1,
            M_THA7, M_REV, M_WHT, variant="win_2pane", seed=5320, mode="surface", depth=0.18, has_sill=True,
        )

    # 5) COMMENT #11 ("here is place for trashcans") & BROAD SOUTH PAVED FORECOURT WALKWAY (#20):
    #    Terminates cleanly at north curb of lay-by pocket (by = -37.65 -> wz = -49.25) with crisp border!
    ew_ys = [-37.65, -32.0, -26.5, -21.5, -17.2]
    for iy_o in range(len(ew_ys) - 1):
        ya, yb = ew_ys[iy_o], ew_ys[iy_o + 1]
        xa, xb = -46.6, -41.4
        ab.add_quad(
            Vector((xa, ya, plaza_grass_z(xa, ya) + 0.036)), Vector((xb, ya, plaza_grass_z(xb, ya) + 0.036)),
            Vector((xb, yb, plaza_grass_z(xb, yb) + 0.036)), Vector((xa, yb, plaza_grass_z(xa, yb) + 0.036)),
            [(0, ya * 0.4), (2.0, ya * 0.4), (2.0, yb * 0.4), (0, yb * 0.4)], M_CONC,
        )
    # East branch footpath along south front of Orthopaedie East Wing (bx = -41.4 .. -31.8, by = -28.6 .. -26.5)
    z_efp = plaza_grass_z(-36.5, -27.5) + 0.038
    ab.add_quad(
        Vector((-41.4, -28.6, z_efp)), Vector((-31.8, -28.6, z_efp)),
        Vector((-31.8, -26.5, z_efp)), Vector((-41.4, -26.5, z_efp)),
        [(0, 0), (3.5, 0), (3.5, 0.8), (0, 0.8)], M_CONC,
    )
    # West utility footpath connecting Muellplatz (#11) out toward Rudolf-Diesel-Strasse sidewalk
    z_wfp = plaza_grass_z(-56.0, -25.5) + 0.040
    ab.add_quad(
        Vector((-58.5, -26.4, z_wfp)), Vector((-53.5, -26.4, z_wfp)),
        Vector((-53.5, -24.6, z_wfp)), Vector((-58.5, -24.6, z_wfp)),
        [(0, 0), (1.8, 0), (1.8, 0.6), (0, 0.6)], M_CONC,
    )

    # #11 Paved Muellplatz courtyard (bx = -53.6 .. -46.5, by = -28.8 .. -22.2)
    mp_x0, mp_x1 = -53.6, -46.5
    mp_y0, mp_y1 = -28.8, -22.2
    z_mp = plaza_grass_z(0.5 * (mp_x0 + mp_x1), 0.5 * (mp_y0 + mp_y1)) + 0.042
    ab.add_quad(
        Vector((mp_x0, mp_y0, z_mp)), Vector((mp_x1, mp_y0, z_mp)),
        Vector((mp_x1, mp_y1, z_mp)), Vector((mp_x0, mp_y1, z_mp)),
        [(0, 0), (2.6, 0), (2.6, 2.4), (0, 2.4)], M_RAMP_SLAB,
    )
    # North, South & West concrete screen walls (1.62 m tall) w/ crisp white/yellow-tinted top coping!
    ab.add_box((mp_x0, mp_y1 - 0.24, z_mp - 0.35), (mp_x1 - 0.35, mp_y1, z_mp + 1.58), M_CONC)
    ab.add_box((mp_x0 - 0.04, mp_y1 - 0.28, z_mp + 1.58), (mp_x1 - 0.32, mp_y1 + 0.04, z_mp + 1.68), M_WHT)
    ab.add_box((mp_x0, mp_y0, z_mp - 0.35), (mp_x1 - 0.35, mp_y0 + 0.24, z_mp + 1.58), M_CONC)
    ab.add_box((mp_x0 - 0.04, mp_y0 - 0.04, z_mp + 1.58), (mp_x1 - 0.32, mp_y0 + 0.28, z_mp + 1.68), M_WHT)
    ab.add_box((mp_x0, mp_y0 + 0.24, z_mp - 0.35), (mp_x0 + 0.24, mp_y1 - 0.24, z_mp + 1.58), M_CONC)
    ab.add_box((mp_x0 - 0.04, mp_y0 + 0.20, z_mp + 1.58), (mp_x0 + 0.28, mp_y1 - 0.20, z_mp + 1.68), M_WHT)
    # 2 large 1100L dark commercial waste dumpsters along north wall + 4 wheeled 240L bins along south wall!
    for dmp_x, lid_mat in [(-52.1, M_ANTH), (-49.6, M_BIN_BLUE)]:
        ab.add_box((dmp_x - 0.68, mp_y1 - 1.38, z_mp - 1.20), (dmp_x + 0.68, mp_y1 - 0.34, z_mp + 1.24), M_ANTH)
        ab.add_box((dmp_x - 0.72, mp_y1 - 1.42, z_mp + 1.24), (dmp_x + 0.72, mp_y1 - 0.30, z_mp + 1.36), lid_mat)
    for b_idx, (bn_x, bn_lid) in enumerate([(-52.4, M_YEL), (-51.2, M_YEL), (-50.0, M_BIN_BLUE), (-48.8, M_ANTH)]):
        ab.add_box((bn_x - 0.34, mp_y0 + 0.34, z_mp - 1.20), (bn_x + 0.34, mp_y0 + 1.04, z_mp + 1.04), M_ANTH)
        ab.add_box((bn_x - 0.37, mp_y0 + 0.31, z_mp + 1.04), (bn_x + 0.37, mp_y0 + 1.07, z_mp + 1.13), bn_lid)

    gap_ys = [-29.5, -21.0, -12.0, -3.0, 3.0]
    for iy_g in range(len(gap_ys) - 1):
        ya, yb = gap_ys[iy_g], gap_ys[iy_g + 1]
        xa, xb = ox1 - 0.05, px0 + 0.05
        ab.add_quad(
            Vector((xa, ya, rel_h(xa, ya) + 0.045)), Vector((xb, ya, rel_h(xb, ya) + 0.045)),
            Vector((xb, yb, rel_h(xb, yb) + 0.045)), Vector((xa, yb, rel_h(xa, yb) + 0.045)),
            [(0, ya * 0.4), (1.6, ya * 0.4), (1.6, yb * 0.4), (0, yb * 0.4)], M_HPAV,
        )
    z5h.add_organic_trimmed_hedge_full(
        ab.bm, ab.uv, (-31.3, -30.2), (-31.1, -25.4), rel_h,
        width=1.45, height=1.65, core_mat_idx=M_HCORE, leaf_mat_idx=M_HLEAF, seed=5321, leaf_card_size=0.46,
    )

    for zb_o in (z_oc_fl + 2.55, z_oc_fl + 5.15):
        ab.add_box((ox0 - 0.06, oy0_w - 0.06, zb_o), (ox_w1 + 0.06, oy1 + 0.06, zb_o + 0.24), M_SPAND)
        ab.add_box((-39.8 - 0.06, oy0_e - 0.06, zb_o), (ox1 + 0.06, oy1 + 0.06, zb_o + 0.24), M_SPAND)
    for dx_o, dy_o in [(ox0 - 0.06, oy0_w + 0.2), (ox1 + 0.06, oy0_e + 0.2)]:
        pb.add_cyl_uv(ab, Vector((dx_o, dy_o, -0.40)), Vector((dx_o, dy_o, z_oc_top + 0.15)), 0.048, 0.048, 6, M_GALV)

    z_ortho_fls = [z_oc_fl + 0.65, z_oc_fl + 3.25, z_oc_fl + 5.80]
    add_facade_tha7_windows(ab, Vector((ox_e0, oy0_e, 0.0)), Vector((1.0, 0.0, 0.0)), ox1 - ox_e0,
                            z_ortho_fls, 2.05, 1.55, 3, M_THA7, M_REV, M_GALV, M_CONC, seed=5301, kind="office")
    add_facade_tha7_windows(ab, Vector((ox0, oy0_w, 0.0)), Vector((1.0, 0.0, 0.0)), ox_w1 - ox0,
                            z_ortho_fls, 2.05, 1.55, 3, M_THA7, M_REV, M_GALV, M_CONC, seed=5302, kind="office")
    add_facade_tha7_windows(ab, Vector((ox0, oy1, 0.0)), Vector((0.0, -1.0, 0.0)), oy1 - oy0_w,
                            z_ortho_fls, 2.15, 1.55, 5, M_THA7, M_REV, M_GALV, M_CONC, seed=5303, kind="office")
    add_facade_tha7_windows(ab, Vector((ox1, -19.8, 0.0)), Vector((0.0, 1.0, 0.0)), oy1 - (-19.8),
                            z_ortho_fls, 2.15, 1.55, 5, M_THA7, M_REV, M_GALV, M_CONC, seed=5304, kind="office")
    add_facade_tha7_windows(ab, Vector((ox_w1, oy1, 0.0)), Vector((-1.0, 0.0, 0.0)), ox_w1 - ox0,
                            z_ortho_fls, 1.95, 1.55, 3, M_THA7, M_REV, M_GALV, M_CONC, seed=5305, kind="office")
    add_facade_tha7_windows(ab, Vector((ox1, oy1, 0.0)), Vector((-1.0, 0.0, 0.0)), ox1 - (-39.8),
                            z_ortho_fls, 1.85, 1.55, 3, M_THA7, M_REV, M_GALV, M_CONC, seed=5306, kind="office")
    ab.add_box((-40.8, oy0_e - 0.16, z_oc_fl + 5.10), (-33.4, oy0_e - 0.02, z_oc_fl + 6.65), M_ANTH)
    pb.add_uv_quad(ab, (-40.72, oy0_e - 0.175, z_oc_fl + 5.14), (-33.48, oy0_e - 0.175, z_oc_fl + 5.14),
                   (-33.48, oy0_e - 0.175, z_oc_fl + 6.61), (-40.72, oy0_e - 0.175, z_oc_fl + 6.61), UV_ORTHO, M_ATLS)
    ab.add_box((-40.4, oy0_e - 0.14, z_oc_fl + 2.50), (-33.8, oy0_e - 0.02, z_oc_fl + 3.55), M_ANTH)
    pb.add_uv_quad(ab, (-40.32, oy0_e - 0.155, z_oc_fl + 2.54), (-33.88, oy0_e - 0.155, z_oc_fl + 2.54),
                   (-33.88, oy0_e - 0.155, z_oc_fl + 3.51), (-40.32, oy0_e - 0.155, z_oc_fl + 3.51), UV_BRANDAU, M_ATLS)

    mesh = bpy.data.meshes.new("ZOB_Parkhaus_VisViva_v11")
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new("ZOB_Parkhaus_VisViva_v11", mesh)
    bpy.context.scene.collection.objects.link(obj)
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)

    blend_path = os.path.join(EXPORT_DIR, "zob_visviva_sports.blend")
    raw_glb = os.path.join(EXPORT_DIR, "zob_visviva_sports_raw.glb")
    final_glb = os.path.join(LANDMARKS_DIR, "zob_visviva_sports.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )
    orig_b, comp_b = fsu.compact_and_validate_glb(
        raw_glb, final_glb, max_mb=3.42, max_opaque_side=448, max_alpha_side=1024, jpeg_quality=78,
    )
    ok, rep = rc.validate_glb_hard_gates(final_glb, max_mib=3.45)
    print(f"[Z5 PARKHAUS/VISVIVA ULTRA] {tris:,} tris | {rep['size_mib']:.3f} MiB (raw {orig_b/1048576:.2f} MiB) | imgs={rep['image_count']} | ok={ok} errs={rep['errors']}")
    assert ok, f"Hard gate failure: {rep['errors']}"
    sync_z5_aerial_trees_v15(_live_asph_pv)


def sync_z5_aerial_trees_v15(live_asph_tris):
    """Calibrates Z5 aerial zob_v10_tree_* placements for Comments #12, #13, #14, #16, #17, #19:
      - #12: Clears trees blocking Praxis Bigos west parking lot (#10)!
      - #13: Removes isolated tree (zob_v10_tree_parkhaus_1) in open SW lawn south of Orthopaedie!
      - #14: Forms continuous dense 7-tree green canopy row along east side of Rudolf-Diesel-Strasse!
      - #16: Places 3 mature northern park canopy trees north of Bigos / Titan Tattoo / Visviva!
      - #17 & #19: Clears 5 excess trees burying the curved east turnaround roadway & Wheelset Island
        (leaving 1 crisp round mature broadleaf tree centered on Wheelset Island!), relocating 2 into
        the wide eastern Schuckert-Strasse tree belt!
      Verifies ZERO road_hits before atomic landmarks.json update!
    """
    import json
    with open(rc.LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    by_id = {b["id"]: dict(b) for b in lm.get("buildings", [])}

    tree_updates = {
        # #12 + #13 + #14 -> dense overlapping lush 7-tree broadleaf canopy belt along east side of Rudolf-Diesel-Strasse!
        "zob_v10_tree_rudolf_1":   (578.80, -84.80, 1.32, "tree_broadleaf_lod1.glb"),
        "zob_v10_tree_rudolf_2":   (578.60, -77.60, 1.36, "tree_oak_lod1.glb"),
        "zob_v10_tree_rudolf_3":   (578.40, -70.40, 1.34, "tree_broadleaf_lod1.glb"),
        "zob_v10_tree_rudolf_4":   (578.20, -63.20, 1.38, "tree_oak_lod1.glb"),
        "zob_v10_tree_rudolf_5":   (578.00, -56.00, 1.36, "tree_broadleaf_lod1.glb"),
        "zob_v10_tree_parkhaus_1": (577.80, -48.80, 1.32, "tree_oak_lod1.glb"),
        "zob_v10_tree_rudolf_6":   (577.20, -41.80, 1.26, "tree_broadleaf_lod1.glb"),
        # #16 northern park lush tree canopy framing top ~22% of compare_02 (wz = -109.6..-111.0, strictly north of roofs!)
        "zob_v10_tree_friedens_screen_1": (607.50, -110.20, 1.54, "tree_oak_lod1.glb"),
        "zob_v10_tree_friedens_screen_2": (633.00, -110.80, 1.55, "tree_broadleaf_lod1.glb"),
        "zob_v10_tree_friedens_1":        (660.50, -109.40, 1.50, "tree_oak_lod1.glb"),
        # #17 eastern Schuckert-Strasse lush green belt + #19/#33 single compact tree on Wheelset Island!
        "zob_v10_tree_friedens_2":        (698.50, -78.50, 1.24, "tree_broadleaf_lod1.glb"),
        "zob_v10_tree_friedens_screen_3": (700.20, -64.00, 1.26, "tree_oak_lod1.glb"),
        "zob_v10_tree_island_hero":       (674.30, -39.90, 0.68, "tree_broadleaf_lod1.glb"),
        # #4 compare_01 right-side foreground lawn tall ~13 m birch tree reaching up into the #4 sky area!
        "zob_v10_tree_parkhaus_2":        (635.50, -49.80, 1.02, "tree_birch_lod1.glb"),
        "zob_v10_tree_parkhaus_3":        (642.00, -50.20, 0.90, "tree_birch_lod1.glb"),
        # #31 taller Pfarramt corner street tree + #47 two deciduous street trees south of tram tracks in compare_05!
        "zob_v10_tree_pfarramt_1":        (712.50, -35.60, 0.84, "tree_broadleaf_lod1.glb"),
        "zob_v10_tree_cb_front_1":        (704.00,   9.20, 0.78, "tree_linden_lod1.glb"),
        "zob_v10_tree_cb_front_2":        (711.80,   9.20, 0.82, "tree_broadleaf_lod1.glb"),
        # #18 exactly 4 neat back-edge trees along southern grass verge of western bus apron (wx = 598..655)!
        "zob_v10_tree_verge_1":           (599.00, -18.60, 0.50, "tree_birch_lod1.glb"),
        "zob_v10_tree_verge_2":           (616.00, -18.62, 0.46, "tree_linden_lod1.glb"),
        "zob_v10_tree_verge_3":           (633.50, -18.76, 0.46, "tree_linden_lod1.glb"),
        "zob_v10_tree_verge_4":           (650.50, -18.92, 0.50, "tree_birch_lod1.glb"),
    }
    phantom_tree_ids = {
        "zob_v10_tree_wheelset_west_1",
        "zob_v10_tree_wheelset_west_2",
        "zob_v10_tree_verge_5",
        "zob_v10_tree_verge_6",
    }

    def _pt_hits_asph(px, pz):
        for xmin, xmax, zmin, zmax, x0t, z0t, x1t, z1t, x2t, z2t in live_asph_tris:
            if xmin <= px <= xmax and zmin <= pz <= zmax:
                d0 = (px - x1t) * (z0t - z1t) - (x0t - x1t) * (pz - z1t)
                d1 = (px - x2t) * (z1t - z2t) - (x1t - x2t) * (pz - z2t)
                d2 = (px - x0t) * (z2t - z0t) - (x2t - x0t) * (pz - z0t)
                if not (((d0 < 0) or (d1 < 0) or (d2 < 0)) and ((d0 > 0) or (d1 > 0) or (d2 > 0))):
                    return True
        return False

    upserts = []
    for tid, (nx, nz, nsc, nglb) in tree_updates.items():
        assert not _pt_hits_asph(nx, nz), f"Tree {tid} at ({nx}, {nz}) hits live FSB asphalt!"
        if tid in by_id:
            ent = dict(by_id[tid])
        else:
            ent = {
                "id": tid,
                "yOffset": -0.08,
                "yawDeg": 135.0,
                "radius": 240.0,
            }
        ent["x"] = round(float(nx), 2)
        ent["z"] = round(float(nz), 2)
        ent["groundAnchor"] = [round(float(nx), 2), round(float(nz), 2)]
        ent["scale"] = round(float(nsc), 2)
        ent["glb"] = nglb
        upserts.append(ent)

    if upserts or phantom_tree_ids:
        tot = rc.update_landmarks_locked(upserts, ids_to_remove=phantom_tree_ids)
        print(f"[Z5 TREE SYNC v15] Updated {len(upserts)} aerial trees & removed {len(phantom_tree_ids)} phantom sidewalk trees (total landmarks={tot})")


if __name__ == "__main__":
    build_zob_visviva_parkhaus_v11()
