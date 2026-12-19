#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baunatal Red-Zone Z4 (bz_altenritter_ne_nordhoff) 1:1 Google Street View 3D Builder.
Exports 4 DriveSim 3.0.0 GLBs (each strictly <= 3.45 MiB, 0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic, 0 baked trees):
  1. bz_z4_altenritter_altenbauna.glb     - Altenritter Str East, Hotel Baunataler Hof, Baeckerei Doering,
                                            Fachwerk #3, Modern 4F #1b, Feinbaeckerei Doehne / Fleischer Krug,
                                            Feuerwehr Altenbauna, Duenya Doener, WingTsun / Rosi Pink,
                                            Altenritter #23-#29, Birkenallee 3F Zeilenbauten, Am Stadtpark 12
  2. bz_z4_nordhoff_scirocco.glb          - Hotel Scirocco (portholes, royal-blue ribs, 3D Red VW Scirocco on roof,
                                            blue penthouse, brick+iron front fence), 10F Concrete Striped Tower (#8),
                                            Parkdeck & Colorful Spiral Staircase, #4 Colorful 4F Tower + Augenarzt,
                                            Neue Apotheke / Nimet Markt / City Doener, Kirchbaunaer Str 3-7 orange row,
                                            Lohweg / Bingeweg / Im Aehrenfeld East
  3. bz_z4_europaplatz_cineplex_aral.glb  - Cineplex Baunatal + MONOS west wing, Aral Gas Station (canopy, diamond
                                            price pylon, shop, Aral pulse EV), Stadthalle Baunatal brutalist flytower
                                            + P3 retaining deck, Babylon Grill / Raiffeisenbank, Eiscafe Cellino,
                                            Marktstrasse 2 & 4, Am Muehlenacker / An der Bauna
  4. bz_z4_streetscape_roundabouts.glb    - Big Eastern Roundabout (granite-cobble apron, grass island, splitter islands),
                                            NE Altenbauna Junction triangular island with 3D Yellow VW Beetle sculpture,
                                            Heinrich-Nordhoff basalt-gravel median, Bauna stream steel bridge guardrails,
                                            45-deg angled parking bays, Altenritter East grass/brick medians, shelters,
                                            tactile paving & hillside staircase, FEA East cobble median, 4-bay glass bus
                                            shelter, P3 concrete retaining wall, Friedhof Altenbauna slate wall & iron gate.

Also emits exact world-space collision boxes via redzone_common.export_collision_boxes("Z4", ...).
Strictly English/German (ZERO Cyrillic).
"""

import json
import math
import os
import sys
import numpy as np

import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_JSON = os.path.join(BASE_DIR, "z4_data.json")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"

UF1_DIR = os.path.join(REDZONE_DIR, "uf1_scirocco_roundabout")
for _p in (UF1_DIR, REDZONE_DIR, SHARED_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import tha7_window_kit as twk
import baunatal_core_fsb_utils as fsu
import z4_builder_lib as zb
import uf1_arch_lib as ul
import z4_hero_upgrades as zhu
import redzone_curb_smooth as rcs
import ultra_pbr_kit as upk

UP = zb.UP
SKIRT_DEPTH = zb.SKIRT_DEPTH
TILES = [(401, 398), (402, 398), (401, 399), (402, 399), (402, 400)]

ANCHORS = {
    "bz_z4_altenritter_altenbauna":     (980.0, -640.0, 360.0),
    "bz_z4_nordhoff_scirocco":          (1135.0, -370.0, 260.0),
    "bz_z4_europaplatz_cineplex_aral":  zhu.HERO_ANCHORS["bz_z4_europaplatz_cineplex_aral"],
    "bz_z4_rathaus_shell_kirchbaunaer": zhu.HERO_ANCHORS["bz_z4_rathaus_shell_kirchbaunaer"],
    "bz_z4_streetscape_roundabouts":    (1050.0, -490.0, 460.0),
}


def _add_shared_core_mats(add):
    add("WIN_THA7",    twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.22, spec=0.64))
    add("SPANDREL",    twk.make_spandrel_material("SpandrelPanelDE", color=(0.055, 0.060, 0.068), roughness=0.52, metallic=0.10))
    add("GARAGE_DOOR", zb.make_img_mat("GarageDoorSteelDE", "z4_garage_door_steel.jpg", roughness=0.50, metallic=0.16, spec=0.38))
    add("SIGNS",       zb.make_img_mat("Z4_SignsAtlas", "z4_signs_atlas.png", roughness=0.38, spec=0.40, alpha=False))
    add("PLINTH",      zb.make_solid_mat("Z4_ConcretePlinth", (0.36, 0.37, 0.36), roughness=0.88, spec=0.16))
    add("ANTHRACITE",  zb.make_solid_mat("Z4_AnthraciteTrim", (0.11, 0.12, 0.14), roughness=0.46, metallic=0.22, spec=0.38))
    add("WHITE_FRAME", zb.make_solid_mat("Z4_WhiteFrame", (0.91, 0.91, 0.89), roughness=0.36, spec=0.44))
    add("ALUM_SILL",   zb.make_solid_mat("Z4_AlumSill", (0.60, 0.62, 0.64), roughness=0.36, metallic=0.70, spec=0.48))
    add("FLAT_GRAVEL", zb.make_solid_mat("Z4_FlatRoofGravel", (0.42, 0.42, 0.40), roughness=0.92, spec=0.12))
    add("DARK_GLASS",  zb.make_solid_mat("Z4_ReflectiveGlass", (0.10, 0.16, 0.22), roughness=0.12, spec=0.86))


def _export_glb(name, ab, mats, extra_stats=None):
    obj = ab.to_object(name, mats)
    n_verts = len(obj.data.vertices)
    n_polys = len(obj.data.polygons)
    print(f"  [{name}] built {n_verts} verts, {n_polys} polys, {len(mats)} materials.")

    blend_path = os.path.join(EXPORT_DIR, f"{name}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    raw_glb = os.path.join(EXPORT_DIR, f"{name}_raw.glb")
    final_glb = os.path.join(GAME_LANDMARKS_DIR, f"{name}.glb")

    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )

    orig_sz, final_sz = None, None
    for _jq, _max_op in ((85, 1024), (78, 1024), (72, 768), (66, 640), (60, 512), (52, 448)):
        try:
            orig_sz, final_sz = fsu.compact_and_validate_glb(
                raw_glb, final_glb, max_mb=3.45, max_opaque_side=_max_op, max_alpha_side=1024, jpeg_quality=_jq,
            )
            break
        except AssertionError:
            if _jq == 52:
                raise
    ok, rep = rc.validate_glb_hard_gates(final_glb, max_mib=3.45)
    print(f"  [{name}] {final_glb}: {rep['size_mib']:.3f} MiB (raw {orig_sz / 1048576:.2f} MiB), hard_gates_ok={ok}, errors={rep['errors']}")
    assert ok, f"Hard gate failure for {name}: {rep['errors']}"
    out = {
        "id": name,
        "glb": final_glb,
        "blend": blend_path,
        "size_mib": rep["size_mib"],
        "verts": n_verts,
        "polys": n_polys,
        "materials": len(mats),
        "hard_gates": rep,
    }
    if extra_stats:
        out.update(extra_stats)
    return out


def _pick_road_side(u, n, cx, cz, target_wx, target_wz):
    """Returns which wing face ('+n', '-n', '+u', '-u') faces closest to (target_wx, target_wz)."""
    # In Blender local XY, vector from wing to target is (target_wx - cx, -(target_wz - cz))
    d = Vector((target_wx - cx, -(target_wz - cz), 0.0))
    if d.length < 1e-3:
        return "+n"
    d.normalize()
    cands = [("+n", n.dot(d)), ("-n", (-n).dot(d)), ("+u", u.dot(d)), ("-u", (-u).dot(d))]
    return max(cands, key=lambda kv: kv[1])[0]


def _face_frame(c, u, n, hl, hw, side):
    if side == "+n":
        return c + n * hw, u, n, 2.0 * hl
    if side == "-n":
        return c - n * hw, -u, -n, 2.0 * hl
    if side == "+u":
        return c + u * hl, -n, u, 2.0 * hw
    return c - u * hl, n, -u, 2.0 * hw


def _build_generic_german_wing(ab, ts, w, wall_mat, roof_mat, M, seed=1, roof_type="pitched",
                               shop_sign=None, shop_side=None, garage_doors=False,
                               plinth_mat=None, plinth_h=0.55, ridge_along_n=False,
                               balcony_mat=None, stairwell_blue_mat=None):
    cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
    h_tot = max(2.8, float(w["h_tot"]))
    h_eave = max(2.6, min(h_tot, float(w["h_eave"])))
    hl, hw = L * 0.5, W * 0.5
    u, n = zb.wing_basis(yaw)
    z_min, z_max, z_mid = zb.sample_wing_z(ts, cx, cz, L, W, yaw)
    lx, ly = zb.w2l_xy(ts, cx, cz)
    c = Vector((lx, ly, 0.0))
    z_bot = z_min - SKIRT_DEPTH
    z_base = z_mid

    # Plinth / Sockel
    p_mat = plinth_mat if plinth_mat is not None else M["PLINTH"]
    ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_base + plinth_h, p_mat, uv=3.0)

    # Determine actual wall eave & roof height
    if roof_type == "flat" or h_tot <= 4.6:
        z_wall_top = z_base + h_tot
        ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + plinth_h, z_wall_top, wall_mat, uv=3.4)
        zb.add_flat_roof_parapet(ab, c, u, n, hl, hw, z_wall_top, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.30, pt_w=0.22)
        n_floors = max(1, int(round((h_tot - plinth_h) / 3.0)))
    elif roof_type == "hipped":
        eave_h = max(3.0, min(h_tot - 1.8, h_eave if h_eave < h_tot - 1.2 else h_tot * 0.72))
        z_wall_top = z_base + eave_h
        z_ridge = z_base + max(eave_h + 1.8, h_tot)
        ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + plinth_h, z_wall_top, wall_mat, uv=3.4)
        zb.add_hipped_roof(ab, c, u, n, hl, hw, z_wall_top, z_ridge, roof_mat, M["ANTHRACITE"])
        n_floors = max(1, int(round((eave_h - plinth_h) / 2.95)))
    else:
        eave_h = max(2.9, min(h_tot - 1.8, h_eave if h_eave < h_tot - 1.4 else h_tot * 0.70))
        z_wall_top = z_base + eave_h
        z_ridge = z_base + max(eave_h + 2.0, h_tot)
        ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + plinth_h, z_wall_top, wall_mat, uv=3.4)
        zb.add_pitched_roof(ab, c, u, n, hl, hw, z_wall_top, z_ridge, roof_mat, wall_mat, M["ANTHRACITE"],
                            ridge_along_n=ridge_along_n)
        n_floors = max(1, int(round((eave_h - plinth_h) / 2.95)))

    floor_h = (z_wall_top - (z_base + plinth_h)) / max(1, n_floors)

    # Garage doors for low outbuildings / Feuerwehr
    if garage_doors and h_tot <= 6.2:
        f_side = shop_side or "+n"
        fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, f_side)
        n_doors = max(1, min(6, int((span - 0.8) / 2.8)))
        dw = min(2.45, (span - 0.8) / n_doors - 0.35)
        dh = min(2.25, z_wall_top - z_base - 0.55)
        if dw >= 1.4 and dh >= 1.6:
            for di in range(n_doors):
                off = -0.5 * (n_doors * (dw + 0.35)) + (di + 0.5) * (dw + 0.35)
                dc = fc0 + fu * off + UP * (z_base + dh * 0.5 + 0.08)
                ab.add_obox(dc, fu, fn, -dw * 0.5, dw * 0.5, 0.0, 0.06, -dh * 0.5, dh * 0.5, M["GARAGE_DOOR"], uv=dw, skip_bottom=False)
                ab.add_obox(dc, fu, fn, -dw * 0.5 - 0.06, dw * 0.5 + 0.06, 0.0, 0.09, dh * 0.5, dh * 0.5 + 0.08, M["ANTHRACITE"], uv=1.0)
        return z_base, h_tot

    skip_gf = ()
    if shop_sign and shop_side and n_floors >= 1:
        skip_gf = (shop_side,)
        fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, shop_side)
        gf_h = min(3.3, max(2.5, floor_h))
        # Wide glazed ground-floor shopfront windows
        sw_span = max(2.0, span - 1.4)
        n_sw = max(1, int(round(sw_span / 3.0)))
        for bi in range(n_sw):
            off = -0.5 * sw_span + (bi + 0.5) * (sw_span / n_sw)
            w_pan = min(2.4, (sw_span / n_sw) * 0.82)
            zb.add_recessed_window(ab, fc0 + fu * off + UP * (z_base + gf_h * 0.48), fu, fn,
                                   w_pan, gf_h * 0.70, M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"],
                                   variant="win_3pane_mirror", depth=0.10, add_sill=True)
        # Fascia signboard above shopfront
        sign_w = min(span * 0.72, 6.2)
        sign_h = min(0.88, max(0.55, sign_w * 0.16))
        ab.add_sign_plate(fc0 + UP * (z_base + gf_h + 0.12), fu, fn, sign_w, sign_h, shop_sign, M["SIGNS"], back_mat=M["ANTHRACITE"], depth=0.08)

    # Recessed THA7 windows on upper/residential floors
    if h_tot >= 4.2 and L >= 4.0 and W >= 3.5:
        zb.add_facade_windows(
            ab, c, u, n, hl, hw, z_base + plinth_h, n_floors, floor_h,
            M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"],
            seed=seed, bay_step=4.15, win_w=1.45, win_h=min(1.36, floor_h * 0.52),
            skip_gf_sides=skip_gf,
        )

    # Optional balconies (e.g. Kirchbaunaer orange row)
    if balcony_mat is not None and n_floors >= 2 and L >= 10.0:
        f_side = shop_side or "+n"
        fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, f_side)
        n_bal = max(1, int(span / 8.0))
        for bi in range(n_bal):
            off = -0.5 * (span - 4.0) + (bi + 0.5) * ((span - 4.0) / n_bal) if n_bal > 1 else 0.0
            for fl in range(1, n_floors):
                zb_fl = z_base + plinth_h + fl * floor_h
                bc = fc0 + fu * off + UP * zb_fl
                # Orange recessed backdrop box + slate projecting balustrade
                ab.add_obox(bc, fu, fn, -1.75, 1.75, -0.02, 0.18, 0.0, floor_h - 0.12, balcony_mat, uv=2.0)
                ab.add_obox(bc, fu, fn, -1.80, 1.80, 0.0, 1.15, 0.0, 0.14, M["PLINTH"], uv=1.5, skip_bottom=False)
                ab.add_obox(bc, fu, fn, -1.80, 1.80, 1.02, 1.15, 0.14, 1.05, M["ANTHRACITE"], uv=1.5)
                ab.add_obox(bc, fu, fn, -1.80, -1.68, 0.0, 1.15, 0.14, 1.05, M["ANTHRACITE"], uv=1.5)
                ab.add_obox(bc, fu, fn, 1.68, 1.80, 0.0, 1.15, 0.14, 1.05, M["ANTHRACITE"], uv=1.5)

    # Optional steel-blue glazed vertical stairwell tower (Birkenallee 3F Zeilenbauten!)
    if stairwell_blue_mat is not None and n_floors >= 3 and L >= 14.0:
        n_st = max(1, int(L / 18.0))
        for si in range(n_st):
            off = -0.5 * (L - 8.0) + (si + 0.5) * ((L - 8.0) / n_st) if n_st > 1 else 0.0
            sc = c + u * off + n * (hw + 0.35)
            ab.add_obox(sc, u, n, -1.35, 1.35, -0.40, 0.45, z_bot, z_wall_top + 0.55, stairwell_blue_mat, uv=2.0)
            for fl in range(n_floors):
                zf = z_base + plinth_h + fl * floor_h + floor_h * 0.52
                zb.add_recessed_window(ab, sc + n * 0.45 + UP * zf, u, n, 1.80, floor_h * 0.54,
                                       M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], variant="win_stairwell", depth=0.09)
                if fl < n_floors - 1:
                    ab.add_obox(sc + n * 0.46 + UP * (zf + floor_h * 0.46), u, n, -0.92, 0.92, -0.02, 0.05, -0.35, 0.35, M["SPANDREL"], uv=1.0)

    return z_base, h_tot


def _safe_wing_dims(guard, w, extra_pad=1.25):
    """Ensure wing footprint + eaves/sills/overhangs sit strictly off live FSB asphalt (0 road_hits!)."""
    cx, cz, L, W, yaw = w["cx"], w["cz"], float(w["L"]), float(w["W"]), float(w["yaw"])
    ca, sa = math.cos(yaw), math.sin(yaw)
    # Try nudging away from asphalt or trimming L/W gently until padded OBB is 100% clear
    for _step in range(14):
        if not guard.hits_obb(cx, cz, L + extra_pad, W + extra_pad, yaw, margin_m=0.25):
            break
        # Find which quadrant hits asphalt and nudge center slightly away while trimming slightly
        hx, hz, cnt = 0.0, 0.0, 0
        hl, hw = 0.5 * (L + extra_pad), 0.5 * (W + extra_pad)
        for su in (-1.0, -0.5, 0.0, 0.5, 1.0):
            for sv in (-1.0, -0.5, 0.0, 0.5, 1.0):
                px = cx + su * hl * ca - sv * hw * sa
                pz = cz + su * hl * sa + sv * hw * ca
                if guard.hits_point(px, pz, margin_m=0.25):
                    hx += px - cx
                    hz += pz - cz
                    cnt += 1
        if cnt > 0:
            hlen = math.hypot(hx, hz)
            if hlen > 1e-3:
                cx -= (hx / hlen) * 0.38
                cz -= (hz / hlen) * 0.38
        L = max(1.8, L - 0.30)
        W = max(1.8, W - 0.30)
    w_out = dict(w)
    w_out["cx"], w_out["cz"], w_out["L"], w_out["W"] = round(cx, 2), round(cz, 2), round(L, 2), round(W, 2)
    return w_out


# ==============================================================================
# GLB 1: bz_z4_altenritter_altenbauna.glb
# ==============================================================================
def build_altenritter_altenbauna(data, collisions, guard):
    print("\n=== Building GLB 1/4: bz_z4_altenritter_altenbauna ===")
    zb.clear_scene()
    anc_x, anc_z, _ = ANCHORS["bz_z4_altenritter_altenbauna"]
    ts = fsu.FSBSurfaceSampler(TILES, anc_x, anc_z, roi=(690.0, 1265.0, -820.0, -530.0), cell_size=5.0)
    ab = zb.ArchBuilder()

    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats); mats.append(m)

    _add_shared_core_mats(add)
    add("STUCCO_WHITE", zb.make_img_mat("Z4_StuccoWhite", "z4_stucco_base.jpg", roughness=0.88, tint=(0.88, 0.87, 0.84)))
    add("STUCCO_CREAM", zb.make_img_mat("Z4_StuccoCream", "z4_stucco_base.jpg", roughness=0.89, tint=(0.82, 0.76, 0.62)))
    add("STUCCO_GREY",  zb.make_img_mat("Z4_StuccoGrey",  "z4_stucco_base.jpg", roughness=0.88, tint=(0.62, 0.64, 0.66)))
    add("STUCCO_OCHRE", zb.make_img_mat("Z4_StuccoOchre", "z4_stucco_base.jpg", roughness=0.89, tint=(0.76, 0.60, 0.36)))
    add("STUCCO_TERRA", zb.make_img_mat("Z4_StuccoTerra", "z4_stucco_base.jpg", roughness=0.89, tint=(0.64, 0.28, 0.19)))
    add("STUCCO_YEL",   zb.make_img_mat("Z4_StuccoYellow", "z4_stucco_base.jpg", roughness=0.88, tint=(0.86, 0.72, 0.22)))
    add("FACHWERK",     zb.make_img_mat("Z4_FachwerkDE", "z4_fachwerk_de.jpg", roughness=0.86))
    add("RED_BRICK",    zb.make_img_mat("Z4_RedBrick", "z4_red_brick.jpg", roughness=0.86))
    add("CEDAR_WOOD",   zb.make_img_mat("Z4_CedarWood", "z4_cedar_wood.jpg", roughness=0.82))
    add("ROOF_CLAY",    zb.make_img_mat("Z4_RoofClay", "z4_roof_clay.jpg", roughness=0.76))
    add("ROOF_SLATE",   zb.make_img_mat("Z4_RoofSlate", "z4_roof_slate.jpg", roughness=0.72))
    add("ROOF_BROWN",   zb.make_img_mat("Z4_RoofBrown", "z4_roof_brown.jpg", roughness=0.78))
    add("TIMBER_DARK",  zb.make_solid_mat("Z4_TimberDark", (0.24, 0.14, 0.08), roughness=0.78))
    add("STEEL_BLUE",   zb.make_solid_mat("Z4_BirkenalleeBlue", (0.16, 0.34, 0.56), roughness=0.44, metallic=0.28))
    add("FLOWER_RED",   zb.make_solid_mat("Z4_FlowerBoxRed", (0.64, 0.12, 0.12), roughness=0.85))
    add("FIRE_RED",     zb.make_solid_mat("Z4_FireDoorRed", (0.68, 0.10, 0.10), roughness=0.45, metallic=0.18))

    bldgs = [b for b in data["buildings"] if b["group"] == "altenritter" and float(b["cx"]) >= 780.0]
    for bi, b in enumerate(bldgs):
        role = b["role"]
        for wi, w_raw in enumerate(b["wings"]):
            w = _safe_wing_dims(guard, w_raw, extra_pad=1.35)
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = zb.wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, z_max, z_mid = zb.sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = zb.w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            seed = bi * 31 + wi * 7 + 101

            if role == "hotel_baunataler_hof" and wi == 0:
                # Iconic Hotel Baunataler Hof (step_41.png): 3F cream stucco gable facing Altenritter Str,
                # dark-brown timber balconies with red flower boxes, rear red-brick stairwell tower!
                h_tot = max(12.5, float(w["h_tot"]))
                eave_h = h_tot * 0.66
                z_bot = z_min - SKIRT_DEPTH
                z_eave = z_mid + eave_h
                z_ridge = z_mid + h_tot
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + 3.2, M["RED_BRICK"], uv=2.8)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_mid + 3.2, z_eave, M["STUCCO_CREAM"], uv=3.2)
                road_side = _pick_road_side(u, n, cx, cz, cx + 10.0, cz + 25.0)
                ridge_n = road_side in ("+n", "-n")
                zb.add_pitched_roof(ab, c, u, n, hl, hw, z_eave, z_ridge, M["ROOF_BROWN"], M["STUCCO_CREAM"], M["TIMBER_DARK"],
                                    eave_ov=0.55, gable_ov=0.45, ridge_along_n=ridge_n)
                # Two stacked angled dark-wood timber balconies + red flower boxes on the road-facing gable!
                fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, road_side)
                bw = min(span * 0.62, 5.2)
                for fl_z in (3.3, 6.2):
                    bc = fc0 + UP * (z_mid + fl_z)
                    ab.add_obox(bc, fu, fn, -bw * 0.5, bw * 0.5, 0.0, 1.35, 0.0, 0.16, M["TIMBER_DARK"], uv=1.5, skip_bottom=False)
                    ab.add_obox(bc, fu, fn, -bw * 0.5, bw * 0.5, 1.22, 1.36, 0.16, 1.12, M["TIMBER_DARK"], uv=1.5)
                    ab.add_obox(bc, fu, fn, -bw * 0.5, -bw * 0.5 + 0.14, 0.0, 1.36, 0.16, 1.12, M["TIMBER_DARK"], uv=1.5)
                    ab.add_obox(bc, fu, fn, bw * 0.5 - 0.14, bw * 0.5, 0.0, 1.36, 0.16, 1.12, M["TIMBER_DARK"], uv=1.5)
                    # Red flower boxes along balcony rail
                    ab.add_obox(bc, fu, fn, -bw * 0.44, bw * 0.44, 1.34, 1.54, 0.92, 1.22, M["FLOWER_RED"], uv=1.2, skip_bottom=False)
                # Dark-wood gable apex trim + Hotel Baunataler Hof sign
                ab.add_sign_plate(fc0 + UP * (z_mid + 2.85), fu, fn, min(4.8, span * 0.72), 0.78, "baunataler_hof", M["SIGNS"], back_mat=M["TIMBER_DARK"], depth=0.08)
                # Rear red-brick stairwell tower on opposite side
                opp = {"+n": "-n", "-n": "+n", "+u": "-u", "-u": "+u"}[road_side]
                oc, ou, on, _ = _face_frame(c, u, n, hl, hw, opp)
                ab.add_obox(oc + on * 0.85, ou, on, -1.75, 1.75, -0.9, 0.9, z_bot, z_eave + 1.4, M["RED_BRICK"], uv=2.6)
                for fl_i in range(3):
                    zb.add_recessed_window(ab, oc + on * 1.75 + UP * (z_mid + 1.6 + fl_i * 2.8), ou, on, 1.4, 1.6, M["WIN_THA7"], M["TIMBER_DARK"], M["ALUM_SILL"], variant="win_stairwell")
                zb.add_facade_windows(ab, c, u, n, hl, hw, z_mid + 0.6, 3, (eave_h - 0.6) / 3.0, M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"], seed=seed)
                z_base, h_use = z_mid, h_tot

            elif role == "baeckerei_doering_annex":
                # 1F dark-brown clinker brick restaurant/bakery annex with blind-arch pilasters (step_41.png)
                h_use = max(4.2, min(5.6, float(w["h_tot"])))
                z_bot = z_min - SKIRT_DEPTH
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + h_use, M["RED_BRICK"], uv=2.8)
                zb.add_flat_roof_parapet(ab, c, u, n, hl + 0.25, hw + 0.25, z_mid + h_use, M["FLAT_GRAVEL"], M["TIMBER_DARK"], ph=0.38)
                road_side = _pick_road_side(u, n, cx, cz, cx, cz + 25.0)
                fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, road_side)
                # Wide shopfront windows + brick pilasters
                n_b = max(2, int(span / 2.6))
                for k in range(n_b):
                    off = -0.5 * (span - 1.2) + (k + 0.5) * ((span - 1.2) / n_b)
                    zb.add_recessed_window(ab, fc0 + fu * off + UP * (z_mid + 1.85), fu, fn,
                                           min(1.9, (span - 1.2) / n_b * 0.72), 2.1, M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"], variant="win_3pane_mirror")
                    ab.add_obox(fc0 + fu * (off + 0.5 * (span - 1.2) / n_b), fu, fn, -0.18, 0.18, 0.0, 0.16, z_mid, z_mid + h_use, M["RED_BRICK"], uv=2.0)
                ab.add_sign_plate(fc0 + UP * (z_mid + h_use - 0.10), fu, fn, min(5.6, span * 0.76), 0.78, "baeckerei_doering", M["SIGNS"], back_mat=M["TIMBER_DARK"], depth=0.09)
                z_base = z_mid

            elif role == "fachwerk_altenritter3":
                # 2F Traditional Hessian Fachwerk house (step_30.png)
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, M["FACHWERK"], M["ROOF_BROWN"], M, seed=seed,
                    roof_type="pitched", plinth_mat=M["ANTHRACITE"], plinth_h=0.85,
                    ridge_along_n=(L < W),
                )

            elif role == "gable_altenritter1":
                # Neighbor to Fachwerk house: crisp white stucco + terracotta-clad gable triangle (step_30.png)
                h_tot = float(w["h_tot"])
                eave_h = h_tot * 0.62
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_min - SKIRT_DEPTH, z_mid + 0.6, M["PLINTH"], uv=3.0)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_mid + 0.6, z_mid + eave_h, M["STUCCO_WHITE"], uv=3.2)
                zb.add_pitched_roof(ab, c, u, n, hl, hw, z_mid + eave_h, z_mid + h_tot, M["ROOF_CLAY"], M["STUCCO_TERRA"], M["ANTHRACITE"])
                zb.add_facade_windows(ab, c, u, n, hl, hw, z_mid + 0.6, 2, (eave_h - 0.6) / 2.0, M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"], seed=seed)
                z_base, h_use = z_mid, h_tot

            elif role == "modern_4f_altenritter1ab":
                # Sleek modern 4F white-and-grey apartment block with dark anthracite rooftop penthouse railings (step_32.png & step_34.png)
                h_use = max(12.2, float(w["h_tot"]))
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_min - SKIRT_DEPTH, z_mid + 0.5, M["ANTHRACITE"], uv=3.0)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_mid + 0.5, z_mid + h_use - 0.8, M["STUCCO_WHITE"], uv=3.2)
                # Medium-grey vertical center facade accent band (exact step_32.png!)
                ab.add_obox(c, u, n, -hl * 0.36, hl * 0.36, -hw - 0.04, hw + 0.04, z_mid + 0.5, z_mid + h_use - 0.8, M["STUCCO_GREY"], uv=3.0)
                # Recessed top penthouse + dark metal rooftop balcony railings
                ab.add_obox(c, u, n, -hl * 0.82, hl * 0.82, -hw * 0.82, hw * 0.82, z_mid + h_use - 0.8, z_mid + h_use + 1.6, M["STUCCO_GREY"], uv=3.0)
                zb.add_flat_roof_parapet(ab, c, u, n, hl, hw, z_mid + h_use - 0.8, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.95, pt_w=0.10)
                zb.add_facade_windows(ab, c, u, n, hl, hw, z_mid + 0.6, 4, (h_use - 1.5) / 4.0, M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], seed=seed, bay_step=2.5)
                z_base = z_mid

            elif role == "feuerwehr_altenbauna":
                # 2F Feuerwehr Baunatal-Altenbauna (warm grey/red brick + hipped clay roof + 3 red/steel apparatus bay doors)
                road_side = _pick_road_side(u, n, cx, cz, 1205.0, -580.0)
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, M["RED_BRICK"], M["ROOF_CLAY"], M, seed=seed, roof_type="hipped", plinth_h=0.45,
                )
                fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, road_side)
                for di in (-1, 0, 1):
                    dc = fc0 + fu * (di * min(3.4, span * 0.28)) + UP * (z_mid + 1.85)
                    ab.add_obox(dc, fu, fn, -1.35, 1.35, 0.0, 0.08, -1.75, 1.75, M["GARAGE_DOOR"], uv=2.7)
                    ab.add_obox(dc, fu, fn, -1.42, 1.42, 0.0, 0.12, 1.75, 2.05, M["FIRE_RED"], uv=1.0)

            elif role == "doehne_fleischer_krug":
                road_side = _pick_road_side(u, n, cx, cz, 1195.0, -595.0)
                w_mat = M["STUCCO_YEL"] if wi == 0 and cx < 1225.0 else M["STUCCO_WHITE"]
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, w_mat, M["ROOF_CLAY"], M, seed=seed, roof_type="pitched",
                    shop_sign="doehne_yellow" if wi == 0 else None, shop_side=road_side,
                )

            elif role == "duenya_doener_29a":
                road_side = _pick_road_side(u, n, cx, cz, cx, cz - 25.0)
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, M["STUCCO_TERRA"], M["ROOF_SLATE"], M, seed=seed, roof_type="flat",
                    shop_sign="duenya_doener", shop_side=road_side,
                )

            elif role == "wingtsun_rosi_strip":
                road_side = _pick_road_side(u, n, cx, cz, cx, cz - 25.0)
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, M["RED_BRICK"], M["ROOF_SLATE"], M, seed=seed, roof_type="flat",
                    shop_sign="wingtsun_rosi" if L >= 8.0 else None, shop_side=road_side,
                )

            elif role == "altenritter_23_27_block":
                # 4F white + warm cedar-wood accent cladding blocks (#23-#29)
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, M["STUCCO_WHITE"], M["ROOF_SLATE"], M, seed=seed, roof_type="pitched",
                    plinth_mat=M["RED_BRICK"], plinth_h=0.70,
                )
                # Cedar wood accent vertical panels on north road-facing facade
                road_side = _pick_road_side(u, n, cx, cz, cx, cz - 30.0)
                fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, road_side)
                if span >= 10.0:
                    ab.add_obox(fc0, fu, fn, -span * 0.16, span * 0.16, 0.0, 0.06, z_mid + 0.7, z_mid + h_use * 0.68, M["CEDAR_WOOD"], uv=2.4)

            elif role == "birkenallee_zeilenbau":
                # 3F Zeilenbauten with steel-blue glazed vertical stairwell towers!
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, M["STUCCO_CREAM"] if bi % 2 == 0 else M["STUCCO_WHITE"],
                    M["ROOF_SLATE"], M, seed=seed, roof_type="pitched",
                    stairwell_blue_mat=M["STEEL_BLUE"],
                )

            elif role == "garage_outbuilding":
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, M["STUCCO_GREY"], M["ROOF_SLATE"], M, seed=seed,
                    roof_type="flat", garage_doors=True,
                )

            else:
                # Altenritter East residential / Stadtpark 12 tower / #29 shop
                w_pal = [M["STUCCO_WHITE"], M["STUCCO_CREAM"], M["STUCCO_OCHRE"], M["STUCCO_GREY"]]
                r_pal = [M["ROOF_CLAY"], M["ROOF_SLATE"], M["ROOF_BROWN"]]
                is_flat = (role == "stadtpark_12_tower") or (float(w["h_tot"]) < 5.5)
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, w_pal[bi % len(w_pal)], r_pal[bi % len(r_pal)], M, seed=seed,
                    roof_type="flat" if is_flat else "pitched",
                )

            collisions.append(zb.make_obb_record(f"{b['id']}_w{wi}", "building", cx, cz, L, W, yaw, z_base + ts.anc_y, h_use))

    return _export_glb("bz_z4_altenritter_altenbauna", ab, mats, {"buildings": len(bldgs)})


# ==============================================================================
# GLB 2: bz_z4_nordhoff_scirocco.glb
# ==============================================================================
def build_nordhoff_scirocco(data, collisions, guard):
    print("\n=== Building GLB 2/4: bz_z4_nordhoff_scirocco ===")
    zb.clear_scene()
    anc_x, anc_z, _ = ANCHORS["bz_z4_nordhoff_scirocco"]
    ts = fsu.FSBSurfaceSampler(TILES, anc_x, anc_z, roi=(1010.0, 1265.0, -560.0, -210.0), cell_size=5.0)
    ab = zb.ArchBuilder()

    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats); mats.append(m)

    _add_shared_core_mats(add)
    add("STUCCO_WHITE", zb.make_img_mat("Z4_NStuccoWhite", "z4_stucco_base.jpg", roughness=0.88, tint=(0.88, 0.87, 0.84)))
    add("STUCCO_CREAM", zb.make_img_mat("Z4_NStuccoCream", "z4_stucco_base.jpg", roughness=0.89, tint=(0.82, 0.78, 0.68)))
    add("STUCCO_GREY",  zb.make_img_mat("Z4_NStuccoGrey",  "z4_stucco_base.jpg", roughness=0.88, tint=(0.64, 0.66, 0.67)))
    add("STUCCO_PEACH", zb.make_img_mat("Z4_NStuccoPeach", "z4_stucco_base.jpg", roughness=0.89, tint=(0.84, 0.68, 0.52)))
    add("CONC_PANEL",   zb.make_img_mat("Z4_ConcretePanel", "z4_concrete_panel.jpg", roughness=0.86))
    add("RED_BRICK",    zb.make_img_mat("Z4_NRedBrick", "z4_red_brick.jpg", roughness=0.86))
    add("ROOF_SLATE",   zb.make_img_mat("Z4_NRoofSlate", "z4_roof_slate.jpg", roughness=0.72))
    add("ROOF_CLAY",    zb.make_img_mat("Z4_NRoofClay", "z4_roof_clay.jpg", roughness=0.76))

    # Signature Hotel Scirocco, 10F Tower, Parkdeck & #4 Colorful Tower materials
    add("SCIROCCO_BLUE", zb.make_solid_mat("Z4_SciroccoRoyalBlue", (0.12, 0.28, 0.56), roughness=0.38, metallic=0.32, spec=0.52))
    add("SCIROCCO_DARK", zb.make_solid_mat("Z4_SciroccoBaseGrey", (0.20, 0.22, 0.25), roughness=0.82))
    add("WOOD_BROWN",    zb.make_solid_mat("Z4_SciroccoWood", (0.44, 0.24, 0.10), roughness=0.55, spec=0.34))
    add("CAR_RED",       zb.make_solid_mat("Z4_SciroccoCarRed", (0.68, 0.08, 0.08), roughness=0.22, metallic=0.28, spec=0.78))
    add("SILVER_METAL",  zb.make_solid_mat("Z4_SilverMetal", (0.74, 0.76, 0.78), roughness=0.30, metallic=0.80, spec=0.60))
    add("HEADLIGHT_W",   zb.make_solid_mat("Z4_HeadlightLens", (0.92, 0.92, 0.86), roughness=0.20, spec=0.80))
    add("TAILLIGHT_R",   zb.make_solid_mat("Z4_TaillightLens", (0.58, 0.05, 0.05), roughness=0.24, spec=0.70))
    add("PANEL_BLUE",    zb.make_solid_mat("Z4_TowerPanelBlue", (0.20, 0.44, 0.72), roughness=0.46, metallic=0.18))
    add("PANEL_GREEN",   zb.make_solid_mat("Z4_TowerPanelGreen", (0.34, 0.62, 0.26), roughness=0.48, metallic=0.14))
    add("PANEL_YELLOW",  zb.make_solid_mat("Z4_TowerPanelYellow", (0.86, 0.74, 0.20), roughness=0.48, metallic=0.12))
    add("PANEL_RED",     zb.make_solid_mat("Z4_TowerPanelRed", (0.74, 0.16, 0.14), roughness=0.48, metallic=0.14))
    add("PARKDECK_TEAL", zb.make_solid_mat("Z4_ParkdeckTeal", (0.14, 0.48, 0.46), roughness=0.38, metallic=0.26))
    add("BALC_ORANGE",   zb.make_solid_mat("Z4_BalconyOrange", (0.78, 0.36, 0.14), roughness=0.82))

    bldgs = [b for b in data["buildings"] if b["group"] == "nordhoff" and b["id"] not in ul.UF1_BUILDING_IDS]
    for bi, b in enumerate(bldgs):
        role = b["role"]
        bid = b["id"]
        for wi, w_raw in enumerate(b["wings"]):
            pad_e = 1.95 if role in ("hotel_scirocco_main", "hotel_scirocco_bay") else 1.35
            w = _safe_wing_dims(guard, w_raw, extra_pad=pad_e)
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = zb.wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, z_max, z_mid = zb.sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = zb.w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            seed = bi * 37 + wi * 11 + 202

            # 1. HOTEL SCIROCCO — 1F Dining Bay with Portholes, Royal-Blue Ribs & 3D Red VW Scirocco on Roof! (step_103.png)
            if role == "hotel_scirocco_bay":
                h_bay = 5.65
                z_bot = z_min - SKIRT_DEPTH
                z_pl = z_mid + 1.55
                z_top = z_mid + h_bay
                # Dark-grey maritime plinth + cream upper bay shell
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_pl, M["SCIROCCO_DARK"], uv=2.8)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_pl, z_top, M["STUCCO_CREAM"], uv=3.0)
                zb.add_flat_roof_parapet(ab, c, u, n, hl, hw, z_top, M["FLAT_GRAVEL"], M["SCIROCCO_BLUE"], ph=0.38, pt_w=0.24)

                # Determine exact face oriented toward Big Eastern Roundabout (1071.9, -341.35)
                rb_side = _pick_road_side(u, n, cx, cz, 1071.9, -341.35)
                fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, rb_side)

                # 4 Circular Porthole Windows in the dark-grey basement plinth (2 left, 2 right, exact step_103.png!)
                for frac in (-0.34, -0.17, 0.14, 0.31):
                    pc = fc0 + fu * (span * frac) + UP * (z_mid + 1.05)
                    ab.add_porthole(pc, fu, fn, 0.44, M["STUCCO_CREAM"], M["WIN_THA7"], segs=12)

                # Continuous horizontal royal-blue sill beam & upper angled royal-blue steel fascia
                ab.add_obox(fc0, fu, fn, -span * 0.50, span * 0.50, 0.0, 0.24, z_pl + 0.52, z_pl + 0.72, M["SCIROCCO_BLUE"], uv=1.5, skip_bottom=False)
                ab.add_obox(fc0, fu, fn, -span * 0.50, span * 0.50, 0.0, 0.30, z_top - 0.55, z_top + 0.42, M["SCIROCCO_BLUE"], uv=1.5, skip_bottom=False)

                # 6 Wide Warm-Wood-Framed 1F Dining Windows separated by 7 Royal-Blue Protruding Steel Ribs!
                n_ribs = 7
                bay_s = (span - 1.2) / (n_ribs - 1)
                for ri in range(n_ribs):
                    ox = -0.5 * (span - 1.2) + ri * bay_s
                    ab.add_obox(fc0 + fu * ox, fu, fn, -0.13, 0.13, 0.0, 0.34, z_pl + 0.50, z_top + 0.56, M["SCIROCCO_BLUE"], uv=1.5, skip_bottom=False)
                    ab.add_obox(fc0 + fu * ox, fu, fn, -0.12, 0.12, -2.2, 0.34, z_top + 0.38, z_top + 0.56, M["SCIROCCO_BLUE"], uv=1.5)
                    if ri < n_ribs - 1:
                        bx = ox + 0.5 * bay_s
                        zb.add_recessed_window(
                            ab, fc0 + fu * bx + UP * (z_pl + 2.05), fu, fn,
                            max(1.2, bay_s - 0.38), 2.15, M["WIN_THA7"], M["WOOD_BROWN"], M["WOOD_BROWN"],
                            variant="win_2pane_warm", depth=0.14, add_sill=True,
                        )

                # ICONIC 3D RED VW SCIROCCO COUPE boldly visible right on top of the 1F flat roof facing roundabout!
                car_c = fc0 - fn * 1.65 + fu * (span * 0.12) + UP * (z_top + 0.36)
                zb.add_vw_scirocco_car(
                    ab, car_c, fn, -fu,
                    M["CAR_RED"], M["DARK_GLASS"], M["ANTHRACITE"], M["SILVER_METAL"],
                    M["HEADLIGHT_W"], M["TAILLIGHT_R"], scale=1.18,
                )

                # Low brown-brick pier wall + black wrought-iron fence + SCIROCCO Restaurant banner (low enough that all 4 portholes shine clearly above!)
                fence_off = 1.65
                w_fx = cx + fn.x * (hw + fence_off)
                w_fz = cz - fn.y * (hw + fence_off)
                f_yaw = math.atan2(-fu.y, fu.x)
                if not guard.hits_obb(w_fx, w_fz, span * 0.96, 0.7, f_yaw, margin_m=0.40):
                    fl_c = fc0 + fn * fence_off
                    ab.add_obox(fl_c, fu, fn, -span * 0.48, span * 0.48, -0.14, 0.14, z_mid - 0.5, z_mid + 0.52, M["RED_BRICK"], uv=2.2)
                    for pi in range(5):
                        px = -span * 0.46 + pi * (span * 0.92 / 4.0)
                        ab.add_obox(fl_c + fu * px, fu, fn, -0.18, 0.18, -0.18, 0.18, z_mid - 0.5, z_mid + 0.96, M["RED_BRICK"], uv=1.5)
                    ab.add_obox(fl_c, fu, fn, -span * 0.46, span * 0.46, -0.03, 0.03, z_mid + 0.86, z_mid + 0.91, M["ANTHRACITE"], uv=1.0)
                    for pk in range(18):
                        pkx = -span * 0.44 + pk * (span * 0.88 / 17.0)
                        ab.add_cyl(fl_c + fu * pkx + UP * (z_mid + 0.52), fl_c + fu * pkx + UP * (z_mid + 0.90), 0.018, 0.018, 5, M["ANTHRACITE"])
                    ab.add_sign_plate(fl_c + UP * (z_mid + 0.46), fu, fn, min(3.4, span * 0.34), 0.68, "scirocco_banner", M["SIGNS"], back_mat=M["ANTHRACITE"], depth=0.16)

                z_base, h_use = z_mid, h_bay + 1.6

            # 2. HOTEL SCIROCCO — 4F Cream Stucco Main Block + Cantilevered Royal-Blue Penthouse! (step_103.png)
            elif role == "hotel_scirocco_main":
                h_main = max(14.8, float(w["h_tot"]))
                h_body = h_main - 3.1
                z_bot = z_min - SKIRT_DEPTH
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + h_body, M["STUCCO_CREAM"], uv=3.2)
                # Recessed dark-blue 5th story gallery + wide cantilevered royal-blue roof deck!
                ab.add_obox(c, u, n, -hl * 0.88, hl * 0.88, -hw * 0.86, hw * 0.86, z_mid + h_body, z_mid + h_main - 0.5, M["SCIROCCO_DARK"], uv=3.0)
                ab.add_obox(c, u, n, -hl - 0.45, hl + 0.45, -hw - 0.85, hw + 0.85, z_mid + h_main - 0.55, z_mid + h_main + 0.35, M["SCIROCCO_BLUE"], uv=2.0, skip_bottom=False)
                # Gallery railing & posts along 5th floor terrace
                rb_side = _pick_road_side(u, n, cx, cz, 1071.9, -341.35)
                fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, rb_side)
                ab.add_obox(fc0, fu, fn, -span * 0.49, span * 0.49, -0.08, 0.12, z_mid + h_body, z_mid + h_body + 0.98, M["STUCCO_WHITE"], uv=2.0)
                for pi in range(6):
                    px = -span * 0.46 + pi * (span * 0.92 / 5.0)
                    ab.add_obox(fc0 + fu * px, fu, fn, -0.10, 0.10, -0.10, 0.12, z_mid + h_body + 0.95, z_mid + h_main - 0.5, M["SCIROCCO_BLUE"], uv=1.0)
                # Iconic white-on-blue SCIROCCO fascia sign + vertical HOTEL sign on left corner!
                ab.add_sign_plate(fc0 - fu * (span * 0.24) + UP * (z_mid + h_body + 0.46), fu, fn, min(4.8, span * 0.38), 0.82, "scirocco_fascia", M["SIGNS"], back_mat=M["SCIROCCO_BLUE"], depth=0.14)
                ab.add_sign_plate(fc0 - fu * (span * 0.46) + UP * (z_mid + h_body - 2.6), fu, fn, 0.92, 3.6, "hotel_vert", M["SIGNS"], back_mat=M["SCIROCCO_BLUE"], depth=0.14)
                zb.add_facade_windows(ab, c, u, n, hl, hw, z_mid + 0.6, 4, (h_body - 0.8) / 4.0, M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], seed=seed, bay_step=2.6)
                z_base, h_use = z_mid, h_main + 0.4

            elif role == "hotel_scirocco_east":
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, M["STUCCO_CREAM"], M["ROOF_SLATE"], M, seed=seed, roof_type="flat",
                )
                ab.add_obox(c, u, n, -hl - 0.12, hl + 0.12, -hw - 0.12, hw + 0.12, z_mid + h_use - 0.45, z_mid + h_use + 0.32, M["SCIROCCO_BLUE"], uv=2.0)

            # 3. 10-STORY CONCRETE TOWER (Heinrich-Nordhoff-Str 8, step_103_shot_2 & step_88_shot_1!)
            elif role == "tower_10f_nordhoff8":
                h_tw = max(29.0, min(33.5, float(w["h_tot"]) * 0.78))  # authentic 10F (~31-33m)
                z_bot = z_min - SKIRT_DEPTH
                z_pl = z_mid + 3.2
                # Warm peach/cream ground-floor plinth (exact step_103_shot_2_shot2.png!)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_pl, M["STUCCO_PEACH"], uv=3.0)
                # Raw grey precast concrete panel 10-story shaft
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_pl, z_mid + h_tw, M["CONC_PANEL"], uv=3.6)
                zb.add_flat_roof_parapet(ab, c, u, n, hl, hw, z_mid + h_tw, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.55)
                if wi == 0:
                    # Rooftop elevator bulkhead
                    ab.add_obox(c, u, n, -hl * 0.35, hl * 0.35, -hw * 0.35, hw * 0.35, z_mid + h_tw, z_mid + h_tw + 3.0, M["CONC_PANEL"], uv=3.0)
                # Iconic vertical RED / YELLOW / ROYAL-BLUE primary-color accent stripes (step_88_shot_1.png!)
                rb_side = _pick_road_side(u, n, cx, cz, 1085.0, -355.0)
                fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, rb_side)
                if span >= 8.0:
                    stripe_x = -span * 0.18
                    ab.add_obox(fc0 + fu * (stripe_x - 0.65), fu, fn, -0.32, 0.32, 0.0, 0.12, z_pl, z_mid + h_tw, M["PANEL_RED"], uv=2.0)
                    ab.add_obox(fc0 + fu * stripe_x,          fu, fn, -0.32, 0.32, 0.0, 0.12, z_pl, z_mid + h_tw, M["PANEL_YELLOW"], uv=2.0)
                    ab.add_obox(fc0 + fu * (stripe_x + 0.65), fu, fn, -0.32, 0.32, 0.0, 0.12, z_pl, z_mid + h_tw, M["PANEL_BLUE"], uv=2.0)
                    # Stacked 10-story recessed balcony loggias with alternating CORAL-RED & PALE-YELLOW parapets!
                    n_fl_t = 10
                    fh_t = (h_tw - 3.4) / n_fl_t
                    for bx_off in (-span * 0.34, span * 0.22):
                        for fl in range(n_fl_t):
                            zf = z_pl + fl * fh_t
                            p_col = M["PANEL_RED"] if (fl % 2 == 0) else M["PANEL_YELLOW"]
                            ab.add_obox(fc0 + fu * bx_off, fu, fn, -1.65, 1.65, 0.0, 0.78, zf, zf + 0.14, M["CONC_PANEL"], uv=1.5, skip_bottom=False)
                            ab.add_obox(fc0 + fu * bx_off, fu, fn, -1.65, 1.65, 0.66, 0.78, zf + 0.14, zf + 1.04, p_col, uv=1.5)
                            ab.add_obox(fc0 + fu * bx_off, fu, fn, -1.65, -1.52, 0.0, 0.78, zf, zf + fh_t, M["CONC_PANEL"], uv=1.5)
                            ab.add_obox(fc0 + fu * bx_off, fu, fn, 1.52, 1.65, 0.0, 0.78, zf, zf + fh_t, M["CONC_PANEL"], uv=1.5)
                zb.add_facade_windows(ab, c, u, n, hl, hw, z_pl, 10, (h_tw - 3.4) / 10.0, M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"], seed=seed, bay_step=4.35, win_w=1.55)
                # Dedicated SpandrelPanelDE stairwell spandrels (0 emission) on the main tower shaft
                if wi == 0:
                    for fl in range(10):
                        zf = z_pl + fl * ((h_tw - 3.4) / 10.0) + 0.15
                        ab.add_obox(fc0 + fu * (span * 0.04), fu, fn, -1.1, 1.1, 0.0, 0.08, zf, zf + 0.72, M["SPANDREL"], uv=1.0)
                z_base, h_use = z_mid, h_tw + 3.0

            # 4. PARKDECK & COLORFUL SPIRAL STAIRCASE (step_103_shot_3 & step_88_shot_1!)
            elif role == "parkdeck_nordhoff":
                h_pd = max(4.2, min(5.8, float(w["h_tot"])))
                z_bot = z_min - SKIRT_DEPTH
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + h_pd - 1.1, M["CONC_PANEL"], uv=3.4)
                # Teal-green glazed entrance pavilion & upper fascia ribbon!
                ab.add_obox(c, u, n, -hl - 0.10, hl + 0.10, -hw - 0.10, hw + 0.10, z_mid + h_pd - 1.1, z_mid + h_pd, M["PARKDECK_TEAL"], uv=2.0)
                zb.add_flat_roof_parapet(ab, c, u, n, hl, hw, z_mid + h_pd, M["FLAT_GRAVEL"], M["SILVER_METAL"], ph=0.95, pt_w=0.14)
                # Exterior colorful spiral staircase tower on corner closest to road!
                if wi == 0 and L >= 6.0:
                    sc = c + u * (hl * 0.72) + n * (hw + 1.15)
                    # Check AsphaltGuard before protruding stair drum
                    w_sx = cx + u.x * (hl * 0.72) + n.x * (hw + 1.15)
                    w_sz = cz - u.y * (hl * 0.72) - n.y * (hw + 1.15)
                    if not guard.hits_point(w_sx, w_sz, margin_m=0.5):
                        band_mats = [M["PARKDECK_TEAL"], M["PANEL_BLUE"], M["PANEL_YELLOW"], M["PANEL_RED"]]
                        for bi_s, bm_s in enumerate(band_mats):
                            z0_s = z_mid + bi_s * (h_pd * 0.30)
                            ab.add_cyl(sc + UP * z0_s, sc + UP * (z0_s + h_pd * 0.31), 1.48, 1.48, 12, bm_s, cap_top=(bi_s == 3))
                        ab.add_cyl(sc - UP * 0.6, sc + UP * (h_pd + 1.6), 0.28, 0.28, 8, M["SILVER_METAL"])
                z_base, h_use = z_mid, h_pd + 1.2

            # 5. #4 MULTI-COLORED 4F OFFICE TOWER + 1F CREAM AUGENARZT WING (step_88_shot_1.png!)
            elif role == "tower_4f_colorful_nordhoff4":
                h_w = float(w["h_tot"])
                if h_w >= 11.0:
                    # 4-story square colorful panel tower (sky-blue, lime-green, warm-yellow, dark-grey horizontal bands!)
                    h_4f = max(14.5, min(17.5, h_w))
                    z_bot = z_min - SKIRT_DEPTH
                    ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + 0.6, M["PLINTH"], uv=3.0)
                    ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_mid + 0.6, z_mid + h_4f, M["STUCCO_GREY"], uv=3.0)
                    # Checkerboard colorful architectural cladding panels across all 4 stories & 4 sides!
                    col_cycle = [M["PANEL_BLUE"], M["PANEL_GREEN"], M["PANEL_YELLOW"], M["STUCCO_GREY"]]
                    fl_h4 = (h_4f - 0.8) / 4.0
                    for side in ("+n", "-n", "+u", "-u"):
                        fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, side)
                        if span < 3.6:
                            continue
                        n_cols = max(2, int(round(span / 3.6)))
                        cw = span / n_cols
                        for fl in range(4):
                            zb_f = z_mid + 0.6 + fl * fl_h4
                            for ci in range(n_cols):
                                ox = -0.5 * span + (ci + 0.5) * cw
                                pmat = col_cycle[(fl * 2 + ci + (1 if side in ("+u", "-u") else 0)) % len(col_cycle)]
                                # Spandrel band below window in bright architectural panel color + SpandrelPanelDE reveal
                                ab.add_obox(fc0 + fu * ox, fu, fn, -cw * 0.48, cw * 0.48, 0.0, 0.07, zb_f, zb_f + fl_h4 * 0.42, pmat, uv=2.0)
                                ab.add_obox(fc0 + fu * ox, fu, fn, -cw * 0.42, cw * 0.42, -0.04, 0.02, zb_f + fl_h4 * 0.42, zb_f + fl_h4 * 0.48, M["SPANDREL"], uv=1.0)
                                # Ribbon window above panel
                                zb.add_recessed_window(ab, fc0 + fu * ox + UP * (zb_f + fl_h4 * 0.70), fu, fn,
                                                       cw * 0.82, fl_h4 * 0.48, M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], variant="win_3pane_mirror", depth=0.09)
                    # Top concrete stair penthouse core (visible in step_88_shot_1.png!)
                    ab.add_obox(c, u, n, -hl * 0.42, hl * 0.42, -hw * 0.42, hw * 0.42, z_mid + h_4f, z_mid + h_4f + 2.8, M["CONC_PANEL"], uv=2.8)
                    zb.add_flat_roof_parapet(ab, c, u, n, hl, hw, z_mid + h_4f, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.35)
                    z_base, h_use = z_mid, h_4f + 2.8
                else:
                    # 1F Cream/Light-Grey AUGENARZT medical wing (step_88_shot_1.png!)
                    h_1f = max(3.6, min(4.6, h_w))
                    road_side = _pick_road_side(u, n, cx, cz, 1140.0, -460.0)
                    ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_min - SKIRT_DEPTH, z_mid + h_1f, M["STUCCO_CREAM"], uv=3.0)
                    zb.add_flat_roof_parapet(ab, c, u, n, hl + 0.12, hw + 0.12, z_mid + h_1f, M["FLAT_GRAVEL"], M["SILVER_METAL"], ph=0.34)
                    fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, road_side)
                    zb.add_facade_windows(ab, c, u, n, hl, hw, z_mid + 0.5, 1, h_1f - 0.7, M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], seed=seed, bay_step=2.8, win_w=1.8, win_h=1.7)
                    # Projecting white entrance canopy + AUGENARZT sign
                    ab.add_obox(fc0, fu, fn, -2.0, 2.0, 0.0, 1.3, z_mid + 2.65, z_mid + 2.95, M["WHITE_FRAME"], uv=1.5, skip_bottom=False)
                    ab.add_sign_plate(fc0 + fn * 1.32 + UP * (z_mid + 3.05), fu, fn, 3.6, 0.72, "augenarzt", M["SIGNS"], back_mat=M["WHITE_FRAME"], depth=0.06)
                    z_base, h_use = z_mid, h_1f + 0.4

            # 6. NEUE APOTHEKE / NIMET MARKT / CITY DOENER ROW (step_97.png!)
            elif role in ("neue_apotheke_row", "nimet_markt_row", "city_doener_row"):
                road_side = _pick_road_side(u, n, cx, cz, 1105.0, -405.0)
                sign_map = {
                    "neue_apotheke_row": "neue_apotheke",
                    "nimet_markt_row":   "nimet_markt",
                    "city_doener_row":   "city_doener",
                }
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, M["STUCCO_WHITE"] if role != "city_doener_row" else M["STUCCO_CREAM"],
                    M["ROOF_SLATE"], M, seed=seed, roof_type="pitched",
                    shop_sign=sign_map[role], shop_side=road_side,
                )

            # 7. KIRCHBAUNAER STR 3-5 ORANGE-BALCONY ROW (step_103_shot_1_shot1.png!)
            elif role == "kirchbaunaer_orange_row":
                road_side = _pick_road_side(u, n, cx, cz, 1050.0, -290.0)
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, M["STUCCO_GREY"], M["ROOF_SLATE"], M, seed=seed, roof_type="pitched",
                    shop_sign="lattemann_shop", shop_side=road_side,
                    plinth_mat=M["SCIROCCO_DARK"], plinth_h=0.50, balcony_mat=M["BALC_ORANGE"],
                )

            # 3B. FRIEDENSKIRCHE BAUNATAL (Bingeweg 2, OSM 202912537: building=church)
            elif bid == "z4_b051":
                z_bot = z_min - SKIRT_DEPTH
                h_nave = max(7.4, min(8.6, float(w["h_tot"]) * 0.46))
                z_eave = z_mid + h_nave
                z_ridge = z_mid + max(12.2, h_nave + 4.6)
                # White plinth + cream nave with gable ridge along u
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + 0.85, M["CONC_PANEL"], uv=2.4)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_mid + 0.85, z_eave, M["STUCCO_CREAM"], uv=3.0)
                zb.add_pitched_roof(ab, c, u, n, hl, hw, z_eave, z_ridge, M["ROOF_SLATE"], M["STUCCO_CREAM"], M["ANTHRACITE"],
                                    eave_ov=0.55, gable_ov=0.45, ridge_along_n=False)
                # Tall lancet-style recessed THA7 windows on both long facades
                for side_c in ("+n", "-n"):
                    fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, side_c)
                    n_lw = max(3, int(span / 4.2))
                    for li in range(n_lw):
                        off_u = -0.5 * span + (li + 0.5) * (span / n_lw)
                        zb.add_recessed_window(ab, fc0 + fu * off_u + UP * (z_mid + 4.2), fu, fn, 1.05, 3.4,
                                               M["WIN_THA7"], M["STUCCO_WHITE"], M["ALUM_SILL"],
                                               variant="win_stairwell", depth=0.16, add_sill=False)
                        ab.add_obox(fc0 + fu * off_u + UP * (z_mid + 2.38), fu, fn, -0.66, 0.66, 0.0, 0.14,
                                    z_mid - SKIRT_DEPTH, z_mid + 2.38, M["STUCCO_WHITE"], uv=1.2)
                # Square slate-roofed bell tower with pyramidal spire at +u gable end
                tl = min(2.7, hw * 0.52)
                tc = c + u * (hl - tl - 0.25)
                z_tw = z_mid + 16.4
                z_ts = z_mid + 21.4
                ab.add_obox(tc, u, n, -tl, tl, -tl, tl, z_bot, z_mid + 8.6, M["STUCCO_CREAM"], uv=2.8)
                ab.add_obox(tc, u, n, -tl - 0.06, tl + 0.06, -tl - 0.06, tl + 0.06, z_mid + 8.6, z_mid + 9.1, M["CONC_PANEL"], uv=2.0, skip_bottom=False)
                ab.add_obox(tc, u, n, -tl + 0.08, tl - 0.08, -tl + 0.08, tl - 0.08, z_mid + 9.1, z_tw, M["STUCCO_CREAM"], uv=2.8)
                zb.add_hipped_roof(ab, tc, u, n, tl - 0.08, tl - 0.08, z_tw, z_ts, M["ROOF_SLATE"], M["ANTHRACITE"], ov=0.22)
                ab.add_cyl(tc + UP * (z_ts - 0.2), tc + UP * (z_ts + 1.5), 0.05, 0.03, 6, M["SILVER_METAL"])
                for side_t in ("+n", "-n", "+u", "-u"):
                    tfc, tfu, tfn, _ = _face_frame(tc, u, n, tl - 0.08, tl - 0.08, side_t)
                    zb.add_recessed_window(ab, tfc + UP * (z_mid + 13.0), tfu, tfn, 1.0, 1.9,
                                           M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"],
                                           variant="win_stairwell", depth=0.14, add_sill=False)
                    zb.add_recessed_window(ab, tfc + UP * (z_mid + 11.0), tfu, tfn, 0.9, 1.35,
                                           M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"],
                                           variant="win_2pane", depth=0.12, add_sill=False)
                # Covered church entry porch at -u gable end
                pc = c - u * (hl + 0.05)
                ab.add_obox(pc, u, n, -1.6, 1.6, -hw * 0.55, hw * 0.55, z_mid + 0.2, z_mid + 3.4, M["STUCCO_CREAM"], uv=2.4)
                ab.add_obox(pc - u * 0.55, u, n, -2.1, 2.1, -hw * 0.62, hw * 0.62, z_mid + 3.4, z_mid + 3.72, M["ROOF_SLATE"], uv=2.2, skip_bottom=False)
                ab.add_obox(pc - u * 1.56, u, n, -1.05, 1.05, -0.06, 0.08, z_mid + 0.3, z_mid + 2.9, M["WOOD_BROWN"], uv=2.0)
                z_base, h_use = z_mid, z_ts + 1.5 - z_mid

            # 3C. MULTI-STOREY PRIVATE PARKING DECK AN DER BAUNA 1 (OSM 198196985: building=parking multi-storey!)
            elif bid == "z4_b137":
                z_bot = z_min - SKIRT_DEPTH
                n_lev = 3
                lev_h = max(2.85, min(3.25, (float(w["h_tot"]) - 0.5) / n_lev))
                z_top_pd = z_mid + 0.45 + n_lev * lev_h
                # Solid concrete core behind open parking bays
                ab.add_obox(c, u, n, -hl + 0.35, hl - 0.35, -hw + 0.35, hw - 0.35, z_bot, z_top_pd, M["ANTHRACITE"], uv=3.0)
                # Concrete floor slabs & horizontal spandrel bands at each deck level
                for lv in range(n_lev + 1):
                    zs0 = z_mid + 0.45 + lv * lev_h
                    ab.add_obox(c, u, n, -hl - 0.06, hl + 0.06, -hw - 0.06, hw + 0.06, max(z_bot, zs0 - 0.42), zs0, M["CONC_PANEL"], uv=2.6, skip_bottom=(lv == 0))
                # Perimeter concrete columns & galvanized guard rails along each open deck
                n_col_x = max(3, int(L / 5.6))
                for ci in range(n_col_x + 1):
                    ox = -hl + 0.30 + ci * ((L - 0.60) / n_col_x)
                    for oy in (-hw + 0.30, hw - 0.30):
                        ab.add_obox(c + u * ox + n * oy, u, n, -0.30, 0.30, -0.30, 0.30, z_bot, z_top_pd, M["CONC_PANEL"], uv=1.8)
                n_col_y = max(2, int(W / 5.6))
                for ci in range(n_col_y + 1):
                    oy = -hw + 0.30 + ci * ((W - 0.60) / n_col_y)
                    for ox in (-hl + 0.30, hl - 0.30):
                        ab.add_obox(c + u * ox + n * oy, u, n, -0.30, 0.30, -0.30, 0.30, z_bot, z_top_pd, M["CONC_PANEL"], uv=1.8)
                for lv in range(n_lev):
                    z_rail = z_mid + 0.45 + lv * lev_h + 0.92
                    for side_r in ("+n", "-n", "+u", "-u"):
                        rfc, rfu, rfn, rspan = _face_frame(c, u, n, hl - 0.02, hw - 0.02, side_r)
                        ab.add_obox(rfc + UP * z_rail, rfu, rfn, -rspan * 0.5, rspan * 0.5, -0.03, 0.03, -0.04, 0.04, M["SILVER_METAL"], uv=1.2, skip_bottom=False)
                # Ground-floor ramp portal opening on +u short end facing the access lane
                fc_rd, fu_rd, fn_rd, sp_rd = _face_frame(c, u, n, hl + 0.02, hw + 0.02, "+u")
                ab.add_obox(fc_rd + UP * (z_mid + 1.55), fu_rd, fn_rd, -min(2.8, sp_rd * 0.32), min(2.8, sp_rd * 0.32), 0.0, 0.10, -1.25, 1.25, M["GARAGE_DOOR"], uv=2.6)
                zb.add_flat_roof_parapet(ab, c, u, n, hl, hw, z_top_pd, M["FLAT_GRAVEL"], M["SILVER_METAL"], ph=0.55, pt_w=0.16)
                z_base, h_use = z_mid, z_top_pd + 0.55 - z_mid

            # 3D. KINDERTAGESSTAETTE ALBERT-SCHWEITZER-HAUS (Lohweg 3, OSM 753770184: amenity=kindergarten)
            elif bid == "z4_b126":
                z_bot = z_min - SKIRT_DEPTH
                h_kg = max(4.4, min(5.4, float(w["h_tot"])))
                z_wt = z_mid + h_kg
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + 0.42, M["CONC_PANEL"], uv=2.6)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_mid + 0.42, z_wt, M["STUCCO_CREAM"], uv=3.0)
                # Warm timber-clad vertical accent bays + wide low kindergarten ribbon windows
                for side_k in ("+n", "-n", "+u", "-u"):
                    kfc, kfu, kfn, kspan = _face_frame(c, u, n, hl, hw, side_k)
                    if kspan < 4.0:
                        continue
                    n_kw = max(2, int(kspan / 3.6))
                    for ki in range(n_kw):
                        off_k = -0.5 * kspan + (ki + 0.5) * (kspan / n_kw)
                        if (ki + (1 if side_k in ("+u", "-u") else 0)) % 3 == 2:
                            ab.add_obox(kfc + kfu * off_k, kfu, kfn, -0.48, 0.48, 0.0, 0.09,
                                        z_mid + 0.42, z_wt - 0.50, M["WOOD_BROWN"], uv=2.0)
                        else:
                            zb.add_recessed_window(ab, kfc + kfu * off_k + UP * (z_mid + 2.35), kfu, kfn,
                                                   min(2.1, (kspan / n_kw) * 0.72), 1.75,
                                                   M["WIN_THA7"], M["WOOD_BROWN"], M["ALUM_SILL"],
                                                   variant="win_3pane_mirror", depth=0.14)
                zb.add_flat_roof_parapet(ab, c, u, n, hl, hw, z_wt, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.34, pt_w=0.20)
                z_base, h_use = z_mid, h_kg + 0.34

            elif role == "garage_outbuilding":
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, M["STUCCO_GREY"], M["ROOF_SLATE"], M, seed=seed,
                    roof_type="flat", garage_doors=True,
                )

            else:
                w_pal = [M["STUCCO_WHITE"], M["STUCCO_CREAM"], M["STUCCO_GREY"], M["STUCCO_PEACH"]]
                r_pal = [M["ROOF_SLATE"], M["ROOF_CLAY"]]
                is_flat = float(w["h_tot"]) < 5.2
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, w_pal[bi % len(w_pal)], r_pal[bi % len(r_pal)], M, seed=seed,
                    roof_type="flat" if is_flat else "pitched",
                )

            collisions.append(zb.make_obb_record(f"{b['id']}_w{wi}", "building", cx, cz, L, W, yaw, z_base + ts.anc_y, h_use))

    zhu._ensure_zero_road_hits_bm(ab, ts, guard)
    rcs.auto_ground_bmesh(ab, ts, floor_margin=0.45, gap_thresh=0.015)
    return _export_glb("bz_z4_nordhoff_scirocco", ab, mats, {"buildings": len(bldgs)})


# ==============================================================================
# GLB 3: bz_z4_europaplatz_cineplex_aral.glb
# ==============================================================================
def build_europaplatz_cineplex_aral(data, collisions, guard):
    print("\n=== Building GLB 3/4: bz_z4_europaplatz_cineplex_aral ===")
    zb.clear_scene()
    anc_x, anc_z, _ = ANCHORS["bz_z4_europaplatz_cineplex_aral"]
    ts = fsu.FSBSurfaceSampler(TILES, anc_x, anc_z, roi=(735.0, 1045.0, -470.0, -215.0), cell_size=5.0)
    ab = zb.ArchBuilder()

    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats); mats.append(m)

    _add_shared_core_mats(add)
    add("STUCCO_WHITE", zb.make_img_mat("Z4_EStuccoWhite", "z4_stucco_base.jpg", roughness=0.88, tint=(0.90, 0.90, 0.88)))
    add("STUCCO_CREAM", zb.make_img_mat("Z4_EStuccoCream", "z4_stucco_base.jpg", roughness=0.89, tint=(0.82, 0.76, 0.64)))
    add("STUCCO_GREY",  zb.make_img_mat("Z4_EStuccoGrey",  "z4_stucco_base.jpg", roughness=0.88, tint=(0.64, 0.65, 0.66)))
    add("STUCCO_OCHRE", zb.make_img_mat("Z4_EStuccoOchre", "z4_stucco_base.jpg", roughness=0.89, tint=(0.74, 0.60, 0.38)))
    add("BRUTALIST",    zb.make_img_mat("Z4_StadthalleBrutalist", "z4_brutalist_ribbed.jpg", roughness=0.86))
    add("CONC_WALL",    zb.make_img_mat("Z4_EConcreteWall", "z4_concrete_panel.jpg", roughness=0.86))
    add("RED_BRICK",    zb.make_img_mat("Z4_ERedBrick", "z4_red_brick.jpg", roughness=0.86))
    add("ROOF_SLATE",   zb.make_img_mat("Z4_ERoofSlate", "z4_roof_slate.jpg", roughness=0.72))
    add("PAVE_BLOCK",   zb.make_img_mat("Z4_EPaveBlock", "z4_block_paver.jpg", roughness=0.84))

    # Cineplex, MONOS, Aral, Stadthalle signature materials
    add("CINE_DARK",   zb.make_solid_mat("Z4_CineplexCharcoal", (0.14, 0.16, 0.19), roughness=0.58, metallic=0.20))
    add("SILVER_ALU",  zb.make_solid_mat("Z4_BrushedSilverAlu", (0.72, 0.74, 0.76), roughness=0.32, metallic=0.76, spec=0.56))
    add("ARAL_BLUE",   zb.make_solid_mat("Z4_AralCobaltBlue", (0.04, 0.24, 0.68), roughness=0.34, metallic=0.22, spec=0.55))
    add("ARAL_TEAL",   zb.make_solid_mat("Z4_AralPulseTeal", (0.10, 0.68, 0.46), roughness=0.38, spec=0.48))
    add("ARAL_WHITE",  zb.make_solid_mat("Z4_AralWhite", (0.94, 0.95, 0.96), roughness=0.40))

    bldgs = [b for b in data["buildings"] if b["group"] == "europaplatz"]
    for bi, b in enumerate(bldgs):
        role = b["role"]
        for wi, w_raw in enumerate(b["wings"]):
            pad_e = 1.65 if role == "cineplex_main" else 1.35
            w = _safe_wing_dims(guard, w_raw, extra_pad=pad_e)
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = zb.wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, z_max, z_mid = zb.sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = zb.w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            seed = bi * 41 + wi * 13 + 303

            # 1. CINEPLEX BAUNATAL + MONOS WEST WING (step_73.png & step_77_shot_1.png!)
            if role == "cineplex_main":
                h_aud = max(11.0, float(w["h_tot"]))
                h_lob = 7.6
                z_bot = z_min - SKIRT_DEPTH
                fea_side = _pick_road_side(u, n, cx, cz, cx, cz + 45.0)
                fc_edge, fu, fn, span = _face_frame(c, u, n, hl, hw, fea_side)
                depth_tot = (2.0 * hw) if fea_side in ("+n", "-n") else (2.0 * hl)
                # Build ENTIRE Cineplex cleanly in the road-facing (fu, fn) frame!
                # Auditorium box sits strictly behind y = -2.8m; 2F curtain-wall lobby sits at y = -2.4m;
                # Brushed-silver roof cantilevers forward to y = 0.0 (footprint edge -> 0 asphalt hits!).
                aud_back = -depth_tot
                lob_y = -2.4
                ab.add_obox(fc_edge, fu, fn, -span * 0.50, span * 0.50, aud_back, lob_y - 0.10, z_bot, z_mid + h_aud, M["CINE_DARK"], uv=4.0)
                zb.add_flat_roof_parapet(ab, fc_edge + fn * (0.5 * (aud_back + lob_y - 0.10)), fu, fn, span * 0.50, 0.5 * (lob_y - 0.10 - aud_back), z_mid + h_aud, M["FLAT_GRAVEL"], M["SILVER_ALU"], ph=0.42)

                # 2F Lobby recessed curtain-wall core + brushed-silver deeply cantilevered flat roof (+2.45m cantilever!)
                fc0 = fc_edge + fn * lob_y
                ab.add_obox(fc0, fu, fn, -span * 0.50, span * 0.50, -0.35, 2.40, z_mid + h_lob, z_mid + h_lob + 0.78, M["SILVER_ALU"], uv=2.5, skip_bottom=False)
                # Wide brushed-silver piers + aluminum mullions + full 2F glazed curtain-wall lobby!
                n_pan = max(7, int(round(span / 4.0)))
                pw = (span - 1.6) / n_pan
                for pi in range(n_pan + 1):
                    px = -0.5 * (span - 1.6) + pi * pw
                    is_pier = (pi in (0, n_pan, n_pan // 2))
                    tw = 0.62 if is_pier else 0.08
                    ab.add_obox(fc0 + fu * px, fu, fn, -tw, tw, -0.10, 0.36 if is_pier else 0.18, z_mid - 0.4, z_mid + h_lob, M["SILVER_ALU"], uv=1.5)
                    if pi < n_pan:
                        mx = px + 0.5 * pw
                        zb.add_recessed_window(ab, fc0 + fu * mx + UP * (z_mid + 1.90), fu, fn, pw - 0.24, 3.25, M["WIN_THA7"], M["SILVER_ALU"], M["ANTHRACITE"], variant="win_3pane_mirror", depth=0.10, add_sill=False)
                        zb.add_recessed_window(ab, fc0 + fu * mx + UP * (z_mid + 5.50), fu, fn, pw - 0.24, 3.25, M["WIN_THA7"], M["SILVER_ALU"], M["ANTHRACITE"], variant="win_2pane_warm", depth=0.10, add_sill=False)
                        ab.add_obox(fc0 + fu * mx, fu, fn, -pw * 0.48, pw * 0.48, -0.05, 0.12, z_mid + 3.55, z_mid + 3.88, M["SPANDREL"], uv=1.0)
                # Dark anodized glazed entrance vestibule projecting under the silver canopy
                ab.add_obox(fc0 - fu * (span * 0.24), fu, fn, -1.85, 1.85, 0.0, 1.45, z_mid - 0.2, z_mid + 2.95, M["ANTHRACITE"], uv=1.5)
                # Bold cobalt-blue + red-arc CINEPLEX signage on BOTH south glass facade & silver roof fascia!
                ab.add_sign_plate(fc0 + fn * 0.24 + UP * (z_mid + 5.55), fu, fn, 8.2, 2.05, "cineplex_logo", M["SIGNS"], back_mat=M["CINE_DARK"], depth=0.16)
                ab.add_sign_plate(fc0 + fn * 2.42 + UP * (z_mid + h_lob + 0.39), fu, fn, 7.0, 0.90, "cineplex_logo", M["SIGNS"], back_mat=M["SILVER_ALU"], depth=0.05)

                # West-facing corner glazed lobby + MONOS west restaurant wing (exact step_77_shot_1.png!)
                w_face_c = fc_edge - fu * (span * 0.50) + fn * (0.5 * (aud_back + lob_y))
                wu, wn = fn, -fu
                wspan = abs(aud_back - lob_y)
                # West corner lobby glazing + CINEPLEX sign + MONOS wing windows & sign!
                for k_w in range(3):
                    ox_w = wspan * 0.5 - 2.6 - k_w * 3.8
                    zb.add_recessed_window(ab, w_face_c + wu * ox_w + UP * (z_mid + 1.90), wu, wn, 3.1, 3.2, M["WIN_THA7"], M["SILVER_ALU"], M["ANTHRACITE"], variant="win_3pane_mirror", depth=0.10, add_sill=False)
                    zb.add_recessed_window(ab, w_face_c + wu * ox_w + UP * (z_mid + 5.50), wu, wn, 3.1, 3.2, M["WIN_THA7"], M["SILVER_ALU"], M["ANTHRACITE"], variant="win_2pane_warm", depth=0.10, add_sill=False)
                ab.add_sign_plate(w_face_c + wu * (wspan * 0.30) + UP * (z_mid + 5.55), wu, wn, 7.2, 1.90, "cineplex_logo", M["SIGNS"], back_mat=M["CINE_DARK"], depth=0.16)
                ab.add_sign_plate(w_face_c - wu * (wspan * 0.18) + UP * (z_mid + 4.45), wu, wn, 4.4, 1.15, "monos_logo", M["SIGNS"], back_mat=M["CINE_DARK"], depth=0.14)
                z_base, h_use = z_mid, h_aud + 0.45

            # 2. ARAL CONVENIENCE SHOP + CAR WASH + EV PULSE (step_129.png!)
            elif role == "aral_shop":
                h_s = max(4.2, min(5.4, float(w["h_tot"])))
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_min - SKIRT_DEPTH, z_mid + h_s - 0.9, M["ARAL_WHITE"], uv=3.0)
                ab.add_obox(c, u, n, -hl - 0.14, hl + 0.14, -hw - 0.14, hw + 0.14, z_mid + h_s - 0.9, z_mid + h_s + 0.15, M["ARAL_BLUE"], uv=2.0, skip_bottom=False)
                zb.add_flat_roof_parapet(ab, c, u, n, hl, hw, z_mid + h_s + 0.15, M["FLAT_GRAVEL"], M["ARAL_BLUE"], ph=0.25)
                road_side = _pick_road_side(u, n, cx, cz, 830.0, -405.0)
                fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, road_side)
                zb.add_recessed_window(ab, fc0 - fu * (span * 0.16) + UP * (z_mid + 1.65), fu, fn, min(span * 0.44, 6.2), 2.35, M["WIN_THA7"], M["ARAL_BLUE"], M["ALUM_SILL"], variant="win_3pane_mirror")
                # Aral Car Wash ribbed steel sectional garage door (GarageDoorSteelDE!)
                ab.add_obox(fc0 + fu * (span * 0.28) + UP * (z_mid + 1.60), fu, fn, -1.65, 1.65, 0.0, 0.08, -1.55, 1.55, M["GARAGE_DOOR"], uv=3.3)
                ab.add_sign_plate(fc0 + UP * (z_mid + h_s - 0.35), fu, fn, min(5.2, span * 0.65), 0.92, "aral_fascia", M["SIGNS"], back_mat=M["ARAL_BLUE"], depth=0.14)
                z_base, h_use = z_mid, h_s + 0.4

            elif role == "aral_pulse_ev":
                # Aral pulse EV rapid-charging canopy & charger cabinets (bright blue + teal top accent!)
                h_ev = 4.4
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_mid + h_ev - 0.65, z_mid + h_ev, M["ARAL_BLUE"], uv=2.0, skip_bottom=False)
                ab.add_obox(c, u, n, -hl - 0.04, hl + 0.04, -hw - 0.04, hw + 0.04, z_mid + h_ev, z_mid + h_ev + 0.18, M["ARAL_TEAL"], uv=2.0)
                for sx in (-hl * 0.72, hl * 0.72):
                    ab.add_obox(c + u * sx, u, n, -0.22, 0.22, -0.22, 0.22, z_min - 0.8, z_mid + h_ev - 0.65, M["ARAL_BLUE"], uv=1.0)
                # 2 EV charger pedestals
                for ox in (-1.2, 1.2):
                    ab.add_obox(c + u * ox, u, n, -0.36, 0.36, -0.28, 0.28, z_mid - 0.3, z_mid + 2.15, M["ARAL_BLUE"], uv=1.0)
                    ab.add_obox(c + u * ox, u, n, -0.38, 0.38, -0.30, 0.30, z_mid + 2.02, z_mid + 2.22, M["ARAL_TEAL"], uv=1.0)
                road_side = _pick_road_side(u, n, cx, cz, 835.0, -358.0)
                fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, road_side)
                ab.add_sign_plate(fc0 + UP * (z_mid + h_ev - 0.32), fu, fn, min(4.2, span * 0.85), 0.68, "aral_pulse", M["SIGNS"], back_mat=M["ARAL_BLUE"], depth=0.06)
                z_base, h_use = z_mid, h_ev + 0.2

            # 3. STADTHALLE BAUNATAL BRUTALIST FLYTOWER (step_75_shot_2.png!)
            elif role == "stadthalle_main":
                # Keep strictly clipped inside x >= 767.0 so ZERO overlap with Z5 zob_sector_north_carl_bantzer
                h_st = max(14.0, min(22.0, float(w["h_tot"])))
                z_bot = z_min - SKIRT_DEPTH
                h_skirt = h_st * 0.44
                # Dark sloped auditorium skirt + stepped raw brutalist vertical-ribbed concrete flytower!
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + h_skirt, M["CINE_DARK"], uv=3.6)
                ab.add_obox(c, u, n, -hl * 0.78, hl * 0.78, -hw * 0.76, hw * 0.76, z_mid + h_skirt, z_mid + h_st * 0.78, M["BRUTALIST"], uv=3.2)
                if wi == 0:
                    # Stepped upper brutalist concrete stage flytower crown (exact step_75_shot_2.png silhouette!)
                    ab.add_obox(c, u, n, -hl * 0.48, hl * 0.42, -hw * 0.56, hw * 0.56, z_mid + h_st * 0.78, z_mid + h_st, M["BRUTALIST"], uv=3.2)
                    zb.add_flat_roof_parapet(ab, c, u, n, hl * 0.48, hw * 0.56, z_mid + h_st, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.45)
                    fea_side = _pick_road_side(u, n, cx, cz, cx, cz - 90.0)
                    fc0, fu, fn, span = _face_frame(c, u, n, hl * 0.78, hw * 0.76, fea_side)
                    ab.add_sign_plate(fc0 + UP * (z_mid + h_skirt + 2.2), fu, fn, min(7.2, span * 0.45), 1.45, "stadthalle_sign", M["SIGNS"], back_mat=M["ANTHRACITE"], depth=0.14)
                z_base, h_use = z_mid, h_st

            # 4. P3 SUNKEN PARKING DECK & RETAINING WALL (step_75_shot_2.png!)
            elif role == "p3_deck":
                # Paved parking deck + ~1.05m raw concrete retaining perimeter wall along north/east sides
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_min - 1.2, z_mid + 0.08, M["PAVE_BLOCK"], uv=4.0)
                ab.add_obox(c, u, n, -hl, hl, hw - 0.35, hw, z_mid - 0.5, z_mid + 1.05, M["CONC_WALL"], uv=3.0)
                ab.add_obox(c, u, n, -hl, hl, -hw, -hw + 0.35, z_mid - 0.5, z_mid + 1.05, M["CONC_WALL"], uv=3.0)
                ab.add_obox(c, u, n, hl - 0.35, hl, -hw, hw, z_mid - 0.5, z_mid + 1.05, M["CONC_WALL"], uv=3.0)
                z_base, h_use = z_mid, 1.10

            # 5. MARKTSTRASSE 2 (crisp white 4F block with red-brick basement plinth, step_192_shot_4.png!)
            elif role == "marktstrasse_2":
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, M["STUCCO_WHITE"], M["ROOF_SLATE"], M, seed=seed,
                    roof_type="flat", plinth_mat=M["RED_BRICK"], plinth_h=0.95,
                )

            # 6. BABYLON GRILL / RAIFFEISENBANK & EISCAFE CELLINO (step_183_shot_2.png!)
            elif role == "babylon_raiffeisen":
                road_side = _pick_road_side(u, n, cx, cz, cx, cz - 35.0)
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, M["STUCCO_GREY"], M["ROOF_SLATE"], M, seed=seed, roof_type="flat",
                    shop_sign="babylon_grill" if cx > 895.0 else "raiffeisenbank", shop_side=road_side,
                )

            elif role == "cellino_block":
                road_side = _pick_road_side(u, n, cx, cz, cx, cz - 35.0)
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, M["STUCCO_CREAM"], M["ROOF_SLATE"], M, seed=seed, roof_type="flat",
                    shop_sign="eiscafe_cellino", shop_side=road_side,
                )

            else:
                w_pal = [M["STUCCO_WHITE"], M["STUCCO_CREAM"], M["STUCCO_OCHRE"], M["STUCCO_GREY"]]
                is_flat = (role in ("marktplatz_commercial", "europaplatz_block", "marktstrasse_4")) or (float(w["h_tot"]) < 7.0)
                z_base, h_use = _build_generic_german_wing(
                    ab, ts, w, w_pal[bi % len(w_pal)], M["ROOF_SLATE"], M, seed=seed,
                    roof_type="flat" if is_flat else "pitched",
                )

            collisions.append(zb.make_obb_record(f"{b['id']}_w{wi}", "building", cx, cz, L, W, yaw, z_base + ts.anc_y, h_use))

    # Add the signature ARAL GAS STATION BLUE CANOPY + PUMPS strictly on the verified non-asphalt pump island
    # (x in [826.2..833.4], z in [-421.5..-399.5] -> 7.0m x 21.0m, 0 asphalt hits!)
    can_cx, can_cz, can_L, can_W = 829.8, -410.5, 20.0, 6.4
    can_yaw = math.radians(82.0)  # aligned slightly NNE matching Langenbergstrasse
    if not guard.hits_obb(can_cx, can_cz, can_L, can_W, can_yaw, margin_m=0.25):
        u_c, n_c = zb.wing_basis(can_yaw)
        lz_c = ts.surface_y(can_cx, can_cz, mode="max_ground") - ts.anc_y
        lx_c, ly_c = zb.w2l_xy(ts, can_cx, can_cz)
        cc = Vector((lx_c, ly_c, 0.0))
        # Cobalt-blue flat canopy with white bottom fascia & ARAL logos on both sides
        ab.add_obox(cc, u_c, n_c, -can_L * 0.5, can_L * 0.5, -can_W * 0.5, can_W * 0.5, lz_c + 4.45, lz_c + 5.35, M["ARAL_BLUE"], uv=2.5, skip_bottom=False)
        ab.add_obox(cc, u_c, n_c, -can_L * 0.5 - 0.04, can_L * 0.5 + 0.04, -can_W * 0.5 - 0.04, can_W * 0.5 + 0.04, lz_c + 4.35, lz_c + 4.52, M["ARAL_WHITE"], uv=2.5, skip_bottom=False)
        ab.add_sign_plate(cc + n_c * (can_W * 0.5 + 0.04) + UP * (lz_c + 4.92), u_c, n_c, 4.4, 0.80, "aral_fascia", M["SIGNS"], back_mat=M["ARAL_BLUE"], depth=0.04)
        ab.add_sign_plate(cc - n_c * (can_W * 0.5 + 0.04) + UP * (lz_c + 4.92), -u_c, -n_c, 4.4, 0.80, "aral_fascia", M["SIGNS"], back_mat=M["ARAL_BLUE"], depth=0.04)
        ab.add_sign_plate(cc + u_c * (can_L * 0.5 + 0.04) + UP * (lz_c + 4.92), -n_c, u_c, 3.6, 0.80, "aral_fascia", M["SIGNS"], back_mat=M["ARAL_BLUE"], depth=0.04)
        # 4 Slim structural columns + raised concrete pump islands + blue/white fuel dispensers
        for ux in (-6.5, -2.2, 2.2, 6.5):
            ab.add_obox(cc + u_c * ux, u_c, n_c, -0.22, 0.22, -0.22, 0.22, lz_c - 0.8, lz_c + 4.45, M["ARAL_WHITE"], uv=1.0)
            ab.add_obox(cc + u_c * ux, u_c, n_c, -1.35, 1.35, -0.55, 0.55, lz_c - 0.2, lz_c + 0.18, M["CONC_WALL"], uv=1.5)
            ab.add_obox(cc + u_c * ux, u_c, n_c, -0.52, 0.52, -0.32, 0.32, lz_c + 0.18, lz_c + 1.95, M["ARAL_BLUE"], uv=1.0)
            ab.add_obox(cc + u_c * ux, u_c, n_c, -0.46, 0.46, -0.35, 0.35, lz_c + 1.15, lz_c + 1.68, M["ARAL_WHITE"], uv=1.0)
        collisions.append(zb.make_obb_record("z4_aral_canopy", "canopy", can_cx, can_cz, can_L, can_W, can_yaw, lz_c + ts.anc_y, 5.4))

    # Tall ARAL Blue Diamond Price Pylon near FEA frontage (verified non-asphalt at (835.8, -377.0)!)
    py_x, py_z = 835.8, -377.0
    if not guard.hits_point(py_x, py_z, margin_m=0.8):
        plx, ply = zb.w2l_xy(ts, py_x, py_z)
        plz = ts.surface_y(py_x, py_z, mode="max_ground") - ts.anc_y
        pc = Vector((plx, ply, 0.0))
        u_p, n_p = Vector((1.0, 0.0, 0.0)), Vector((0.0, -1.0, 0.0))
        # White mast + blue price box + top white-backed cobalt-blue ARAL diamond!
        ab.add_cyl(pc + UP * (plz - 0.6), pc + UP * (plz + 8.6), 0.16, 0.14, 8, M["ARAL_WHITE"])
        ab.add_obox(pc, u_p, n_p, -1.05, 1.05, -0.18, 0.18, plz + 2.8, plz + 5.8, M["ARAL_BLUE"], uv=1.5)
        ab.add_sign_plate(pc + n_p * 0.18 + UP * (plz + 4.3), u_p, n_p, 1.85, 2.4, "aral_prices", M["SIGNS"], depth=0.03)
        ab.add_sign_plate(pc - n_p * 0.18 + UP * (plz + 4.3), -u_p, -n_p, 1.85, 2.4, "aral_prices", M["SIGNS"], depth=0.03)
        ab.add_sign_plate(pc + n_p * 0.16 + UP * (plz + 7.55), u_p, n_p, 2.4, 2.1, "aral_diamond", M["SIGNS"], back_mat=M["ARAL_WHITE"], depth=0.14)
        ab.add_sign_plate(pc - n_p * 0.16 + UP * (plz + 7.55), -u_p, -n_p, 2.4, 2.1, "aral_diamond", M["SIGNS"], depth=0.04)
        collisions.append(zb.make_obb_record("z4_aral_pylon", "pylon", py_x, py_z, 2.2, 0.6, 0.0, plz + ts.anc_y, 8.8))

    return _export_glb("bz_z4_europaplatz_cineplex_aral", ab, mats, {"buildings": len(bldgs)})


# ==============================================================================
# GLB 4: bz_z4_streetscape_roundabouts.glb (ZERO road_hits!)
# ==============================================================================
def build_streetscape_roundabouts(data, collisions, guard):
    print("\n=== Building GLB 4/4: bz_z4_streetscape_roundabouts ===")
    zb.clear_scene()
    anc_x, anc_z, _ = ANCHORS["bz_z4_streetscape_roundabouts"]
    ts = fsu.FSBSurfaceSampler(TILES, anc_x, anc_z, roi=(690.0, 1265.0, -780.0, -170.0), cell_size=5.0)
    ab = zb.ArchBuilder()

    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats); mats.append(m)

    add("COBBLE",       zb.make_img_mat("Z4_CobbleGranite", "z4_cobble_granite.jpg", roughness=0.82))
    add("BLOCK_PAVE",   zb.make_img_mat("Z4_BlockPaver", "z4_block_paver.jpg", roughness=0.84))
    add("BASALT_GRAV",  zb.make_img_mat("Z4_BasaltGravel", "z4_basalt_gravel.jpg", roughness=0.92))
    add("GRASS",        zb.make_img_mat("Z4_GrassIsland", "z4_grass_verge.jpg", roughness=0.92, spec=0.12))
    add("HEDGE",        upk.make_organic_hedge_foliage_mat("Z4_PrivetHedgeMask", tint=(0.46, 0.58, 0.38)))
    add("PVC_FENCE",    zb.make_img_mat("Z4_PVCFence", "z4_pvc_fence.jpg", roughness=0.68, double_sided=True))
    add("SLATE_WALL",   zb.make_img_mat("Z4_FriedhofSlate", "z4_slate_wall.jpg", roughness=0.88))
    add("RED_BRICK",    zb.make_img_mat("Z4_StreetRedBrick", "z4_red_brick.jpg", roughness=0.86))
    add("CONC_WALL",    zb.make_img_mat("Z4_StreetConcWall", "z4_concrete_panel.jpg", roughness=0.86))
    add("SIGNS",        zb.make_img_mat("Z4_StreetStVO", "z4_signs_atlas.png", roughness=0.38, spec=0.40, alpha=False))
    add("CURB_WHITE",   zb.make_solid_mat("Z4_CurbWhite", (0.78, 0.78, 0.76), roughness=0.80))
    add("GALV_STEEL",   zb.make_solid_mat("Z4_GalvSteel", (0.64, 0.66, 0.68), roughness=0.36, metallic=0.74, spec=0.52))
    add("ANTHRACITE",   zb.make_solid_mat("Z4_StreetAnthracite", (0.13, 0.14, 0.16), roughness=0.48, metallic=0.24))
    add("BROWN_METAL",  zb.make_solid_mat("Z4_ShelterBrown", (0.36, 0.065, 0.095), roughness=0.36, metallic=0.58, spec=0.62))
    add("SHELTER_GL",   zb.make_solid_mat("Z4_ShelterGlass", (0.22, 0.30, 0.36), roughness=0.12, spec=0.86))
    add("WOOD_BENCH",   zb.make_solid_mat("Z4_WoodBench", (0.44, 0.28, 0.15), roughness=0.78))
    add("ORANGE_BIN",   zb.make_solid_mat("Z4_TrashOrange", (0.88, 0.42, 0.10), roughness=0.48))
    add("TRANSF_GREEN", zb.make_solid_mat("Z4_TransfGreen", (0.24, 0.40, 0.26), roughness=0.68))
    add("BEETLE_YEL",   zb.make_solid_mat("Z4_VWBeetleYellow", (0.92, 0.74, 0.10), roughness=0.24, metallic=0.22, spec=0.76))
    add("TACTILE_W",    zb.make_solid_mat("Z4_TactileWhite", (0.90, 0.90, 0.87), roughness=0.74))
    add("SIGN_BACK",    zb.make_solid_mat("Z4_SignBack", (0.50, 0.52, 0.54), roughness=0.58, metallic=0.30))

    stats = {"medians": 0, "shelters": 0, "walls": 0, "guardrails": 0, "lamps": 0, "signs": 0, "bollards": 0}
    clear_trees = []
    st = data["street"]

    def add_sign_post(wx, wz, yaw_deg, sign_key, w_s=0.72, h_s=0.72, h_pole=2.65):
        if guard.hits_point(wx, wz, margin_m=0.35):
            return
        lx, ly = zb.w2l_xy(ts, wx, wz)
        lz = ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y
        pc = Vector((lx, ly, 0.0))
        ab.add_cyl(pc + UP * (lz - 0.55), pc + UP * (lz + h_pole), 0.055, 0.052, 6, M["GALV_STEEL"])
        rad = math.radians(yaw_deg)
        u_s, n_s = zb.wing_basis(rad)
        ab.add_sign_plate(pc + UP * (lz + h_pole - h_s * 0.45), u_s, n_s, w_s, h_s, sign_key, M["SIGNS"], back_mat=M["SIGN_BACK"], depth=0.04, ground_y=lz - 0.55)
        stats["signs"] += 1

    _W6A_CURVED_LAMPS = [(1158.6, -469.5), (1139.2, -486.5), (1176.2, -552.0), (1194.5, -601.5), (1216.5, -566.5), (1195.1, -580.0)]

    def add_streetlamp(wx, wz, arm_yaw_deg, h_lamp=7.4):
        # Avoid duplicates with curved street lamps from bz_z4_altenbauna_streetscape.glb
        if any(math.hypot(wx - _lx, wz - _lz) < 5.5 for _lx, _lz in _W6A_CURVED_LAMPS):
            return
        rad = math.radians(arm_yaw_deg)
        # Ensure BOTH pole base AND luminaire head tip stay strictly off live asphalt (0 road_hits!)
        arm_len = 0.75
        hx = wx + math.cos(rad) * (arm_len + 0.35)
        hz = wz + math.sin(rad) * (arm_len + 0.35)
        if guard.hits_point(wx, wz, margin_m=0.45) or guard.hits_point(hx, hz, margin_m=0.35):
            return
        lx, ly = zb.w2l_xy(ts, wx, wz)
        lz = ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y
        pc = Vector((lx, ly, 0.0))
        ab.add_cyl(pc + UP * (lz - 0.60), pc + UP * (lz + h_lamp), 0.085, 0.052, 6, M["GALV_STEEL"])
        arm = Vector((math.cos(rad), -math.sin(rad), 0.0)).normalized()
        u_a = Vector((-arm.y, arm.x, 0.0))
        ab.add_cyl(pc + UP * (lz + h_lamp - 0.05), pc + arm * arm_len + UP * (lz + h_lamp + 0.12), 0.042, 0.036, 6, M["GALV_STEEL"])
        hc_l = pc + arm * (arm_len + 0.08) + UP * (lz + h_lamp + 0.10)
        ab.add_obox(hc_l, u_a, arm, -0.15, 0.15, -0.28, 0.28, -0.05, 0.05, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
        rcs.add_grounding_sliver(ab, hc_l - u_a * 0.15 - arm * 0.28 - UP * 0.05, M["ANTHRACITE"], lz - 0.60)
        stats["lamps"] += 1

    # ------------------------------------------------------------------
    # 1. BIG EASTERN ROUNDABOUT (step_103_shot_2_shot2.png!)
    #    Sloped granite-cobblestone mountable truck apron + sloped curb + mounded grass center (0 trees!)
    # ------------------------------------------------------------------
    rb = st["big_roundabout"]
    if rb:
        rcx, rcz = rb["cx"], rb["cz"]
        r_outer = max(3.5, rb["min_r"] - 0.25)  # strictly inside non-asphalt island!
        r_inner = r_outer * 0.64
        r_curb = r_inner + 0.28
        rlx, rly = zb.w2l_xy(ts, rcx, rcz)
        rlz = ts.surface_y(rcx, rcz, mode="max_ground") - ts.anc_y
        segs = 32
        ring_out, ring_curb, ring_in = [], [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            wx_o, wz_o = rcx + ca * r_outer, rcz + sa * r_outer
            zy_o = max(rlz, ts.surface_y(wx_o, wz_o, mode="max_ground") - ts.anc_y)
            ring_out.append(Vector((rlx + ca * r_outer, rly - sa * r_outer, zy_o + 0.14)))
            ring_curb.append(Vector((rlx + ca * r_curb, rly - sa * r_curb, zy_o + 0.32)))
            ring_in.append(Vector((rlx + ca * r_inner, rly - sa * r_inner, zy_o + 0.48)))
        c_top = Vector((rlx, rly, rlz + 0.96))  # gently mounded grass center cleanly above FSB grass
        for i in range(segs):
            j = (i + 1) % segs
            ab.add_quad(ring_out[i], ring_out[j], ring_curb[j], ring_curb[i],
                        [(0, 0), (1.2, 0), (1.2, 1.2), (0, 1.2)], M["COBBLE"])
            # Outer concrete curb edge skirt down to road level
            ab.add_quad(ring_out[i] - UP * 0.25, ring_out[j] - UP * 0.25, ring_out[j], ring_out[i],
                        [(0, 0), (1.0, 0), (1.0, 0.25), (0, 0.25)], M["CURB_WHITE"])
            ab.add_quad(ring_curb[i], ring_curb[j], ring_in[j], ring_in[i],
                        [(0, 0), (0.6, 0), (0.6, 0.3), (0, 0.3)], M["CURB_WHITE"])
            ab.add_tri(ring_in[i], ring_in[j], c_top, [(0, 0), (1.0, 0), (0.5, 1.5)], M["GRASS"])
        clear_trees.append({"minX": round(rcx - r_outer - 1.0, 2), "maxX": round(rcx + r_outer + 1.0, 2),
                            "minZ": round(rcz - r_outer - 1.0, 2), "maxZ": round(rcz + r_outer + 1.0, 2)})
        collisions.append(zb.make_obb_record("z4_big_roundabout_island", "roundabout_island", rcx, rcz, r_inner * 2.0, r_inner * 2.0, 0.0, rlz + ts.anc_y, 0.95))
        # Neat low chevron signs on north/south/east approaches (leaving west sightline to Hotel Scirocco portholes crystal clear!)
        for ang_deg in (30, 150, 270):
            ar = math.radians(ang_deg)
            sx = rcx + math.cos(ar) * (r_inner - 0.55)
            sz = rcz + math.sin(ar) * (r_inner - 0.55)
            add_sign_post(sx, sz, ang_deg + 90.0, "z625_chevron", w_s=0.90, h_s=0.38, h_pole=1.25)
        for ang_deg in (0, 90, 180, 270):
            ar = math.radians(ang_deg)
            ax = rcx + math.cos(ar) * (r_outer + 10.5)
            az = rcz + math.sin(ar) * (r_outer + 10.5)
            add_sign_post(ax, az, ang_deg, "z350_crosswalk", w_s=0.68, h_s=0.68, h_pole=2.45)

    # ------------------------------------------------------------------
    # 2. NE ALTENBAUNA JUNCTION MEDIAN ISLAND (clean grass nose + granite/white
    #    curb + Z222 keep-right sign; HUNT bonus: removed invented VW Beetle
    #    sculpture & brick pedestal that never existed in real Street View!)
    # ------------------------------------------------------------------
    vw = st["vw_beetle_island"]
    if vw:
        vcx, vcz = float(vw["cx"]), float(vw["cz"])
        # Trace the exact non-asphalt strip from zb.AsphaltGuard.grid (0.25 m raster)
        # via 4-neighbour flood fill from the island centre, then inset 0.35 m from
        # live GM_ASPHALT so every median vertex passes guard.hits_point == False.
        from collections import deque
        g = guard.grid
        nxg = int(guard.nx); nzg = int(guard.nz)
        resg = float(guard.res)
        sx = int(round((vcx - guard.gx0) / resg))
        sz = int(round((vcz - guard.gz0) / resg))
        comp = set()
        if 0 <= sx < nxg and 0 <= sz < nzg and not g[sz, sx]:
            comp.add((sx, sz))
            dq = deque([(sx, sz)])
            while dq:
                ix, iz = dq.popleft()
                for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    jx, jz = ix + dx, iz + dz
                    if 0 <= jx < nxg and 0 <= jz < nzg and (jx, jz) not in comp and not g[jz, jx]:
                        comp.add((jx, jz))
                        dq.append((jx, jz))
        col_z = {}
        for ix, iz in comp:
            wx = guard.gx0 + ix * resg
            wz = guard.gz0 + iz * resg
            col_z.setdefault(int(round((wx - 1188.0) / 2.0)), []).append(wz)
        rows_xz = []
        for kx in sorted(col_z):
            if kx < 1 or kx > 19:
                continue
            x = 1188.0 + kx * 2.0
            zs = sorted(col_z[kx])
            zlo, zhi = zs[0], zs[-1]
            zc = 0.5 * (zlo + zhi)
            hw = max(0.0, 0.5 * (zhi - zlo) - 0.38)
            if hw < 0.28:
                continue
            # Verify both edges + centre are strictly off asphalt
            while hw > 0.24 and (guard.hits_point(x, zc - hw, margin_m=0.0) or
                                 guard.hits_point(x, zc + hw, margin_m=0.0) or
                                 guard.hits_point(x, zc, margin_m=0.0)):
                hw -= 0.08
            if hw < 0.24:
                continue
            rows_xz.append((x, zc, hw))
        # Trim tiny end rows to leave clearance for curb skirt vertices
        if len(rows_xz) >= 3:
            rows_xz = rows_xz[:-1]
        clear_trees.append({"minX": round(vcx - 9.0, 2), "maxX": round(vcx + 9.0, 2),
                            "minZ": round(vcz - 7.0, 2), "maxZ": round(vcz + 7.0, 2)})
        if len(rows_xz) >= 2:
            curb_w = 0.16
            curb_h = 0.14
            grass_drop = 0.025
            skirt_dn = 0.45
            row_v = []
            for (x, zc, hw) in rows_xz:
                # Road reference level from surrounding live asphalt just outside edges
                y_l = ts.surface_y(x, zc - (hw + 1.2), mode="max_ground")
                y_r = ts.surface_y(x, zc + (hw + 1.2), mode="max_ground")
                yr = max(y_l, y_r) - ts.anc_y
                yt = yr + curb_h
                yb = yr - skirt_dn
                # Blender local: X east = wx-anc, Y north = -(wz-anc)
                lx = x - ts.anc_wx
                zc_l = -(zc - ts.anc_wz)
                hw_l = hw
                d = {
                    "x": x, "zc": zc, "hw": hw,
                    "a_t": Vector((lx, zc_l - (hw_l - 0.0), yt)),   # north edge? local Y = -(wz)
                    "b_t": Vector((lx, zc_l - (hw_l - curb_w), yt)),
                    "c_t": Vector((lx, zc_l + (hw_l - curb_w), yt)),
                    "d_t": Vector((lx, zc_l + (hw_l - 0.0), yt)),
                    "a_b": Vector((lx, zc_l - (hw_l - 0.0), yb)),
                    "d_b": Vector((lx, zc_l + (hw_l - 0.0), yb)),
                    "yt": yt, "yr": yr,
                }
                row_v.append(d)
            for k in range(len(rows_xz) - 1):
                a = row_v[k]; b = row_v[k + 1]
                # North side curb outer wall (local -Y side = world z+)
                ab.add_quad(a["a_b"], b["a_b"], b["a_t"], a["a_t"], [(0, 0), (2.0, 0), (2.0, 0.14), (0, 0.14)], M["CURB_WHITE"])
                # North curb cap
                ab.add_quad(a["a_t"], b["a_t"], b["b_t"], a["b_t"], [(0, 0), (2.0, 0), (2.0, 0.16), (0, 0.16)], M["CURB_WHITE"])
                # South side curb outer wall (local +Y = world z-)
                ab.add_quad(a["d_t"], b["d_t"], b["d_b"], a["d_b"], [(0, 0), (2.0, 0), (2.0, 0.14), (0, 0.14)], M["CURB_WHITE"])
                # South curb cap
                ab.add_quad(a["c_t"], a["d_t"], b["d_t"], b["c_t"], [(0, 0), (0.16, 0), (0.16, 2.0), (0, 2.0)], M["CURB_WHITE"])
                # Grass top slightly below curb cap
                ga = Vector((a["b_t"].x, a["b_t"].y, a["yt"] - grass_drop))
                gb = Vector((b["b_t"].x, b["b_t"].y, b["yt"] - grass_drop))
                gc = Vector((b["c_t"].x, b["c_t"].y, b["yt"] - grass_drop))
                gd = Vector((a["c_t"].x, a["c_t"].y, a["yt"] - grass_drop))
                ab.add_quad(ga, gb, gc, gd, [(0, 0), (2.0, 0), (2.0, a["hw"] * 2 - 0.32), (0, a["hw"] * 2 - 0.32)], M["GRASS"])
            # End caps (nose + tail)
            for idx, sgn in ((0, -1.0), (len(rows_xz) - 1, 1.0)):
                d = row_v[idx]
                # vertical curb end wall
                ab.add_quad(d["a_b"], d["d_b"], d["d_t"], d["a_t"], [(0, 0), (d["hw"] * 2.0, 0), (d["hw"] * 2.0, 0.14), (0, 0.14)], M["CURB_WHITE"])
                # top cap over end
                ab.add_quad(d["a_t"], d["b_t"], d["c_t"], d["d_t"], [(0, 0), (0.16, 0), (0.16, d["hw"] * 2.0), (0, d["hw"] * 2.0)], M["CURB_WHITE"])
            stats["medians"] += 1
        # Blue StVO Z222 keep-right sign on galvanized pole at the west-facing nose
        for (sx_try, sz_try) in ((1195.1, -580.0), (1196.0, -580.4), (1197.0, -580.5)):
            if not guard.hits_point(sx_try, sz_try, margin_m=0.35):
                lx_s, ly_s = zb.w2l_xy(ts, sx_try, sz_try)
                lz_s = ts.surface_y(sx_try, sz_try, mode="max_ground") - ts.anc_y + 0.10
                pc_s = Vector((lx_s, ly_s, 0.0))
                ab.add_cyl(pc_s + UP * (lz_s - 0.55), pc_s + UP * (lz_s + 2.55), 0.052, 0.050, 6, M["GALV_STEEL"])
                u_s, n_s = zb.wing_basis(math.radians(90.0))
                ab.add_sign_plate(pc_s + UP * (lz_s + 2.32), u_s, n_s, 0.62, 0.62, "z222_keepright", M["SIGNS"], back_mat=M["SIGN_BACK"], depth=0.04, ground_y=lz_s - 0.55)
                stats["signs"] += 1
                break

    # ------------------------------------------------------------------
    # 3. RAISED CENTRAL MEDIANS (strictly inside extracted non-asphalt slots!)
    #    - Heinrich-Nordhoff-Strasse: dark basalt-gravel median + crisp white concrete curbs (step_88_shot_1)
    #    - Kirchbaunaer Strasse: cobblestone/grass median + white curbs
    #    - Friedrich-Ebert-Allee East: granite-cobblestone median + rounded noses (step_129)
    #    - Altenritter Strasse East: grass central median + red-brick curb strips!
    # ------------------------------------------------------------------
    SF_med = rcs.SmoothHeightField(ts, (690.0, 1265.0, -780.0, -170.0), step=3.0, sigma_m=3.0, mode="max_ground", roof_clamp=0.85)

    def build_median_runs(pts_list, fill_mat, curb_mat, max_gap=4.5, h_med=0.18, is_ew=False):
        if len(pts_list) < 2:
            return
        runs = []
        cur = [pts_list[0]]
        for p in pts_list[1:]:
            dist = math.hypot(p[0] - cur[-1][0], p[1] - cur[-1][1])
            if dist <= max_gap:
                cur.append(p)
            else:
                if len(cur) >= 2:
                    runs.append(cur)
                cur = [p]
        if len(cur) >= 2:
            runs.append(cur)

        for run in runs:
            for k in range(len(run) - 1):
                x0, z0, w0 = run[k]
                x1, z1, w1 = run[k + 1]
                mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
                seg_l = math.hypot(x1 - x0, z1 - z0)
                if seg_l < 0.5:
                    continue
                seg_w = max(0.65, min(3.4, min(w0, w1) - 0.60))
                yaw = math.atan2(z1 - z0, x1 - x0)
                if guard.hits_obb(mx, mz, seg_l, seg_w, yaw, margin_m=0.22):
                    # Try narrowing slightly
                    seg_w = max(0.45, seg_w - 0.45)
                    if guard.hits_obb(mx, mz, seg_l, seg_w, yaw, margin_m=0.18):
                        continue
                u_m, n_m = zb.wing_basis(yaw)
                lx, ly = zb.w2l_xy(ts, mx, mz)
                z_a = SF_med(x0, z0) - ts.anc_y
                z_b = SF_med(x1, z1) - ts.anc_y
                lz = min(z_a, z_b) - 0.06
                mc = Vector((lx, ly, 0.0))
                # Outer curb strips + inner basalt/grass/cobble fill (buried -0.55m into terrain)
                ab.add_obox(mc, u_m, n_m, -seg_l * 0.52, seg_l * 0.52, -seg_w * 0.5, seg_w * 0.5, lz - 0.55, lz + h_med, curb_mat, uv=1.5)
                if seg_w > 0.65:
                    ab.add_obox(mc, u_m, n_m, -seg_l * 0.50, seg_l * 0.50, -seg_w * 0.5 + 0.16, seg_w * 0.5 - 0.16, lz + h_med - 0.02, lz + h_med + 0.04, fill_mat, uv=2.2)
                stats["medians"] += 1

    build_median_runs(st["nordhoff_median"], M["BASALT_GRAV"], M["CURB_WHITE"], max_gap=4.2, h_med=0.18)
    build_median_runs(st["kirchbaunaer_median"], M["COBBLE"], M["CURB_WHITE"], max_gap=4.2, h_med=0.16)
    build_median_runs(st["fea_median"], M["COBBLE"], M["CURB_WHITE"], max_gap=4.2, h_med=0.16, is_ew=True)
    # Filter false altenritter_median outliers (hits in side asphalt pocket x=944..974)
    _am_raw = list(st["altenritter_median"])
    _am_good = [p for p in _am_raw if not (944.0 <= float(p[0]) <= 974.0 and float(p[1]) < -650.0)]
    _am_clean = []
    if len(_am_good) >= 2:
        _gx_a = [float(p[0]) for p in _am_good]
        _gz_a = [float(p[1]) for p in _am_good]
        for p in _am_raw:
            if 944.0 <= float(p[0]) <= 974.0 and float(p[1]) < -650.0:
                _am_clean.append((float(p[0]), float(np.interp(float(p[0]), _gx_a, _gz_a)), p[2] if len(p) > 2 else 5.0))
            else:
                _am_clean.append(p)
    else:
        _am_clean = _am_raw
    build_median_runs(_am_clean, M["GRASS"], M["RED_BRICK"], max_gap=4.5, h_med=0.18, is_ew=True)

    # ------------------------------------------------------------------
    # 4. BAUNA STREAM BRIDGE STEEL VERTICAL-BAR GUARDRAILS (Heinrich-Nordhoff-Str, step_88_shot_3!)
    # ------------------------------------------------------------------
    bridge_edges = [e for e in st["nordhoff_edges"] if -542.0 <= e[0] <= -508.0]
    for side_idx, sign in ((1, -1.0), (2, 1.0)):  # west edge (idx 1) and east edge (idx 2)
        for k in range(len(bridge_edges) - 1):
            z0, z1 = bridge_edges[k][0], bridge_edges[k + 1][0]
            x0 = bridge_edges[k][side_idx] + sign * 2.2
            x1 = bridge_edges[k + 1][side_idx] + sign * 2.2
            mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            if guard.hits_point(mx, mz, margin_m=0.45):
                continue
            seg_l = math.hypot(x1 - x0, z1 - z0)
            yaw = math.atan2(z1 - z0, x1 - x0)
            u_g, n_g = zb.wing_basis(yaw)
            lx, ly = zb.w2l_xy(ts, mx, mz)
            lz = ts.surface_y(mx, mz, mode="max_ground") - ts.anc_y
            gc = Vector((lx, ly, 0.0))
            # Low concrete bridge curb + light-grey top/bottom steel rails + vertical picket bars
            ab.add_obox(gc, u_g, n_g, -seg_l * 0.52, seg_l * 0.52, -0.14, 0.14, lz - 0.55, lz + 0.18, M["CURB_WHITE"], uv=1.5)
            ab.add_obox(gc, u_g, n_g, -seg_l * 0.52, seg_l * 0.52, -0.04, 0.04, lz + 1.05, lz + 1.12, M["GALV_STEEL"], uv=1.0)
            rcs.add_grounding_sliver(ab, gc - u_g * (seg_l * 0.52) - n_g * 0.04 + UP * (lz + 1.05), M["GALV_STEEL"], lz - 0.55)
            ab.add_obox(gc, u_g, n_g, -seg_l * 0.52, seg_l * 0.52, -0.03, 0.03, lz + 0.28, lz + 0.33, M["GALV_STEEL"], uv=1.0)
            rcs.add_grounding_sliver(ab, gc - u_g * (seg_l * 0.52) - n_g * 0.03 + UP * (lz + 0.28), M["GALV_STEEL"], lz - 0.55)
            n_bars = max(4, int(seg_l / 0.25))
            for bi_b in range(n_bars):
                ox = -seg_l * 0.48 + seg_l * 0.96 * bi_b / max(1, n_bars - 1)
                ab.add_cyl(gc + u_g * ox + UP * (lz - 0.50), gc + u_g * ox + UP * (lz + 1.08), 0.016, 0.016, 4, M["GALV_STEEL"])
            stats["guardrails"] += 1

    # ------------------------------------------------------------------
    # 5. UPGRADED 1 FRIEDRICH-EBERT-ALLEE & 9 KIRCHBAUNAER STRASSE PBR STREETSCAPE
    #    (Coursed natural stone retaining wall, block-paved parking lay-bys, curbed
    #     tree pits with dark metal U-bars, central median & wide block-paved sidewalks!)
    # ------------------------------------------------------------------
    zhu.upgrade_fea_and_kirchbaunaer_streetscape(ab, ts, mats, M, guard, collisions, stats)

    # ------------------------------------------------------------------
    # 6. SIGNATURE BUS SHELTERS, TACTILE PAVING & HILLSIDE STAIRCASE!
    #    - FEA East 4-bay curved-roof glass bus shelter + benches + map vitrine + orange bin + green transformer (step_134.png!)
    #    - Altenritter East curved-roof glass bus shelter + tactile paving + hillside concrete stairs (x~1028, z~-644)
    #    - Kirchbaunaer / P1 brown-metal pitched-glass bus shelter + bollards
    # ------------------------------------------------------------------
    # A) FEA 4-bay bus shelter on north side of Friedrich-Ebert-Allee (~966.8, -375.5)
    sh1_x, sh1_z = 966.8, -374.5
    for dz_try in (0.0, -1.5, -3.0, -4.5):
        if not guard.hits_obb(sh1_x, sh1_z + dz_try, 7.6, 2.2, 0.0, margin_m=0.4):
            sh1_z += dz_try
            break
    if not guard.hits_obb(sh1_x, sh1_z, 7.6, 2.2, 0.0, margin_m=0.35):
        lx, ly = zb.w2l_xy(ts, sh1_x, sh1_z)
        lz = ts.surface_y(sh1_x, sh1_z, mode="max_ground") - ts.anc_y
        u_s = Vector((1.0, 0.0, 0.0))
        n_s = Vector((0.0, -1.0, 0.0))  # faces south toward FEA
        zb.add_curved_bus_shelter(ab, Vector((lx, ly, lz)), u_s, n_s, 4, M["GALV_STEEL"], M["SHELTER_GL"],
                                  M["WOOD_BENCH"], M["CURB_WHITE"], M["SIGNS"], M["ORANGE_BIN"], M["TRANSF_GREEN"], add_transformer=True)
        # White tactile boarding strip in front of shelter
        if not guard.hits_obb(sh1_x, sh1_z + 1.6, 8.0, 0.65, 0.0, margin_m=0.25):
            n_seg_t = 8
            for si_t in range(n_seg_t):
                xa_t = -4.0 + 8.0 * si_t / n_seg_t
                xb_t = -4.0 + 8.0 * (si_t + 1) / n_seg_t
                xm_t = sh1_x + 0.5 * (xa_t + xb_t)
                lz_t = ts.surface_y(xm_t, sh1_z + 1.6, mode="max_ground") - ts.anc_y
                tlx_t, tly_t = zb.w2l_xy(ts, xm_t, sh1_z + 1.6)
                ab.add_obox(Vector((tlx_t, tly_t, 0.0)), u_s, n_s, xa_t, xb_t, -0.32, 0.32, lz_t - 0.06, lz_t + 0.035, M["TACTILE_W"], uv=1.0)
        add_sign_post(sh1_x + 4.4, sh1_z + 1.1, 0.0, "bus_h", w_s=0.48, h_s=0.48, h_pole=2.75)
        collisions.append(zb.make_obb_record("z4_fea_4bay_bus_shelter", "shelter", sh1_x, sh1_z, 7.0, 1.9, 0.0, lz + ts.anc_y, 2.7))
        stats["shelters"] += 1

    # B) Altenritter Strasse East curved-roof bus shelter + white tactile strip + hillside concrete staircase (x~1028, z~-644)
    sh2_x, sh2_z = 1028.0, -648.0
    for dz_try in (0.0, -2.0, -4.0, 2.0, 4.0):
        if not guard.hits_obb(sh2_x, sh2_z + dz_try, 4.5, 2.2, math.radians(12.0), margin_m=0.4):
            sh2_z += dz_try
            break
    if not guard.hits_obb(sh2_x, sh2_z, 4.5, 2.2, math.radians(12.0), margin_m=0.35):
        lx, ly = zb.w2l_xy(ts, sh2_x, sh2_z)
        lz = ts.surface_y(sh2_x, sh2_z, mode="max_ground") - ts.anc_y
        u_s, n_s = zb.wing_basis(math.radians(12.0))
        zb.add_curved_bus_shelter(ab, Vector((lx, ly, lz)), u_s, n_s, 2, M["GALV_STEEL"], M["SHELTER_GL"],
                                  M["WOOD_BENCH"], M["CURB_WHITE"], M["SIGNS"], M["ORANGE_BIN"])
        add_sign_post(sh2_x + 2.8, sh2_z + 0.5, 12.0, "bus_h", w_s=0.48, h_s=0.48, h_pole=2.75)
        # Hillside concrete staircase ascending north behind the bus stop!
        for step_i in range(10):
            sx_w = sh2_x - 3.5
            sz_w = sh2_z - 2.2 - step_i * 0.42
            if not guard.hits_point(sx_w, sz_w, margin_m=0.3):
                slx, sly = zb.w2l_xy(ts, sx_w, sz_w)
                ab.add_obox(Vector((slx, sly, lz + step_i * 0.18)), u_s, n_s, -1.1, 1.1, -0.22, 0.22, -0.5, 0.18, M["CONC_WALL"], uv=1.5)
        collisions.append(zb.make_obb_record("z4_altenritter_bus_shelter", "shelter", sh2_x, sh2_z, 3.8, 1.9, math.radians(12.0), lz + ts.anc_y, 2.7))
        stats["shelters"] += 1

    # C) Brown-metal pitched-glass bus shelter on Kirchbaunaer Str. west side near P1 (~1042, -278)
    sh3_x, sh3_z = 1044.0, -278.0
    for dx_try in (0.0, -2.0, -4.0, 2.0):
        if not guard.hits_obb(sh3_x + dx_try, sh3_z, 4.2, 2.0, math.radians(112.0), margin_m=0.4):
            sh3_x += dx_try
            break
    if not guard.hits_obb(sh3_x, sh3_z, 4.2, 2.0, math.radians(112.0), margin_m=0.35):
        lx, ly = zb.w2l_xy(ts, sh3_x, sh3_z)
        lz = min(ts.surface_y(sh3_x, sh3_z, mode="max_ground"), ts.hgt_at(sh3_x, sh3_z) + 0.15) - ts.anc_y
        u_s, n_s = zb.wing_basis(math.radians(112.0))
        zb.add_curved_bus_shelter(ab, Vector((lx, ly, lz)), u_s, n_s, 2, M["BROWN_METAL"], M["SHELTER_GL"],
                                  M["WOOD_BENCH"], M["CURB_WHITE"], M["SIGNS"], flat_roof=True)
        add_sign_post(sh3_x + 0.6, sh3_z + 2.5, 112.0, "bus_h", w_s=0.48, h_s=0.48, h_pole=2.75)
        collisions.append(zb.make_obb_record("z4_kirchbaunaer_bus_shelter", "shelter", sh3_x, sh3_z, 3.8, 1.9, math.radians(112.0), lz + ts.anc_y, 2.7))
        stats["shelters"] += 1

    # ------------------------------------------------------------------
    # 7. HEINRICH-NORDHOFF-STR 45-DEGREE BLOCK-PAVED PARKING BAYS (step_97.png!)
    #    Along Neue Apotheke / Nimet Markt / City Doener east frontage (z in [-430..-368])
    # ------------------------------------------------------------------
    park_edges = [e for e in st["nordhoff_edges"] if -432.0 <= e[0] <= -366.0]
    for k in range(0, len(park_edges), 2):
        pz = park_edges[k][0]
        px = park_edges[k][2] + 3.2
        if not guard.hits_obb(px, pz, 4.6, 2.3, math.radians(45.0), margin_m=0.30):
            u_p, n_p = zb.wing_basis(math.radians(45.0))
            lx, ly = zb.w2l_xy(ts, px, pz)
            lz = ts.surface_y(px, pz, mode="max_ground") - ts.anc_y
            ab.add_obox(Vector((lx, ly, lz)), u_p, n_p, -2.2, 2.2, -1.1, 1.1, -0.05, 0.03, M["BLOCK_PAVE"], uv=2.2)
            # Crisp white stall divider line
            ab.add_obox(Vector((lx, ly, lz)), u_p, n_p, -2.15, 2.15, 1.05, 1.16, 0.02, 0.045, M["TACTILE_W"], uv=1.0)
    add_sign_post(1126.0, -408.0, 290.0, "z314_parking", w_s=0.58, h_s=0.58, h_pole=2.55)

    # ------------------------------------------------------------------
    # 8. ALTENRITTER EAST SIDEWALKS, BOLLARD LIGHTS, PRIVACY FENCES, HEDGES & STREETLIGHTS
    # ------------------------------------------------------------------
    # Clipped hedges & dark woven PVC fences + bollard lights along Altenritter Strasse East verges
    for idx, e in enumerate(st["altenritter_edges"]):
        ex, z_n, z_s = e
        # North verge (z_n - 2.6m) & South verge (z_s + 2.6m)
        if idx % 3 == 0:
            add_streetlamp(ex, z_n - 1.6, 90.0)
            add_streetlamp(ex, z_s + 1.6, 270.0)
        # Cylindrical bollard lights along south frontage service lane (x in [760..1040])
        if 760.0 <= ex <= 1040.0 and idx % 2 == 0:
            bx, bz = ex, z_s + 2.2
            if not guard.hits_point(bx, bz, margin_m=0.45):
                blx, bly = zb.w2l_xy(ts, bx, bz)
                blz = ts.surface_y(bx, bz, mode="max_ground") - ts.anc_y
                ab.add_cyl(Vector((blx, bly, blz - 0.40)), Vector((blx, bly, blz + 0.92)), 0.075, 0.075, 6, M["ANTHRACITE"])
                ab.add_cyl(Vector((blx, bly, blz + 0.88)), Vector((blx, bly, blz + 0.96)), 0.078, 0.078, 6, M["TACTILE_W"])
                stats["bollards"] += 1
        # Clipped hedges & dark PVC privacy fence panels on Altenritter south verge (x in [800..1110])
        if 800.0 <= ex <= 1110.0 and idx % 2 == 0 and idx + 1 < len(st["altenritter_edges"]):
            hx, hz = ex, z_s + 3.8
            if not guard.hits_obb(hx, hz, 3.6, 0.8, 0.0, margin_m=0.5):
                hlx, hly = zb.w2l_xy(ts, hx, hz)
                hlz = ts.surface_y(hx, hz, mode="max_ground") - ts.anc_y
                u_h, n_h = Vector((1.0, 0.0, 0.0)), Vector((0.0, -1.0, 0.0))
                if idx % 4 == 0:
                    lxa_v, lya_v = zb.w2l_xy(ts, hx - 1.7, hz)
                    lxb_v, lyb_v = zb.w2l_xy(ts, hx + 1.7, hz)
                    def _alt_road(lx_q, ly_q):
                        qxw, qzw = ts.anc_wx + lx_q, ts.anc_wz - ly_q
                        return guard.hits_point(qxw, qzw, margin_m=0.35)
                    zb.add_low_leaf_hedge(
                        ab, (lxa_v, lya_v), (lxb_v, lyb_v), lambda lx_q, ly_q: ts.surface_y(ts.anc_wx + lx_q, ts.anc_wz - ly_q, mode="max_ground") - ts.anc_y,
                        width=0.80, height=1.05, leaf_mat_idx=M["HEDGE"],
                        seed=7300 + idx, layers=3, card_size=0.88, is_road_fn=_alt_road,
                    )
                else:
                    ab.add_obox(Vector((hlx, hly, hlz)), u_h, n_h, -1.8, 1.8, -0.06, 0.06, -0.55, 1.55, M["PVC_FENCE"], uv=1.8)

    # Streetlamps along Heinrich-Nordhoff-Strasse, FEA East, and Kirchbaunaer Strasse
    for idx, e in enumerate(st["nordhoff_edges"]):
        if idx % 5 == 0:
            add_streetlamp(e[1] - 1.5, e[0], 0.0)
            add_streetlamp(e[2] + 1.5, e[0], 180.0)
    for idx, e in enumerate(st["fea_edges"]):
        if idx % 5 == 0:
            add_streetlamp(e[0], e[1] - 1.6, 90.0)
            add_streetlamp(e[0], e[2] + 1.6, 270.0)
    for idx, e in enumerate(st["kirchbaunaer_edges"]):
        if idx % 5 == 0:
            add_streetlamp(e[1] - 1.5, e[0], 0.0)
            add_streetlamp(e[2] + 1.5, e[0], 180.0)

    # P1 / Marktstrasse bollards along west frontage of Kirchbaunaer Str. (z in [-315..-245])
    for bz_i in range(-312, -246, 6):
        bx = 1044.0 + (bz_i + 312.0) * (-18.0 / 66.0)
        if not guard.hits_point(bx, float(bz_i), margin_m=0.5):
            blx, bly = zb.w2l_xy(ts, bx, float(bz_i))
            blz = ts.surface_y(bx, float(bz_i), mode="max_ground") - ts.anc_y
            ab.add_cyl(Vector((blx, bly, blz - 0.40)), Vector((blx, bly, blz + 0.88)), 0.065, 0.065, 6, M["ANTHRACITE"])
            stats["bollards"] += 1

    zhu._ensure_zero_road_hits_bm(ab, ts, guard)
    rcs.auto_ground_bmesh(ab, ts, floor_margin=0.45, gap_thresh=0.015, guard=guard)
    res = _export_glb("bz_z4_streetscape_roundabouts", ab, mats, stats)
    res["clear_trees"] = clear_trees
    return res


def main():
    import copy
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    # Cleanly exclude UF-1 radial domain (r < 86m around (1071.9, -341.35)) from Z4 streetscape
    # so there is ZERO duplication with uf1_east_roundabout_streetscape.glb!
    data = copy.deepcopy(raw_data)
    rcx, rcz = ul.RB_CX, ul.RB_CZ
    st = data["street"]
    st["big_roundabout"] = None
    def _outside_uf1(x, z, r_excl=86.0):
        return math.hypot(float(x) - rcx, float(z) - rcz) >= r_excl
    st["nordhoff_median"] = [p for p in st["nordhoff_median"] if _outside_uf1(p[0], p[1], 86.0) and float(p[1]) < -430.0]
    st["kirchbaunaer_median"] = []  # Handled in full PBR by upgrade_fea_and_kirchbaunaer_streetscape!
    st["fea_median"] = [p for p in st["fea_median"] if _outside_uf1(p[0], p[1], 86.0)]
    st["nordhoff_edges"] = [e for e in st["nordhoff_edges"] if float(e[0]) < -430.0]
    st["kirchbaunaer_edges"] = [e for e in st["kirchbaunaer_edges"] if float(e[0]) > -246.0]
    st["fea_edges"] = [e for e in st["fea_edges"] if _outside_uf1(e[0], 0.5 * (e[1] + e[2]), 86.0)]

    guard = zb.AsphaltGuard()
    collisions = []
    results = []

    results.append(build_altenritter_altenbauna(data, collisions, guard))
    results.append(build_nordhoff_scirocco(data, collisions, guard))
    results.append(zhu.build_europaplatz_cineplex_aral_v2(data, collisions, guard, _export_glb, _safe_wing_dims, _build_generic_german_wing))
    results.append(zhu.build_rathaus_shell_kirchbaunaer_v2(data, collisions, guard, _export_glb, _safe_wing_dims, _build_generic_german_wing))
    results.append(build_streetscape_roundabouts(data, collisions, guard))

    coll_path = rc.export_collision_boxes("Z4", collisions)
    print(f"\nExported {len(collisions)} Z4 collision boxes -> {coll_path}")

    summary = {
        "zone": "Z4",
        "zone_id": "bz_altenritter_ne_nordhoff",
        "collision_boxes_path": coll_path,
        "collision_boxes_count": len(collisions),
        "glbs": results,
    }
    sum_path = os.path.join(BASE_DIR, "build_summary.json")
    with open(sum_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=True)
    print("Wrote build summary ->", sum_path)


if __name__ == "__main__":
    main()
