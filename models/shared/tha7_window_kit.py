# -*- coding: utf-8 -*-
"""
Reusable 3D Recessed THA-7 Photorealistic German Window Kit for DriveSim 3.0.0.

Extrapolates House #7's (Theodor-Heuss-Allee 7) photorealistic white-PVC German windows
onto any custom Blender landmark across Baunatal, Kassel, Germany, and Eastern Europe.

Provides:
  - make_tha7_window_material(): packs zero-margin 4x2 `window_atlas_de.jpg` under
    material name `THA7WindowAtlasDE` (automatically matched by C++ LandmarkRenderer's
    pixel-exact glass-only 4x2 night emission shader).
  - make_spandrel_material(): dedicated opaque dark-anthracite `SpandrelPanelDE`
    for stairwell spandrels (Bruestungen), strictly 0 night emission.
  - pick_tha7_variant(): deterministic per-(seed, floor, col) selection across all 8
    photorealistic THA-7 window variants with proportion-aware heuristics.
  - add_tha7_recessed_window(): true 3D recessed reveal (0.16..0.22 m) + projecting
    sloped aluminum Fensterbank sill + crisp 4x2 UV mapping (supports both cut-wall
    `recessed` mode and solid-wall `surface` shadow-box mode + multi-floor stairwells
    with separate `SpandrelPanelDE` spandrels!).
"""

import os
import bpy
from mathutils import Vector

THA7_ATLAS_PATH = (
    "/home/user/Documents/driving-simulator.blend/"
    "docs/game_assets/textures/window_atlas_de.jpg"
)

# Zero-margin 4x2 Blender bottom-up UVs (2 px anti-bleed inset inside each 256x256 cell).
# Row 0 (top of image -> v in [0.5, 1.0]): 2-pane, 3-pane houseplant, half-Rollladen, bath.
# Row 1 (bot of image -> v in [0.0, 0.5]): 2-pane warm mirror, French balcony, 3-pane mirror, dark blinds.
THA7_CELL_UVS = {
    "win_2pane":        (0.002, 0.504, 0.248, 0.996),
    "win_3pane":        (0.252, 0.504, 0.498, 0.996),
    "win_rollladen":    (0.502, 0.504, 0.748, 0.996),
    "win_bath":         (0.752, 0.504, 0.998, 0.996),
    "win_2pane_warm":   (0.002, 0.004, 0.248, 0.496),
    "win_balcony":      (0.252, 0.004, 0.498, 0.496),
    "win_3pane_mirror": (0.502, 0.004, 0.748, 0.496),
    "win_2pane_blinds": (0.752, 0.004, 0.998, 0.496),
}

# Alias map so legacy Baunatal opening keys resolve cleanly into the 4x2 atlas
THA7_KEY_ALIASES = {
    "win_2pane":        "win_2pane",
    "win_3pane":        "win_3pane",
    "win_rollladen":    "win_rollladen",
    "win_bath":         "win_bath",
    "win_balcony":      "win_balcony",
    "win_2pane_warm":   "win_2pane_warm",
    "win_3pane_mirror": "win_3pane_mirror",
    "win_2pane_blinds": "win_2pane_blinds",
    "win_stairwell":    "win_2pane",
}


def make_tha7_window_material(name="THA7WindowAtlasDE", roughness=0.24, spec=0.62, tint=None):
    """Creates & packs the shared 4x2 photorealistic THA-7 window atlas PBR material."""
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec

    if not os.path.exists(THA7_ATLAS_PATH):
        raise FileNotFoundError(f"Missing THA-7 4x2 window atlas: {THA7_ATLAS_PATH}")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(THA7_ATLAS_PATH, check_existing=True)
    # Avoid `"atlas"` in image name so GLB compactor keeps this photo texture as compact baseline JPEG (~110 KB) rather than bloated PNG
    tex.image.name = "tha7_windows_de"
    tex.image.pack()
    if tint is not None:
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (*tint, 1.0)
        links.new(tex.outputs["Color"], mix.inputs[6])
        links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def make_spandrel_material(name="SpandrelPanelDE", color=(0.055, 0.060, 0.068), roughness=0.52, metallic=0.10):
    """Creates dedicated opaque dark-anthracite Bruestung spandrel material (strictly 0 night glow)."""
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.34
    return mat


def _det_hash01(seed, floor_idx, col_idx):
    """Fast deterministic integer hash returning float in [0, 1)."""
    h = (int(seed) * 374761393 + int(floor_idx) * 668265263 + int(col_idx) * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h ^= (h >> 16)
    return (h & 0xFFFF) / 65536.0


def pick_tha7_variant(seed, floor_idx, col_idx, width=1.45, height=1.40, kind="residential"):
    """Deterministically picks one of the 8 photorealistic THA-7 window variants."""
    r = _det_hash01(seed, floor_idx, col_idx)
    if kind == "balcony" or (height >= 1.95 and width >= 1.10 and height / max(width, 0.1) >= 1.15):
        return "win_balcony"
    if kind == "bath" or (width <= 0.92 and height <= 1.45):
        return "win_bath" if r < 0.72 else "win_2pane_blinds"
    if kind == "stairwell":
        return "win_2pane" if r < 0.55 else "win_2pane_warm"
    if kind == "office":
        if width >= 2.20:
            if r < 0.34:
                return "win_3pane_mirror"
            if r < 0.64:
                return "win_3pane"
            if r < 0.84:
                return "win_2pane_blinds"
            return "win_2pane"
        if r < 0.36:
            return "win_2pane_blinds"
        if r < 0.64:
            return "win_2pane"
        if r < 0.84:
            return "win_2pane_warm"
        return "win_rollladen"

    # Residential / hotel / mixed-use authentic German variety
    if width >= 2.25:
        if r < 0.30:
            return "win_3pane"
        if r < 0.56:
            return "win_3pane_mirror"
        if r < 0.74:
            return "win_2pane"
        if r < 0.86:
            return "win_2pane_warm"
        if r < 0.94:
            return "win_rollladen"
        return "win_2pane_blinds"

    if r < 0.25:
        return "win_2pane"
    if r < 0.49:
        return "win_2pane_warm"
    if r < 0.65:
        return "win_3pane"
    if r < 0.78:
        return "win_3pane_mirror"
    if r < 0.89:
        return "win_rollladen"
    if r < 0.97:
        return "win_2pane_blinds"
    return "win_bath"


def _add_sloped_aluminum_sill(ab, pt_fn, x0, x1, z0, depth_back, sill_mat, s_ov=0.025, s_out=0.055, s_th=0.036, depth_bot=0.0):
    """Adds a genuine 5-face projecting sloped aluminum Fensterbank sill with drip edge."""
    # pt_fn(x, z, d_in): positive d_in goes inward (-n_out), negative d_in projects outward (+n_out)
    p_fl = pt_fn(x0 - s_ov, z0 + 0.005, -s_out)
    p_fr = pt_fn(x1 + s_ov, z0 + 0.005, -s_out)
    p_bl = pt_fn(x0 - s_ov, z0 + 0.015, depth_back)
    p_br = pt_fn(x1 + s_ov, z0 + 0.015, depth_back)
    p_fl_b = p_fl - Vector((0.0, 0.0, s_th))
    p_fr_b = p_fr - Vector((0.0, 0.0, s_th))
    p_bl_b = pt_fn(x0 - s_ov, z0 + 0.005 - s_th, depth_bot)
    p_br_b = pt_fn(x1 + s_ov, z0 + 0.005 - s_th, depth_bot)
    u_s = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    ab.add_quad(p_bl, p_fl, p_fr, p_br, u_s, sill_mat)      # sloped top shelf (+Z/+n)
    ab.add_quad(p_fl_b, p_fr_b, p_fr, p_fl, u_s, sill_mat)  # front drip fascia (+n)
    ab.add_quad(p_bl_b, p_br_b, p_fr_b, p_fl_b, u_s, sill_mat)  # bottom soffit (-Z)
    ab.add_quad(p_bl_b, p_fl_b, p_fl, p_bl, u_s, sill_mat)  # left end cap
    ab.add_quad(p_fr_b, p_br_b, p_br, p_fr, u_s, sill_mat)  # right end cap


def add_tha7_recessed_window(
    ab,
    origin,
    u_dir,
    x0,
    x1,
    z0,
    z1,
    win_mat,
    reveal_mat,
    sill_mat,
    variant=None,
    seed=101,
    floor_idx=0,
    col_idx=0,
    kind="residential",
    depth=0.16,
    has_sill=True,
    mode="recessed",
    spandrel_mat=None,
    frame_mat=None,
    n_bays_x=None,
    n_bays_z=1,
    uv_scale=2.2,
):
    """
    Adds a House #7-grade photorealistic 3D German window with recessed reveals & aluminum sill.

    Parameters
    ----------
    ab : ArchBuilder
    origin : Vector
        Wall baseline anchor point.
    u_dir : Vector
        Horizontal wall direction (n_out = u_dir x Z_up points outward from facade).
    x0, x1, z0, z1 : float
        Opening rectangle along (u_dir, +Z) relative to `origin`.
    win_mat : int
        Material index for `THA7WindowAtlasDE` (4x2 zero-margin `window_atlas_de.jpg`).
    reveal_mat : int
        Material index for the 4 recessed reveal walls (Laibung / plaster or trim).
    sill_mat : int or None
        Material index for projecting sloped aluminum Fensterbank sill (`MAT_GALV`).
    variant : str or None
        Explicit key in `THA7_CELL_UVS` (or None for deterministic `pick_tha7_variant`).
    mode : {"recessed", "surface"}
        - "recessed": true 0.16..0.22 m inward opening inside a cut wall.
        - "surface": crisp 3D proud shadow-reveal surround box on an uncut solid wall box
          (zero z-fighting, genuine recessed shadow rim + projecting sloped aluminum sill).
    spandrel_mat : int or None
        Opaque `SpandrelPanelDE` index used for lower Bruestung spandrel panels in stairwells.
    """
    u_vec = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    v_vec = Vector((0.0, 0.0, 1.0))
    n_out = u_vec.cross(v_vec).normalized()
    w = float(x1 - x0)
    h = float(z1 - z0)
    if w < 0.12 or h < 0.12:
        return

    def pt(x, z, d_in=0.0):
        return origin + u_vec * x + v_vec * z - n_out * d_in

    # Determine horizontal subdivision for wide ribbon windows (> 2.9 m) so THA-7 proportions never stretch
    if n_bays_x is None:
        n_bays_x = max(1, int(round(w / 1.95))) if w > 2.85 else 1
    n_bays_x = max(1, int(n_bays_x))
    n_bays_z = max(1, int(n_bays_z))

    def _emit_glazed_grid(gx0, gx1, gz0, gz1, d_in):
        bw = (gx1 - gx0) / n_bays_x
        bh = (gz1 - gz0) / n_bays_z
        for bz in range(n_bays_z):
            ya = gz0 + bz * bh
            yb = ya + bh
            for bx in range(n_bays_x):
                xa = gx0 + bx * bw
                xb = xa + bw
                if kind == "stairwell" and spandrel_mat is not None and bh >= 1.15:
                    # Split stairwell bay into opaque lower Bruestung spandrel (38%) + upper glazed pane (62%)
                    z_sp = ya + 0.38 * bh
                    ab.add_quad(
                        pt(xa, ya, d_in), pt(xb, ya, d_in), pt(xb, z_sp, d_in), pt(xa, z_sp, d_in),
                        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], int(spandrel_mat),
                    )
                    if frame_mat is not None:
                        # Crisp horizontal transom bar separating opaque spandrel from upper glazing
                        th = 0.045
                        ab.add_quad(
                            pt(xa, z_sp - th * 0.5, d_in - 0.012), pt(xb, z_sp - th * 0.5, d_in - 0.012),
                            pt(xb, z_sp + th * 0.5, d_in - 0.012), pt(xa, z_sp + th * 0.5, d_in - 0.012),
                            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], int(frame_mat),
                        )
                    v_key = THA7_KEY_ALIASES.get(variant, None) if variant else None
                    if not v_key:
                        v_key = pick_tha7_variant(seed, floor_idx + bz, col_idx + bx, bw, yb - z_sp, kind="stairwell")
                    u0, v0, u1, v1 = THA7_CELL_UVS[v_key]
                    ab.add_quad(
                        pt(xa, z_sp, d_in), pt(xb, z_sp, d_in), pt(xb, yb, d_in), pt(xa, yb, d_in),
                        [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], int(win_mat),
                    )
                else:
                    v_key = THA7_KEY_ALIASES.get(variant, None) if variant else None
                    if not v_key:
                        v_key = pick_tha7_variant(seed, floor_idx + bz, col_idx + bx, bw, bh, kind=kind)
                    u0, v0, u1, v1 = THA7_CELL_UVS[v_key]
                    ab.add_quad(
                        pt(xa, ya, d_in), pt(xb, ya, d_in), pt(xb, yb, d_in), pt(xa, yb, d_in),
                        [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], int(win_mat),
                    )

    if mode == "recessed":
        # Genuine 0.16..0.22 m recessed opening inside a cut wall
        _emit_glazed_grid(x0, x1, z0, z1, depth)
        ds = depth / max(uv_scale, 0.1)
        # Left jamb (+u outward)
        ab.add_quad(
            pt(x0, z0, 0.0), pt(x0, z0, depth), pt(x0, z1, depth), pt(x0, z1, 0.0),
            [(0.0, z0 / uv_scale), (ds, z0 / uv_scale), (ds, z1 / uv_scale), (0.0, z1 / uv_scale)],
            int(reveal_mat),
        )
        # Right jamb (-u outward)
        ab.add_quad(
            pt(x1, z0, depth), pt(x1, z0, 0.0), pt(x1, z1, 0.0), pt(x1, z1, depth),
            [(0.0, z0 / uv_scale), (ds, z0 / uv_scale), (ds, z1 / uv_scale), (0.0, z1 / uv_scale)],
            int(reveal_mat),
        )
        # Top lintel soffit (-Z outward)
        ab.add_quad(
            pt(x0, z1, 0.0), pt(x0, z1, depth), pt(x1, z1, depth), pt(x1, z1, 0.0),
            [(0.0, 0.0), (0.0, ds), (w / uv_scale, ds), (w / uv_scale, 0.0)],
            int(reveal_mat),
        )
        # Bottom reveal shelf (+Z outward)
        ab.add_quad(
            pt(x0, z0, depth), pt(x0, z0, 0.0), pt(x1, z0, 0.0), pt(x1, z0, depth),
            [(0.0, 0.0), (0.0, ds), (w / uv_scale, ds), (w / uv_scale, 0.0)],
            int(reveal_mat),
        )
        if has_sill and sill_mat is not None:
            _add_sloped_aluminum_sill(ab, pt, x0, x1, z0, depth - 0.01, int(sill_mat))
    else:
        # "surface" mode for solid add_box walls: crisp 3D shadow-reveal casing surround + inset THA-7 window + sloped sill
        proud = max(0.065, min(0.11, float(depth) * 0.50))
        d_glass = -0.016  # 1.6 cm proud of wall face -> zero z-fighting, deeply recessed inside +proud casing!
        d_outer = -proud
        rim = min(0.055, w * 0.06, h * 0.06)
        rev_m = int(reveal_mat)

        # Recessed photorealistic THA-7 window face seated airtight against all 4 inner reveal walls
        _emit_glazed_grid(x0, x1, z0, z1, d_glass)

        # 4 inner 3D shadow-reveal jamb/lintel/sill returns stepping from d_outer back to d_glass
        # Left inner jamb (+u)
        ab.add_quad(
            pt(x0, z0, d_outer), pt(x0, z0, d_glass), pt(x0, z1, d_glass), pt(x0, z1, d_outer),
            [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], rev_m,
        )
        # Right inner jamb (-u)
        ab.add_quad(
            pt(x1, z0, d_glass), pt(x1, z0, d_outer), pt(x1, z1, d_outer), pt(x1, z1, d_glass),
            [(0, 0), (0.2, 0), (0.2, 1), (0, 1)], rev_m,
        )
        # Top inner lintel soffit (-Z)
        ab.add_quad(
            pt(x0, z1, d_outer), pt(x0, z1, d_glass), pt(x1, z1, d_glass), pt(x1, z1, d_outer),
            [(0, 0), (0, 0.2), (1, 0.2), (1, 0)], rev_m,
        )
        # Outer thin architectural casing face (4 narrow strips around window at d_outer)
        fm = int(frame_mat) if frame_mat is not None else rev_m
        for bx0, bx1, bz0, bz1 in [
            (x0 - rim, x1 + rim, z1, z1 + rim),
            (x0 - rim, x0, z0, z1),
            (x1, x1 + rim, z0, z1),
            (x0 - rim, x1 + rim, z0 - rim * 0.6, z0),
        ]:
            ab.add_quad(
                pt(bx0, bz0, d_outer), pt(bx1, bz0, d_outer), pt(bx1, bz1, d_outer), pt(bx0, bz1, d_outer),
                [(0, 0), (1, 0), (1, 1), (0, 1)], fm,
            )
        # Outer casing return edges embedding +2.5 cm into wall surface (zero floating seam even if origin is +1 cm proud)
        d_embed = 0.025
        ab.add_quad(pt(x0 - rim, z1 + rim, d_outer), pt(x1 + rim, z1 + rim, d_outer),
                    pt(x1 + rim, z1 + rim, d_embed), pt(x0 - rim, z1 + rim, d_embed), [(0, 0), (1, 0), (1, 1), (0, 1)], fm)
        ab.add_quad(pt(x0 - rim, z0, d_embed), pt(x0 - rim, z0, d_outer),
                    pt(x0 - rim, z1 + rim, d_outer), pt(x0 - rim, z1 + rim, d_embed), [(0, 0), (1, 0), (1, 1), (0, 1)], fm)
        ab.add_quad(pt(x1 + rim, z0, d_outer), pt(x1 + rim, z0, d_embed),
                    pt(x1 + rim, z1 + rim, d_embed), pt(x1 + rim, z1 + rim, d_outer), [(0, 0), (1, 0), (1, 1), (0, 1)], fm)

        if has_sill and sill_mat is not None:
            _add_sloped_aluminum_sill(
                ab, pt, x0 - rim, x1 + rim, z0, d_embed, int(sill_mat),
                s_ov=0.025, s_out=proud + 0.055, s_th=0.036, depth_bot=d_embed,
            )


def add_tha7_surface_window(
    ab,
    origin,
    u_dir,
    x0,
    x1,
    z0,
    z1,
    mat_frame,
    mat_glass,
    mat_sill=None,
    n_panes_x=2,
    n_panes_z=1,
    proud=0.055,
    tha7_win_mat=None,
    spandrel_mat=None,
    dark_glass_mat=None,
    seed=101,
    kind="residential",
    fallback_fn=None,
):
    """
    Drop-in THA-7 photorealistic upgrade for solid-wall `add_surface_grid_window` calls.

    - Preserves non-window elements verbatim via `fallback_fn` (e.g. opaque garage doors,
      solid burgundy blinds, tiny basement vents with h <= 0.65 m near ground).
    - Upgrades all residential, hotel, school, and office windows to 3D shadow-reveal
      recessed THA-7 photorealistic windows with projecting sloped aluminum sills and
      deterministic 8-variant selection.
    - Splits tall multi-story stairwell shafts into upper glazed panes + opaque
      `SpandrelPanelDE` floor spandrels.
    """
    w = float(x1 - x0)
    h = float(z1 - z0)
    z_world = float(origin.z + z0)

    # Keep opaque panels (garage doors, burgundy blinds) and tiny basement cellar slits unchanged
    is_dark_glass = (dark_glass_mat is None) or (mat_glass == dark_glass_mat)
    is_cellar = (h <= 0.68 and z_world <= 0.55)
    if tha7_win_mat is None or not is_dark_glass or is_cellar:
        if fallback_fn is not None:
            return fallback_fn(
                ab, origin, u_dir, x0, x1, z0, z1, mat_frame, mat_glass, mat_sill,
                n_panes_x=n_panes_x, n_panes_z=n_panes_z, proud=proud,
            )
        return

    # Classify architectural opening role from dimensions
    eff_kind = kind
    nbx = max(1, int(round(w / 1.95))) if w > 2.75 else 1
    nbz = 1
    if h >= 3.10 and n_panes_z >= 3:
        eff_kind = "stairwell"
        nbx = max(1, min(3, int(round(w / 1.80))))
        nbz = max(2, int(round(h / 2.70)))
    elif h >= 1.95 and mat_sill is None and w <= 3.50 and z_world >= 2.20:
        eff_kind = "balcony"
        nbx = 2 if w >= 2.60 else 1
    elif h >= 2.15 and z_world <= 0.80 and w >= 2.10:
        eff_kind = "office"
        nbx = max(1, min(3, int(round(w / 1.75))))
    elif n_panes_z >= 2 and h >= 2.10 and w <= 1.70:
        nbz = 1
        eff_kind = "office"

    floor_idx = int(round(z_world / 2.55))
    col_idx = int(round((origin.x * 1.37 + origin.y * 2.11 + 0.5 * (x0 + x1)) * 1.7))

    add_tha7_recessed_window(
        ab,
        origin=origin,
        u_dir=u_dir,
        x0=x0,
        x1=x1,
        z0=z0,
        z1=z1,
        win_mat=int(tha7_win_mat),
        reveal_mat=int(mat_frame),
        sill_mat=int(mat_sill) if mat_sill is not None else None,
        variant=None,
        seed=seed,
        floor_idx=floor_idx,
        col_idx=col_idx,
        kind=eff_kind,
        depth=max(0.14, proud * 2.6),
        has_sill=(mat_sill is not None),
        mode="surface",
        spandrel_mat=int(spandrel_mat) if spandrel_mat is not None else None,
        frame_mat=int(mat_frame),
        n_bays_x=nbx,
        n_bays_z=nbz,
    )


def upgrade_openings_to_tha7(openings, tha7_win_mat, ent_door_mat=None, spandrel_mat=None, seed=101):
    """
    Rewrites an `add_wall_with_openings()` list to use the zero-margin 4x2 `THA7WindowAtlasDE`
    for all residential windows (with deterministic 8-variant variety!) while strictly routing
    `door_entrance` onto a separate `EntranceDoorAtlasDE` material so doors and windows never mix.
    """
    upgraded = []
    for idx, op in enumerate(openings):
        nop = dict(op)
        key = nop.get("key", "")
        if "mat" in nop or "uv_dict" in nop:
            upgraded.append(nop)
            continue
        if key == "door_entrance":
            if ent_door_mat is not None:
                nop["mat"] = int(ent_door_mat)
            upgraded.append(nop)
            continue
        if key in THA7_KEY_ALIASES:
            w = float(nop["x1"]) - float(nop["x0"])
            h = float(nop["z1"]) - float(nop["z0"])
            fi = int(round(float(nop["z0"]) / 2.6))
            ci = int(round(float(nop["x0"]) * 1.3)) + idx
            if key in ("win_bath", "win_balcony", "win_rollladen"):
                chosen = key
            elif key == "win_3pane":
                chosen = "win_3pane" if _det_hash01(seed, fi, ci) < 0.55 else "win_3pane_mirror"
            elif key == "win_stairwell":
                chosen = "win_2pane"
                if spandrel_mat is not None:
                    nop["spandrel_mat"] = int(spandrel_mat)
            else:
                chosen = pick_tha7_variant(seed, fi, ci, width=w, height=h, kind="residential")
            nop["key"] = chosen
            nop["mat"] = int(tha7_win_mat)
            nop["uv_dict"] = THA7_CELL_UVS
            nop.setdefault("depth", 0.16)
        upgraded.append(nop)
    return upgraded

