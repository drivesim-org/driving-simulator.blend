#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UF-1 Hero Buildings 1:1 Photogrammetric PBR Builder (uf1_hotel_scirocco_corners.glb).
Builds the 17 hero buildings framing the Big Eastern Roundabout (51.2557, 9.4168):
  - Hotel Scirocco (1F dining bay with 4 bevelled portholes, 4 angled royal-blue steel portal
    frames, 6 warm-wood dining windows with transoms, smooth 850-tri Red VW Scirocco II coupe
    on 1F roof, 4F putty-stucco hotel with SCIROCCO + vertical HOTEL signs, cantilevered
    royal-blue top penthouse, clinker brick front wall + ornate wrought-iron fence + 4 gabled
    stone lantern posts + SCIROCCO banner + stepped granite stairs + handrails + granite
    boulder + chalkboard + octagonal dark-wood garden pavilion + organic multi-layer hedges!)
  - Hotel Scirocco East Wing (Lohweg 1)
  - Lohweg 1 5-Storey Cream Apartment Slab with recessed stacked balconies
  - Kirchbaunaer Str 3 (Lattemann Immobilien - orange recessed loggias + concrete parapets + shopfronts)
  - Kirchbaunaer Str 5 (Laptopklinik.com - slatted wood balconies + blue shopfront) + rear garages
  - Heinrich-Nordhoff-Str 8 (10F Brutalist Precast Concrete Tower with peach plinth, mustard &
    crimson balcony stacks + Parkdeck with teal entrance frame & colorful spiral staircase)
  - Heinrich-Nordhoff-Str 13/11/9/7 (City Doener + organic hedge, Nimet Markt + produce posters,
    Neue Apotheke + projecting red Apotheken-A!)

Strictly <= 3.45 MiB, real Poly Haven diff+nor+rough PBR maps, 0 Draco, 0 WebP, 0 SOF2,
0 Cyrillic, 0 baked 3D trees, road_hits == 0!
"""

import json
import math
import os
import sys
import numpy as np

import bpy
from mathutils import Vector

UF1_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
Z4_DIR = os.path.join(REDZONE_DIR, "z4_altenritter_ne")
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

for _p in (UF1_DIR, REDZONE_DIR, Z4_DIR, V300_DIR, SHARED_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ultra_pbr_kit as upk
import tha7_window_kit as twk
import baunatal_core_fsb_utils as fsu
import z4_builder_lib as zb
import uf1_arch_lib as ul
import redzone_curb_smooth as rcs

UP = ul.UP
SKIRT_DEPTH = ul.SKIRT_DEPTH


def _safe_wing_shrink(guard, w, min_pad=0.55):
    """Shrinks only if a wing edge actually touches live FSB asphalt, keeping original footprint intact."""
    cx, cz, L, W, yaw = float(w["cx"]), float(w["cz"]), float(w["L"]), float(w["W"]), float(w["yaw"])
    if not guard.hits_obb(cx, cz, L, W, yaw, margin_m=min_pad):
        return dict(w)
    for shrink in (0.35, 0.70, 1.10, 1.60, 2.20):
        nL = max(3.2, L - shrink)
        nW = max(3.2, W - shrink)
        if not guard.hits_obb(cx, cz, nL, nW, yaw, margin_m=0.35):
            nw = dict(w)
            nw["L"], nw["W"] = nL, nW
            return nw
    return dict(w)


def _add_regular_facade_windows(b, c, u, n, hl, hw, z_start, n_floors, fl_h,
                                M, wall_mat, frame_mat, sill_mat,
                                seed=1, bay_step=2.85, win_w=1.42, win_h=1.45,
                                skip_sides=(), mullions=0, add_rollladen=True,
                                ribbon_mode=False, skip_gf_sides=()):
    for side in ("+n", "-n", "+u", "-u"):
        if side in skip_sides:
            continue
        fc0, fu, fn, span = ul.face_frame(c, u, n, hl, hw, side)
        if span < 2.8:
            continue
        n_cols = max(1, int(round((span - 1.1) / bay_step)))
        step = (span - 1.2) / max(1, n_cols)
        ww = min(win_w, step * (0.76 if ribbon_mode else 0.62))
        for fl in range(n_floors):
            if fl == 0 and side in skip_gf_sides:
                continue
            zc = z_start + (fl + 0.54) * fl_h
            for ci in range(n_cols):
                ox = -0.5 * (span - 1.2) + (ci + 0.5) * step
                var = twk.pick_tha7_variant(seed + (13 if side in ("+u", "-u") else 0), fl, ci, ww, win_h)
                b.add_deep_window(
                    fc0 + fu * ox + UP * zc, fu, fn, ww, min(win_h, fl_h * 0.58),
                    M["WIN_THA7"], frame_mat, sill_mat, wall_mat,
                    variant=var, depth=0.18, add_sill=True,
                    add_rollladen=add_rollladen, rollladen_mat=M["ANTHRACITE"],
                    mullions=mullions,
                )


def build_uf1_buildings():
    print("\n=== Building UF-1 GLB 1/2: uf1_hotel_scirocco_corners ===")
    ul.clear_scene()

    with open(os.path.join(Z4_DIR, "z4_data.json"), "r", encoding="utf-8") as f:
        z4_data = json.load(f)

    guard = ul.AsphaltGuard()
    anc_x, anc_z, _ = ul.ANCHORS["uf1_hotel_scirocco_corners"]
    ts = fsu.FSBSurfaceSampler(ul.TILES, anc_x, anc_z, roi=(1010.0, 1200.0, -455.0, -240.0), cell_size=4.0)
    b = ul.UF1Builder()

    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats)
        mats.append(m)

    # 1. Mandatory shared DriveSim materials (exact names!)
    add("WIN_THA7",    twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.20, spec=0.68))
    add("SPANDREL",    twk.make_spandrel_material("SpandrelPanelDE", color=(0.055, 0.062, 0.072), roughness=0.50, metallic=0.12))
    add("GARAGE_DOOR", ul.make_local_img_mat("GarageDoorSteelDE", os.path.join(ul.TEX_DIR, "uf1_garage_door_steel.jpg"), roughness=0.46, metallic=0.18, spec=0.40))
    add("SIGNS",       ul.make_local_img_mat("UF1_SignsAtlas", os.path.join(ul.TEX_DIR, "uf1_signs_atlas.png"), roughness=0.38, spec=0.38))

    # 2. Full Poly Haven PBR Materials (diff + normal + roughness, shared via base_color_factor where tinted!)
    # Stucco family (shared painted_plaster_wall diff+nor+rough -> ONE set of 512px maps for stucco colors!)
    add("STUCCO_PUTTY", ul.make_pbr_mat("UF1_StuccoPutty", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                        base_color_factor=(0.86, 0.85, 0.82, 1.0), roughness=0.86, normal_strength=0.68))
    add("STUCCO_WHITE", ul.make_pbr_mat("UF1_StuccoWhite", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                        base_color_factor=(1.00, 1.00, 0.98, 1.0), roughness=0.86, normal_strength=0.58))
    add("STUCCO_DOVE",  ul.make_pbr_mat("UF1_StuccoDove", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                        base_color_factor=(0.82, 0.84, 0.86, 1.0), roughness=0.86, normal_strength=0.58))
    add("STUCCO_CREAM", ul.make_pbr_mat("UF1_StuccoCream", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                        base_color_factor=(0.84, 0.80, 0.72, 1.0), roughness=0.88, normal_strength=0.70))
    add("STUCCO_PEACH", ul.make_pbr_mat("UF1_StuccoPeach", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                        base_color_factor=(0.82, 0.69, 0.54, 1.0), roughness=0.88, normal_strength=0.68))
    add("STUCCO_ORANGE", ul.make_pbr_mat("UF1_LoggiaOrange", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
                                         base_color_factor=(0.80, 0.41, 0.19, 1.0), roughness=0.86, normal_strength=0.65))

    # Concrete & dark maritime plinth (real Poly Haven concrete_wall_006 & concrete_wall_008)
    # Cool-tinted precast concrete factor cancels warm brown cast in concrete_wall_006_diff.jpg (#79!)
    add("CONC_PANEL",   ul.make_pbr_mat("UF1_ConcretePanel", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
                                        base_color_factor=(0.92, 0.93, 0.94, 1.0), roughness=0.86, normal_strength=0.72))
    add("CONC_SEAM",    ul.make_solid_mat("UF1_ConcreteSeam", (0.44, 0.46, 0.48), roughness=0.92, spec=0.14))
    add("DARK_PLINTH",  ul.make_pbr_mat("UF1_DarkPlinth", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
                                        base_color_factor=(0.30, 0.34, 0.37, 1.0), roughness=0.84, normal_strength=0.82))
    add("BALC_GREY",    ul.make_pbr_mat("UF1_BalcConcrete", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
                                        base_color_factor=(0.76, 0.78, 0.80, 1.0), roughness=0.80, normal_strength=0.60))

    # Clinker brick (Hotel Scirocco low front wall + chimneys) + Muted Weathered Brown-Grey Brick (#80!)
    add("CLINKER_BRICK", ul.make_pbr_mat("UF1_ClinkerBrick", "red_brick_03_diff.jpg", "red_brick_03_nor.jpg", "red_brick_03_rough.jpg",
                                         base_color_factor=(0.56, 0.36, 0.31, 1.0), roughness=0.86, normal_strength=1.05, max_dim=384))
    add("MUTED_BRICK",   ul.make_pbr_mat("UF1_MutedWeatheredBrick", "red_brick_03_diff.jpg", "red_brick_03_nor.jpg", "red_brick_03_rough.jpg",
                                         base_color_factor=(0.36, 0.31, 0.29, 1.0), roughness=0.88, normal_strength=0.95, max_dim=384))
    # Roofs (Poly Haven dark charcoal-brown slate & flat gravel)
    add("ROOF_SLATE",   ul.make_pbr_mat("UF1_RoofSlate", "roof_slates_02_diff.jpg", "roof_slates_02_nor.jpg", None,
                                        base_color_factor=(0.25, 0.25, 0.27, 1.0), roughness=0.74, normal_strength=1.05))
    add("FLAT_GRAVEL",  ul.make_pbr_mat("UF1_FlatGravel", "cobblestone_05_diff.jpg", "cobblestone_05_nor.jpg", None,
                                        base_color_factor=(0.50, 0.50, 0.48, 1.0), roughness=0.92, normal_strength=0.70, max_dim=384))
    # Granite stone (wall coping caps, entry stairs, garden lantern posts, granite boulder)
    add("GRANITE_LIGHT", ul.make_pbr_mat("UF1_GraniteLight", "granite_tile_02_diff.jpg", "granite_tile_02_nor.jpg", "granite_tile_02_rough.jpg",
                                         base_color_factor=(0.82, 0.81, 0.78, 1.0), roughness=0.78, normal_strength=0.80, max_dim=384))
    add("GRANITE_DARK",  ul.make_pbr_mat("UF1_GraniteDark", "granite_tile_02_diff.jpg", "granite_tile_02_nor.jpg", "granite_tile_02_rough.jpg",
                                         base_color_factor=(0.36, 0.37, 0.38, 1.0), roughness=0.80, normal_strength=0.90, max_dim=384))
    # Wood (Hotel Scirocco 6-bay dining windows, timber garden kiosk, Laptopklinik wood balconies)
    add("TIMBER_WARM",  ul.make_pbr_mat("UF1_TimberWarm", "bark_brown_02_diff_1k.jpg", "bark_brown_02_nor_1k.jpg", None,
                                        base_color_factor=(0.68, 0.36, 0.14, 1.0), roughness=0.52, normal_strength=0.45, max_dim=384))
    add("TIMBER_DARK",  ul.make_pbr_mat("UF1_TimberDark", "bark_brown_02_diff_1k.jpg", "bark_brown_02_nor_1k.jpg", None,
                                        base_color_factor=(0.32, 0.19, 0.11, 1.0), roughness=0.70, normal_strength=0.65, max_dim=384))
    # Painted architectural steel & zinc (Poly Haven metal_plate PBR!)
    add("SCIROCCO_BLUE", ul.make_pbr_mat("UF1_SciroccoBlue", "metal_plate_diff.jpg", "metal_plate_nor.jpg", None,
                                         base_color_factor=(0.14, 0.30, 0.56, 1.0), roughness=0.38, metallic=0.35, normal_strength=0.45, max_dim=384))
    add("ZINC_METAL",    ul.make_pbr_mat("UF1_ZincMetal", "metal_plate_diff.jpg", "metal_plate_nor.jpg", None,
                                         base_color_factor=(0.72, 0.74, 0.76, 1.0), roughness=0.34, metallic=0.76, normal_strength=0.40, max_dim=384))
    add("PARKDECK_TEAL", ul.make_pbr_mat("UF1_ParkdeckTeal", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
                                         base_color_factor=(0.24, 0.28, 0.27, 1.0), roughness=0.76, normal_strength=0.68))

    # Crisp accent & car / hardware materials
    add("ANTHRACITE",   ul.make_solid_mat("UF1_Anthracite", (0.10, 0.11, 0.13), roughness=0.44, metallic=0.22, spec=0.42))
    add("WROUGHT_IRON", ul.make_solid_mat("UF1_WroughtIron", (0.07, 0.08, 0.09), roughness=0.38, metallic=0.65, spec=0.50))
    add("WHITE_FRAME",  ul.make_solid_mat("UF1_WhiteFrame", (0.90, 0.90, 0.88), roughness=0.36, spec=0.44))
    add("LANTERN_GLASS", ul.make_solid_mat("UF1_LanternFrost", (0.92, 0.88, 0.76), roughness=0.24, spec=0.60))
    add("CAR_CRIMSON",  ul.make_solid_mat("UF1_SciroccoCarCrimson", (0.58, 0.06, 0.07), roughness=0.16, metallic=0.32, spec=0.86))
    add("CAR_GLASS",    ul.make_solid_mat("UF1_CarGlass", (0.07, 0.10, 0.13), roughness=0.08, metallic=0.08, spec=0.92))
    add("CAR_TIRE",     ul.make_solid_mat("UF1_CarTireBlack", (0.06, 0.06, 0.07), roughness=0.84, spec=0.18))
    add("CAR_CHROME",   ul.make_solid_mat("UF1_CarAlloy", (0.76, 0.78, 0.80), roughness=0.22, metallic=0.88, spec=0.72))
    add("CAR_LIGHT",    ul.make_solid_mat("UF1_CarHeadlight", (0.94, 0.93, 0.86), roughness=0.14, spec=0.85))
    add("CAR_AMBER",    ul.make_solid_mat("UF1_CarAmber", (0.86, 0.44, 0.04), roughness=0.20, spec=0.76))
    add("TOWER_MUSTARD", ul.make_solid_mat("UF1_TowerMustard", (0.84, 0.68, 0.22), roughness=0.58, spec=0.28))
    add("TOWER_CRIMSON", ul.make_solid_mat("UF1_TowerCrimson", (0.74, 0.16, 0.15), roughness=0.56, spec=0.30))
    add("TOWER_BLUE",    ul.make_solid_mat("UF1_TowerBlue", (0.18, 0.40, 0.68), roughness=0.52, spec=0.32))
    add("SHOP_BLUE",     ul.make_solid_mat("UF1_ShopBlue", (0.12, 0.30, 0.62), roughness=0.42, spec=0.40))
    add("SHOP_YELLOW",   ul.make_solid_mat("UF1_ShopYellow", (0.88, 0.72, 0.14), roughness=0.46, spec=0.34))

    # Lightweight leaf-card-only hedge materials (alphaMode='MASK', ZERO opaque core boxes!)
    add("HEDGE_LEAF", upk.make_organic_hedge_foliage_mat("UF1_HedgeLeafAutumn", tint=(0.86, 0.78, 0.56)))
    add("HEDGE_LEAF_G", upk.make_organic_hedge_foliage_mat("UF1_HedgeLeafGreen", tint=(0.82, 0.90, 0.74)))

    collisions = []
    uf1_masks = []
    bldgs = [x for x in z4_data["buildings"] if x["id"] in ul.UF1_BUILDING_IDS]
    print(f"  Loaded {len(bldgs)} UF-1 hero buildings from z4_data.json.")

    def z_fn_local(lx, ly):
        wx, wz = ul.l2w_xy(ts, lx, ly)
        return ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y

    for bi, bld in enumerate(bldgs):
        bid = bld["id"]
        role = bld["role"]
        m = bld["mask"]
        uf1_masks.append({"minX": m[0], "maxX": m[1], "minZ": m[2], "maxZ": m[3]})

        for wi, w_raw in enumerate(bld["wings"]):
            w = _safe_wing_shrink(guard, w_raw, min_pad=0.45)
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = ul.wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, z_max, z_mid = ul.sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = ul.w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            seed = bi * 43 + wi * 17 + 303

            # ==================================================================
            # 1. HOTEL SCIROCCO — 1F DINING PAVILION + FRONT WALL + TERRACE + VW SCIROCCO II
            #    (1:1 match to step_103.png & step_103_shot_1_shot1.png!)
            # ==================================================================
            if role == "hotel_scirocco_bay":
                # Keep +u edge strictly clear of Lohweg driveway; extend -u by 2.25m over Scirocco's own lot
                # so the 6-bay dining wing has the exact authentic sweep from step_103.png!
                x0 = -hl - 2.25
                x1 = hl - 0.15
                y0 = -hw - 1.2  # tie cleanly into main hotel rear wall (no gap!)
                y1 = hw
                span = x1 - x0
                uc_mid = 0.5 * (x0 + x1)

                # Sample sidewalk elevation right in front of the bay
                fx_w = cx + (-math.sin(yaw)) * (hw + 2.0)
                fz_w = cz + (math.cos(yaw)) * (hw + 2.0)
                z_front = ts.surface_y(fx_w, fz_w, mode="max_ground") - ts.anc_y
                z_bot = z_min - SKIRT_DEPTH
                z_pl = z_front + 1.56
                z_win_bot = z_front + 2.66
                z_win_top = z_front + 4.86
                z_top = z_front + 5.72

                # 1a. Dark charcoal maritime stucco basement plinth + crisp off-white upper bay shell (step_97_shot_1 & step_103!)
                b.add_obox(c, u, n, x0, x1, y0, y1, z_bot, z_pl, M["DARK_PLINTH"], uv=2.8)
                b.add_obox(c, u, n, x0, x1, y0, y1, z_pl, z_top, M["STUCCO_WHITE"], uv=3.0)
                # Subtle dark plinth top trim / drip shadow molding
                b.add_obox(c, u, n, x0 - 0.03, x1 + 0.03, y0, y1 + 0.06, z_pl - 0.06, z_pl + 0.04, M["ANTHRACITE"], uv=1.5, skip_bottom=False)
                # Flat gravel roof deck behind blue chamfered cornice
                b.add_obox(c, u, n, x0 + 0.25, x1 - 0.25, y0 + 0.2, y1 - 0.55, z_top, z_top + 0.14, M["FLAT_GRAVEL"], uv=2.8)
                # Side & rear parapet coping
                b.add_obox(c, u, n, x0, x0 + 0.28, y0, y1, z_top, z_top + 0.36, M["SCIROCCO_BLUE"], uv=1.8)
                b.add_obox(c, u, n, x1 - 0.28, x1, y0, y1, z_top, z_top + 0.36, M["SCIROCCO_BLUE"], uv=1.8)

                fc0 = c + u * uc_mid + n * y1
                fu, fn = u, n

                # 1b. 4 Bevelled Circular Porthole Windows (Bullaugen) in 2 distinct pairs (exact step_103.png!)
                for frac in (-0.34, -0.20, 0.12, 0.27):
                    pc = fc0 + fu * (span * frac) + UP * (z_front + 1.06)
                    b.add_porthole_window(pc, fu, fn, 0.43, M["ANTHRACITE"], M["DARK_PLINTH"], M["WIN_THA7"], segs=24)

                # 1c. Iconic Horizontal Royal-Blue Steel Drip Ledge / Rain Hood + vertical brackets under dining windows!
                win_x0 = -span * 0.5 + 0.95
                win_x1 = span * 0.5 - 0.85
                win_span = win_x1 - win_x0
                b.add_obox(fc0, fu, fn, win_x0 - 0.18, win_x1 + 0.18, 0.0, 0.34, z_win_bot - 0.16, z_win_bot, M["SCIROCCO_BLUE"], uv=1.5, skip_bottom=False)
                # Vertical blue rainwater / structural support ribs descending below drip ledge (step_103.png!)
                for k_br in range(5):
                    bx_br = win_x0 + win_span * (k_br / 4.0)
                    b.add_obox(fc0 + fu * bx_br, fu, fn, -0.055, 0.055, 0.0, 0.14, z_pl + 0.02, z_win_bot - 0.16, M["SCIROCCO_BLUE"], uv=1.0, skip_bottom=False)

                # 1d. 4 Bold Angled Royal-Blue Steel Portal Frames + Chamfered Blue Roof Fascia + 3 Pairs (=6!) Warm-Wood Dining Windows!
                # Sloped blue steel fascia band leaning backward from z_win_top to z_top+0.28
                p_fa0 = fc0 + fu * (win_x0 - 0.12) + fn * 0.16 + UP * z_win_top
                p_fa1 = fc0 + fu * (win_x1 + 0.12) + fn * 0.16 + UP * z_win_top
                p_fa2 = fc0 + fu * (win_x1 + 0.12) - fn * 0.58 + UP * (z_top + 0.32)
                p_fa3 = fc0 + fu * (win_x0 - 0.12) - fn * 0.58 + UP * (z_top + 0.32)
                b.add_quad(p_fa0, p_fa1, p_fa2, p_fa3, [(0, 0), (win_span / 2.2, 0), (win_span / 2.2, 0.8), (0, 0.8)], M["SCIROCCO_BLUE"])
                # Solid vertical fill behind sloped fascia so no gaps show from any angle
                b.add_obox(fc0, fu, fn, win_x0 - 0.12, win_x1 + 0.12, -0.60, 0.14, z_win_top, z_top + 0.20, M["SCIROCCO_BLUE"], uv=1.8)

                n_portals = 4  # 3 double-window bays -> 6 warm-wood windows total!
                bay_w = win_span / (n_portals - 1)
                for pi in range(n_portals):
                    rx = win_x0 + pi * bay_w
                    rc_p = fc0 + fu * rx
                    # Vertical steel portal column protruding prominently (+0.36m!)
                    b.add_obox(rc_p, fu, fn, -0.11, 0.11, 0.0, 0.38, z_win_bot - 0.18, z_win_top + 0.06, M["SCIROCCO_BLUE"], uv=1.2, skip_bottom=False)
                    # Angled 45-deg roof knee beam rising backward above the sloped fascia (signature silhouette!)
                    k0 = rc_p + fn * 0.36 + UP * (z_win_top - 0.02)
                    k1 = rc_p - fn * 0.62 + UP * (z_top + 0.48)
                    for side_s in (-0.11, 0.11):
                        # Build extruded angled steel I-beam rib
                        pass
                    # 4-quad angled knee box (outward CCW)
                    a_dir = (k1 - k0).normalized()
                    a_up = fu.cross(a_dir).normalized()  # perpendicular upward-outward normal
                    hw_r, ht_r = 0.115, 0.14
                    c_bot0 = k0 - a_up * 0.06
                    c_top0 = k0 + a_up * ht_r
                    c_bot1 = k1 - a_up * 0.06
                    c_top1 = k1 + a_up * ht_r
                    # Top face of knee
                    b.add_quad(c_top0 - fu * hw_r, c_top0 + fu * hw_r, c_top1 + fu * hw_r, c_top1 - fu * hw_r, [(0,0),(0.3,0),(0.3,1.2),(0,1.2)], M["SCIROCCO_BLUE"])
                    # Left & right cheeks of knee
                    b.add_quad(c_bot1 - fu * hw_r, c_bot0 - fu * hw_r, c_top0 - fu * hw_r, c_top1 - fu * hw_r, [(0,0),(1.2,0),(1.2,0.3),(0,0.3)], M["SCIROCCO_BLUE"])
                    b.add_quad(c_bot0 + fu * hw_r, c_bot1 + fu * hw_r, c_top1 + fu * hw_r, c_top0 + fu * hw_r, [(0,0),(1.2,0),(1.2,0.3),(0,0.3)], M["SCIROCCO_BLUE"])
                    # Horizontal continuation of portal rib back across the flat roof!
                    b.add_obox(rc_p, fu, fn, -0.11, 0.11, -3.6, -0.52, z_top + 0.12, z_top + 0.46, M["SCIROCCO_BLUE"], uv=1.5)

                    # Build 2 warm varnished wood dining windows inside each bay (with horizontal transoms!)
                    if pi < n_portals - 1:
                        inner_w = bay_w - 0.34
                        sub_w = (inner_w - 0.12) * 0.5
                        for sub_i in (0, 1):
                            wx_b = rx + 0.17 + sub_w * (0.5 + sub_i) + sub_i * 0.12
                            b.add_deep_window(
                                fc0 + fu * wx_b + UP * (0.5 * (z_win_bot + z_win_top)),
                                fu, fn, sub_w, (z_win_top - z_win_bot) - 0.12,
                                M["WIN_THA7"], M["TIMBER_WARM"], M["TIMBER_WARM"], M["TIMBER_WARM"],
                                variant="win_2pane_warm" if ((pi + sub_i) % 2 == 0) else "win_3pane_mirror",
                                depth=0.18, add_sill=True, add_rollladen=False, mullions=0, transom=True,
                            )

                # Small recessed dark-framed vertical strip window on left stucco end pier (step_103.png)
                b.add_deep_window(
                    fc0 + fu * (-span * 0.5 + 0.48) + UP * (z_win_bot + 1.05),
                    fu, fn, 0.55, 1.85,
                    M["WIN_THA7"], M["ANTHRACITE"], M["ZINC_METAL"], M["STUCCO_PUTTY"],
                    variant="win_2pane_blinds", depth=0.14, add_sill=True, add_rollladen=False, mullions=0,
                )

                # NNE / Lohweg-facing return facade (-u face at x = x0, prominently visible in step_97_shot_1 #74!):
                # Royal-blue sloped upper fascia, royal-blue drip ledge + vertical steel portal ribs + 4 warm-wood dining windows!
                y_mid_b = 0.5 * (y0 + y1)
                span_y = (y1 - y0)
                fc_nne = c + u * x0 + n * y_mid_b
                fu_nne, fn_nne = n, -u
                ny_w0, ny_w1 = -span_y * 0.42, span_y * 0.44
                b.add_obox(fc_nne, fu_nne, fn_nne, ny_w0 - 0.15, ny_w1 + 0.15, 0.0, 0.28, z_win_bot - 0.16, z_win_bot, M["SCIROCCO_BLUE"], uv=1.5, skip_bottom=False)
                b.add_obox(fc_nne, fu_nne, fn_nne, -span_y * 0.50, span_y * 0.50, -0.35, 0.16, z_win_top, z_top + 0.34, M["SCIROCCO_BLUE"], uv=1.8, skip_bottom=False)
                n_ribs_n = 3
                bw_n = (ny_w1 - ny_w0) / (n_ribs_n - 1)
                for pri in range(n_ribs_n):
                    ry_n = ny_w0 + pri * bw_n
                    b.add_obox(fc_nne + fu_nne * ry_n, fu_nne, fn_nne, -0.10, 0.10, 0.0, 0.30, z_pl + 0.04, z_top + 0.36, M["SCIROCCO_BLUE"], uv=1.2, skip_bottom=False)
                    if pri < n_ribs_n - 1:
                        sw_n = (bw_n - 0.36) * 0.5
                        for sub_n in (0, 1):
                            wy_b = ry_n + 0.16 + sw_n * (0.5 + sub_n) + sub_n * 0.08
                            b.add_deep_window(
                                fc_nne + fu_nne * wy_b + UP * (0.5 * (z_win_bot + z_win_top)),
                                fu_nne, fn_nne, sw_n, (z_win_top - z_win_bot) - 0.14,
                                M["WIN_THA7"], M["TIMBER_WARM"], M["TIMBER_WARM"], M["STUCCO_PUTTY"],
                                variant="win_2pane_warm", depth=0.16, add_sill=True, add_rollladen=False, mullions=0, transom=True,
                            )

                # 1e. ICONIC 3D RED VW SCIROCCO II COUPE ON THE 1F FLAT ROOF! (exact step_103.png!)
                # Placed right-of-center above bay 2, facing forward-left toward the roundabout camera!
                car_local_pos = fc0 + fu * (span * 0.14) - fn * 1.95 + UP * (z_top + 0.24)
                # Compute yaw so car +X nose points along fn rotated slightly toward -fu (looking toward roundabout!)
                nose_vec = (fn * 0.94 - fu * 0.34).normalized()
                car_yaw = math.atan2(nose_vec.y, nose_vec.x)
                b.add_scirocco_roof_car(
                    (car_local_pos.x, car_local_pos.y, car_local_pos.z),
                    car_yaw, scale=1.12,
                    body_mat=M["CAR_CRIMSON"], glass_mat=M["CAR_GLASS"],
                    tire_mat=M["CAR_TIRE"], chrome_mat=M["CAR_CHROME"],
                    light_mat=M["CAR_LIGHT"], amber_mat=M["CAR_AMBER"],
                    mount_mat=M["ANTHRACITE"],
                )

                # 1f. FRONT COURTYARD: CLINKER BRICK PIER WALL + ORNATE WROUGHT-IRON FENCE + 4 GABLED LANTERNS + SCIROCCO BANNER!
                wall_off = 2.20
                w_fc_x, w_fc_z = ul.l2w_xy(ts, (fc0 + fn * wall_off).x, (fc0 + fn * wall_off).y)
                if not guard.hits_obb(w_fc_x, w_fc_z, span * 0.96, 0.65, yaw, margin_m=0.45):
                    fl_c = fc0 + fn * wall_off
                    z_wl = z_fn_local(fl_c.x, fl_c.y)
                    # Continuous low clinker brick wall (z_wl - 0.35 -> z_wl + 0.72) + pale granite coping stone!
                    b.add_obox(fl_c, fu, fn, -span * 0.49, span * 0.50, -0.15, 0.15, z_wl - 0.35, z_wl + 0.72, M["CLINKER_BRICK"], uv=1.6)
                    b.add_obox(fl_c, fu, fn, -span * 0.50, span * 0.51, -0.18, 0.18, z_wl + 0.72, z_wl + 0.78, M["GRANITE_LIGHT"], uv=1.4, skip_bottom=False)

                    # 5 Square Clinker-Brick Piers with protruding bevelled stone caps
                    pier_xs = [-span * 0.48 + k * (span * 0.96 / 4.0) for k in range(5)]
                    for px in pier_xs:
                        pc_p = fl_c + fu * px
                        b.add_obox(pc_p, fu, fn, -0.21, 0.21, -0.21, 0.21, z_wl - 0.35, z_wl + 1.06, M["CLINKER_BRICK"], uv=1.3)
                        b.add_obox(pc_p, fu, fn, -0.25, 0.25, -0.25, 0.25, z_wl + 1.06, z_wl + 1.13, M["GRANITE_LIGHT"], uv=1.0, skip_bottom=False)

                    # 4 Bays between piers: ornate wrought-iron fence panels in bays 0, 1, 3; crisp SCIROCCO banner spanning bay 2!
                    for bi_p in range(4):
                        p_mid = 0.5 * (pier_xs[bi_p] + pier_xs[bi_p + 1])
                        p_span = (pier_xs[bi_p + 1] - pier_xs[bi_p]) - 0.42
                        b.add_wrought_iron_panel(fl_c + fu * p_mid, fu, fn, p_span, z_wl + 0.78, z_wl + 1.28, M["WROUGHT_IRON"])
                        if bi_p == 2:
                            # Iconic full-color SCIROCCO vinyl banner strapped right across brick wall bay 2 (step_103.png!)
                            b.add_sign_plate(
                                fl_c + fu * p_mid + fn * 0.16 + UP * (z_wl + 0.58),
                                fu, fn, p_span + 0.36, 1.04,
                                "scirocco_banner", M["SIGNS"], back_mat=M["ANTHRACITE"], depth=0.04,
                            )

                    # 4 Miniature Gabled Stone Garden Lantern Posts standing behind the brick wall (step_103.png!)
                    lantern_fracs = (-0.42, -0.14, 0.24, 0.46)
                    for lf in lantern_fracs:
                        lp = fc0 + fu * (span * lf) + fn * 1.38
                        zl_p = z_fn_local(lp.x, lp.y)
                        b.add_garden_lantern_post(lp + UP * zl_p, fu, fn, M["GRANITE_LIGHT"], M["ROOF_SLATE"], M["LANTERN_GLASS"], height=1.34)

                # 1g. LEFT GARDEN ENTRY TERRACE: 6 GRANITE STEPS + HANDRAILS + BOULDER + CHALKBOARD + OCTAGONAL PAVILION + ORGANIC HEDGES!
                # Terrace lies directly left (-fu) of the 1F dining bay, in front of the exposed left wing of z4_b129!
                stair_c = fc0 + fu * (-span * 0.5 - 1.55) + fn * 1.40
                ws_x, ws_z = ul.l2w_xy(ts, stair_c.x, stair_c.y)
                if not guard.hits_obb(ws_x, ws_z, 3.6, 3.2, yaw, margin_m=0.5):
                    z_st0 = z_fn_local(stair_c.x, stair_c.y)
                    n_steps = 6
                    step_rise = 0.145
                    step_run = 0.34
                    st_w = 2.55
                    for si in range(n_steps):
                        s_pos = stair_c - fn * (si * step_run)
                        b.add_obox(s_pos, fu, fn, -st_w * 0.5, st_w * 0.5, -step_run * 0.55, step_run * 0.55,
                                   z_st0 - 0.35, z_st0 + (si + 1) * step_rise, M["GRANITE_DARK"], uv=1.4)
                    # Flanking dark wrought-iron stepped handrails on both sides of the granite stairs
                    for side_h in (-st_w * 0.5 - 0.06, st_w * 0.5 + 0.06):
                        p_bot_h = stair_c + fu * side_h + fn * 0.20 + UP * (z_st0 + 0.92)
                        p_top_h = stair_c + fu * side_h - fn * (n_steps * step_run) + UP * (z_st0 + n_steps * step_rise + 0.92)
                        b.add_cyl(p_bot_h, p_top_h, 0.024, 0.024, 6, M["WROUGHT_IRON"])
                        b.add_cyl(p_bot_h - UP * 0.35, p_top_h - UP * 0.35, 0.016, 0.016, 5, M["WROUGHT_IRON"])
                        for pi_h in range(4):
                            t_h = pi_h / 3.0
                            hp = p_bot_h.lerp(p_top_h, t_h)
                            b.add_cyl(hp - UP * 1.05, hp, 0.020, 0.020, 6, M["WROUGHT_IRON"])

                    # Natural granite boulder (Findling) right beside the stairs (step_103.png!)
                    bould_p = stair_c + fu * (st_w * 0.5 + 0.52) + fn * 0.55
                    b.add_granite_boulder(bould_p + UP * z_fn_local(bould_p.x, bould_p.y), 0.55, 0.44, 0.62, M["GRANITE_DARK"], seed=103)

                    # Dark chalkboard menu A-frame right at bottom-right of stairs (step_103.png!)
                    cb_p = stair_c + fu * (st_w * 0.5 + 0.28) - fn * 0.15
                    z_cb = z_fn_local(cb_p.x, cb_p.y)
                    b.add_sign_plate(cb_p + UP * (z_cb + 0.72), fu, fn, 0.62, 1.05, "scirocco_chalkboard", M["SIGNS"], back_mat=M["TIMBER_DARK"], depth=0.06)
                    for leg_s in (-0.28, 0.28):
                        b.add_cyl(cb_p + fu * leg_s + UP * (z_cb - 0.05), cb_p + fu * leg_s + UP * (z_cb + 1.25), 0.022, 0.022, 5, M["TIMBER_DARK"])

                    # Octagonal dark-timber garden kiosk pavilion on the upper terrace (step_103.png!)
                    pav_p = stair_c - fu * 2.85 - fn * 3.15
                    wp_x, wp_z = ul.l2w_xy(ts, pav_p.x, pav_p.y)
                    if not guard.hits_point(wp_x, wp_z, margin_m=2.0):
                        z_pav = z_fn_local(pav_p.x, pav_p.y)
                        b.add_octagonal_garden_pavilion(pav_p + UP * z_pav, radius=1.55, h_wall=2.25, h_roof=1.25,
                                                        wall_mat=M["TIMBER_DARK"], roof_mat=M["ROOF_SLATE"], trim_mat=M["ANTHRACITE"])

                    # Clipped multi-layer organic autumn/olive hedges framing the left garden terrace (step_103.png!)
                    h_p0 = stair_c - fu * (st_w * 0.5 + 0.30) + fn * 0.35
                    h_p1 = stair_c - fu * (st_w * 0.5 + 5.80) + fn * 0.15
                    h_p2 = h_p1 - fu * 3.40 - fn * 2.40
                    for seg_i, (qa, qb) in enumerate([(h_p0, h_p1), (h_p1, h_p2)]):
                        wa_x, wa_z = ul.l2w_xy(ts, qa.x, qa.y)
                        wb_x, wb_z = ul.l2w_xy(ts, qb.x, qb.y)
                        if not guard.hits_point(wa_x, wa_z, margin_m=0.8) and not guard.hits_point(wb_x, wb_z, margin_m=0.8):
                            # Low leaf-card-only clipped hedgerow (<=3 layers, zero opaque box core, minimal overdraw)
                            def _terr_road(lx_q, ly_q):
                                qxw, qzw = ul.l2w_xy(ts, lx_q, ly_q)
                                return guard.hits_point(qxw, qzw, margin_m=0.35)
                            ul.add_low_leaf_hedge(
                                b.bm, b.uv, (qa.x, qa.y), (qb.x, qb.y), z_fn_local,
                                width=0.84, height=1.10, leaf_mat_idx=M["HEDGE_LEAF"],
                                seed=1030 + seg_i, layers=3, card_size=0.88, is_road_fn=_terr_road,
                            )
                    # 3 tiny garden lantern bollards along the left terrace hedge (step_103.png!)
                    for ti in (0.18, 0.52, 0.85):
                        lp_h = h_p0.lerp(h_p1, ti) - fn * 0.55
                        b.add_garden_lantern_post(lp_h + UP * z_fn_local(lp_h.x, lp_h.y), fu, fn, M["GRANITE_LIGHT"], M["ROOF_SLATE"], M["LANTERN_GLASS"], height=1.18)

                z_base, h_use = z_front, 7.6

            # ==================================================================
            # 2. HOTEL SCIROCCO — 4F PUTTY STUCCO HOTEL + CANTILEVERED ROYAL-BLUE PENTHOUSE!
            # ==================================================================
            elif role == "hotel_scirocco_main":
                h_main = 13.85
                h_body = h_main - 2.65
                z_bot = z_min - SKIRT_DEPTH

                # Main 4F crisp light warm-white stucco body (matches bright white walls in step_97_shot_1 #74 & step_103!)
                b.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + h_body, M["STUCCO_WHITE"], uv=3.2)
                # Subtle dark plinth base along ground level
                b.add_obox(c, u, n, -hl - 0.03, hl + 0.03, -hw - 0.03, hw + 0.03, z_bot, z_mid + 0.55, M["DARK_PLINTH"], uv=2.5)

                rb_side = ul.pick_road_side(u, n, cx, cz, ul.RB_CX, ul.RB_CZ)
                fc0, fu, fn, span = ul.face_frame(c, u, n, hl, hw, rb_side)

                # Recessed 5th-floor shadowed penthouse core spanning full width (no narrow T-tower in Shot 0 #74!)
                b.add_obox(c, u, n, -hl * 0.98, hl * 0.98, -hw * 0.94, hw * 0.76, z_mid + h_body, z_mid + h_main - 0.65, M["STUCCO_WHITE"], uv=3.0,
                           face_mats={rb_side: M["DARK_PLINTH"]})
                # Penthouse front glazing band inside recessed gallery
                p_fc = fc0 - fn * (hw * 0.26)
                for pi in range(6):
                    ox = -span * 0.42 + pi * (span * 0.84 / 5.0)
                    b.add_deep_window(
                        p_fc + fu * ox + UP * (z_mid + h_body + 1.35), fu, fn,
                        2.15, 1.95, M["WIN_THA7"], M["ANTHRACITE"], M["ZINC_METAL"], M["DARK_PLINTH"],
                        variant="win_2pane_blinds" if (pi % 2 == 0) else "win_3pane_mirror",
                        depth=0.10, add_sill=False, add_rollladen=False, mullions=1,
                    )

                # Full-width cream/putty terrace balustrade parapet + slim dark steel top rail!
                b.add_obox(fc0, fu, fn, -span * 0.50, span * 0.50, -0.14, 0.08, z_mid + h_body, z_mid + h_body + 0.95, M["STUCCO_WHITE"], uv=2.4)
                b.add_obox(fc0, fu, fn, -span * 0.50, span * 0.50, -0.04, 0.08, z_mid + h_body + 1.08, z_mid + h_body + 1.14, M["WROUGHT_IRON"], uv=1.0, skip_bottom=False)
                # 6 slim structural columns rising from parapet to cantilevered blue roof
                for pi in range(6):
                    px = -span * 0.47 + pi * (span * 0.94 / 5.0)
                    b.add_obox(fc0 + fu * px, fu, fn, -0.09, 0.09, -0.10, 0.08, z_mid + h_body + 0.94, z_mid + h_main - 0.62, M["ANTHRACITE"], uv=1.0)

                # BOLD CANTILEVERED ROYAL-BLUE TOP PENTHOUSE ROOF SLAB (step_103.png & step_97_shot_1!)
                # Keep +u edge tight; bold cantilever on +n (front!), -u (left!), and +u/NNE eave!
                b.add_obox(c, u, n, -hl - 0.72, hl + 0.28, -hw - 0.55, hw + 1.15,
                           z_mid + h_main - 0.65, z_mid + h_main + 0.28, M["SCIROCCO_BLUE"], uv=2.2,
                           skip_bottom=False, face_mats={"-z": M["ANTHRACITE"], "+z": M["FLAT_GRAVEL"]})
                # Low discrete roof vent (no oversized shiny box sticking up in Shot 0 #74!)
                b.add_obox(c, u, n, -hl * 0.16, hl * 0.16, -hw * 0.22, hw * 0.12,
                           z_mid + h_main + 0.28, z_mid + h_main + 0.52, M["FLAT_GRAVEL"], uv=2.0)

                # Iconic SCIROCCO fascia sign + crest directly under penthouse parapet (left-center, step_103.png!)
                b.add_sign_plate(
                    fc0 - fu * (span * 0.24) + UP * (z_mid + h_body + 0.44), fu, fn,
                    min(7.2, span * 0.36), 0.96, "scirocco_fascia", M["SIGNS"],
                    back_mat=M["STUCCO_WHITE"], depth=0.14,
                )
                # Vertical H O T E L sign plaque on left corner (step_103.png!)
                b.add_sign_plate(
                    fc0 - fu * (span * 0.465) + UP * (z_mid + h_body - 2.45), fu, fn,
                    0.96, 4.35, "hotel_vert", M["SIGNS"],
                    back_mat=M["SCIROCCO_BLUE"], depth=0.14,
                )
                # Traditional projecting red-and-gold Ausleger hanging sign on left entrance wall!
                aus_c = fc0 - fu * (span * 0.34) + fn * 0.85 + UP * (z_mid + 3.65)
                b.add_obox(fc0 - fu * (span * 0.34) + UP * (z_mid + 4.18), fu, fn, -0.04, 0.04, 0.0, 1.35, -0.04, 0.04, M["WROUGHT_IRON"], uv=1.0, skip_bottom=False)
                b.add_sign_plate(aus_c, fn, -fu, 0.78, 1.02, "scirocco_ausleger", M["SIGNS"], back_mat=M["ANTHRACITE"], depth=0.06)

                # Deep recessed 6-column x 3-row upper hotel windows above 1F plinth!
                _add_regular_facade_windows(
                    b, c, u, n, hl, hw, z_mid + 0.75, 3, (h_body - 0.95) / 3.0,
                    M, M["STUCCO_WHITE"], M["ANTHRACITE"], M["ZINC_METAL"],
                    seed=seed, bay_step=3.15, win_w=1.36, win_h=1.38, mullions=0, add_rollladen=True,
                )
                # Corner zinc downspouts on main hotel block
                for sx in (-hl + 0.25, hl - 0.25):
                    dp = c + u * sx + n * (hw + 0.08)
                    b.add_cyl(dp + UP * z_mid, dp + UP * (z_mid + h_body), 0.055, 0.055, 6, M["ZINC_METAL"])
                z_base, h_use = z_mid, h_main + 0.4

            # ==================================================================
            # 3. HOTEL SCIROCCO EAST / LOHWEG NORTH WING (Lohweg 1 — visible center-left in step_97_shot_1 #74!)
            # ==================================================================
            elif role == "hotel_scirocco_east":
                h_ew = 10.6 if wi == 0 else 10.2
                z_bot = z_min - SKIRT_DEPTH
                b.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + 0.60, M["DARK_PLINTH"], uv=2.8)
                b.add_obox(c, u, n, -hl, hl, -hw, hw, z_mid + 0.60, z_mid + h_ew, M["STUCCO_WHITE"], uv=3.2)
                # Slim royal-blue ground-floor pilasters & thin blue lintel framing white garage doors along Lohweg (exact step_97_shot_1 #74!)
                if wi == 0:
                    loh_side = ul.pick_road_side(u, n, cx, cz, 1125.0, -370.0)
                    fcl, ful, fnl, spl = ul.face_frame(c, u, n, hl, hw, loh_side)
                    b.add_obox(fcl, ful, fnl, -spl * 0.36, spl * 0.36, 0.0, 0.14, z_mid + 2.82, z_mid + 3.02, M["SCIROCCO_BLUE"], uv=1.6, skip_bottom=False)
                    for gi_l in range(3):
                        gx_l = -spl * 0.26 + gi_l * 2.95
                        for side_pil in (-1.22, 1.22):
                            b.add_obox(fcl + ful * (gx_l + side_pil), ful, fnl, -0.13, 0.13, 0.0, 0.14, z_mid, z_mid + 2.84, M["SCIROCCO_BLUE"], uv=1.2)
                        b.add_uv_plate(fcl + ful * gx_l + fnl * 0.08 + UP * (z_mid + 1.38), ful, fnl, 2.15, 2.40, (0.0, 0.0, 1.0, 1.0), M["GARAGE_DOOR"])
                _add_regular_facade_windows(
                    b, c, u, n, hl, hw, z_mid + 3.35, 2, (h_ew - 3.55) / 2.0,
                    M, M["STUCCO_WHITE"], M["ANTHRACITE"], M["ZINC_METAL"],
                    seed=seed, bay_step=3.25, win_w=1.38, win_h=1.36, mullions=0,
                )
                # Low-pitched overhanging dark-slate roof with royal-blue eave fascia (exact step_97_shot_1 roofline!)
                b.add_pitched_roof_crafted(
                    c, u, n, hl, hw, z_mid + h_ew, z_mid + h_ew + 2.35, z_mid,
                    M["ROOF_SLATE"], M["STUCCO_WHITE"], M["ANTHRACITE"], M["ZINC_METAL"], M["CLINKER_BRICK"],
                    ov_eave=0.46, ov_gable=0.32, add_gutters=True, add_chimney=False, seed=seed,
                )
                z_base, h_use = z_mid, h_ew + 2.5

            # ==================================================================
            # 4. LOHWEG 1 — 5-STOREY CREAM APARTMENT SLAB WITH STACKED BALCONIES
            #    (Visible right behind tree on left of Hotel Scirocco in step_103.png!)
            # ==================================================================
            elif bid == "z4_b102":
                h_5f = 16.4
                z_bot = z_min - SKIRT_DEPTH
                b.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + 0.65, M["DARK_PLINTH"], uv=2.8)
                b.add_obox(c, u, n, -hl, hl, -hw, hw, z_mid + 0.65, z_mid + h_5f, M["STUCCO_CREAM"], uv=3.2)
                # Flat roof + anthracite metal fascia parapet (exact step_103.png — NOT a gable roof!)
                b.add_obox(c, u, n, -hl - 0.18, hl + 0.18, -hw - 0.18, hw + 0.18,
                           z_mid + h_5f - 0.15, z_mid + h_5f + 0.42, M["ANTHRACITE"], uv=2.0,
                           skip_bottom=False, face_mats={"+z": M["FLAT_GRAVEL"]})
                # Stacked recessed balconies on the SW/W end facing Hotel Scirocco (exact step_103.png!)
                sw_side = ul.pick_road_side(u, n, cx, cz, ul.RB_CX, ul.RB_CZ)
                fc0, fu, fn, span = ul.face_frame(c, u, n, hl, hw, sw_side)
                n_fl = 5
                fl_h = (h_5f - 0.8) / n_fl
                for fl in range(1, n_fl):
                    zf = z_mid + 0.65 + fl * fl_h
                    b.add_balcony_unit(
                        fc0 + UP * zf, fu, fn, min(span * 0.72, 6.4), 1.15, fl_h - 0.08,
                        M["STUCCO_CREAM"], M["STUCCO_PUTTY"], M["DARK_PLINTH"], M["WIN_THA7"], M["TIMBER_DARK"],
                        style="solid_parapet", rail_mat=M["ANTHRACITE"],
                    )
                _add_regular_facade_windows(
                    b, c, u, n, hl, hw, z_mid + 0.70, n_fl, fl_h,
                    M, M["STUCCO_CREAM"], M["WHITE_FRAME"], M["ZINC_METAL"],
                    seed=seed, bay_step=3.1, win_w=1.45, win_h=1.40, skip_sides=(sw_side,),
                )
                z_base, h_use = z_mid, h_5f + 0.5

            # ==================================================================
            # 5. KIRCHBAUNAER STR. 3 (LATTEMANN IMMOBILIEN) & STR. 5 (LAPTOPKLINIK)
            #    (Exact step_103_shot_1_shot1.png & step_109.png!)
            # ==================================================================
            elif role == "kirchbaunaer_orange_row":
                is_lattemann = (bid == "z4_b097")
                h_eave = max(10.2, min(11.4, float(w["h_eave"])))
                h_ridge = h_eave + 3.65
                z_bot = z_min - SKIRT_DEPTH
                z_gf = z_mid + 3.45

                # Ground floor: dark slate-grey textured base cladding (exact step_103_shot_1!)
                b.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_gf, M["DARK_PLINTH"], uv=2.8)
                # Upper 2F + 3F: warm light grey-white Poly Haven stucco
                b.add_obox(c, u, n, -hl, hl, -hw, hw, z_gf, z_mid + h_eave, M["STUCCO_WHITE"], uv=3.2)

                road_side = ul.pick_road_side(u, n, cx, cz, 1052.0, -292.0)
                fc0, fu, fn, span = ul.face_frame(c, u, n, hl, hw, road_side)

                # Ground-floor commercial shopfronts (Lattemann Immobilien on #3, Laptopklinik on #5)
                b.add_shopfront_row(
                    fc0, fu, fn, span, z_mid, 3.40,
                    M["DARK_PLINTH"], M["ANTHRACITE"], M["WIN_THA7"],
                    "lattemann_shop" if is_lattemann else "laptopklinik_shop",
                    M["SIGNS"], M["ANTHRACITE"] if is_lattemann else M["SHOP_BLUE"],
                )

                # 2F & 3F Recessed Loggia Balconies!
                # #3 Lattemann: warm terracotta-orange recessed loggia walls + smooth concrete-grey solid parapets!
                # #5 Laptopklinik: dark warm wood slatted balcony boxes!
                fl_h = (h_eave - 3.55) / 2.0
                n_balc = 2 if is_lattemann else 3
                b_step = span / n_balc
                for bi_k in range(n_balc):
                    bx = -span * 0.5 + (bi_k + 0.34) * b_step
                    for fl in range(2):
                        zf = z_gf + 0.08 + fl * fl_h
                        if is_lattemann:
                            b.add_balcony_unit(
                                fc0 + fu * bx + UP * zf, fu, fn, min(4.3, b_step * 0.44), 1.05, fl_h - 0.08,
                                M["BALC_GREY"], M["BALC_GREY"], M["STUCCO_ORANGE"], M["WIN_THA7"], M["WHITE_FRAME"],
                                style="solid_parapet", rail_mat=M["ZINC_METAL"],
                            )
                        else:
                            b.add_balcony_unit(
                                fc0 + fu * bx + UP * zf, fu, fn, min(3.8, b_step * 0.40), 1.00, fl_h - 0.08,
                                M["BALC_GREY"], M["TIMBER_DARK"], M["STUCCO_WHITE"], M["WIN_THA7"], M["WHITE_FRAME"],
                                style="wood_slats", rail_mat=M["ANTHRACITE"],
                            )
                    # Adjacent pair of residential windows next to each balcony column!
                    wx_k = -span * 0.5 + (bi_k + 0.78) * b_step
                    for fl in range(2):
                        zc = z_gf + (fl + 0.54) * fl_h
                        b.add_deep_window(
                            fc0 + fu * wx_k + UP * zc, fu, fn, 1.55, 1.48,
                            M["WIN_THA7"], M["WHITE_FRAME"], M["ZINC_METAL"], M["STUCCO_WHITE"],
                            variant=twk.pick_tha7_variant(seed + bi_k, fl, 1, 1.55, 1.48),
                            depth=0.18, add_sill=True, add_rollladen=True, rollladen_mat=M["ANTHRACITE"], mullions=0,
                        )

                # Side gable & rear windows (including the exact north gable visible on far right of step_103.png!)
                _add_regular_facade_windows(
                    b, c, u, n, hl, hw, z_gf + 0.1, 2, fl_h,
                    M, M["STUCCO_WHITE"], M["WHITE_FRAME"], M["ZINC_METAL"],
                    seed=seed + 5, bay_step=3.6, win_w=1.32, win_h=1.35, skip_sides=(road_side,),
                )
                # Paired small attic windows on the north gable end (-u of b097, visible in step_103.png far right!)
                for gx_s in (-1.35, 1.35):
                    g_pos = c - u * hl + n * gx_s + UP * (z_mid + h_eave + 1.35)
                    b.add_deep_window(g_pos, n, -u, 0.92, 1.05, M["WIN_THA7"], M["WHITE_FRAME"], M["ZINC_METAL"], M["STUCCO_WHITE"],
                                      variant="win_2pane", depth=0.14, add_sill=True, add_rollladen=False, mullions=0)

                # Crafted overhanging dark-slate gable roof + gutters + downspouts + brick chimneys!
                b.add_pitched_roof_crafted(
                    c, u, n, hl, hw, z_mid + h_eave, z_mid + h_ridge, z_mid,
                    M["ROOF_SLATE"], M["STUCCO_WHITE"], M["ANTHRACITE"], M["ZINC_METAL"], M["CLINKER_BRICK"],
                    ov_eave=0.52, ov_gable=0.38, add_gutters=True, add_chimney=True, seed=seed,
                )
                z_base, h_use = z_mid, h_ridge + 0.5

            # ==================================================================
            # 6. 11-STOREY STAGGERED PRECAST CONCRETE TOWER (Heinrich-Nordhoff-Str 8, #79 & #119 HERO!)
            #    Rebuilt 1:1 from raw .fsb 3-block staggered footprint + step_103_shot_2/3 + step_97_shot_2!
            # ==================================================================
            elif role == "tower_10f_nordhoff8":
                if wi > 0:
                    continue
                tw_cx, tw_cz = 1045.0, -378.0
                tw_yaw = math.radians(11.4)
                u_t, n_t = ul.wing_basis(tw_yaw)
                lx_t, ly_t = ul.w2l_xy(ts, tw_cx, tw_cz)
                ct = Vector((lx_t, ly_t, 0.0))
                z_t0 = ts.surface_y(tw_cx, tw_cz, mode="max_ground") - ts.anc_y
                z_bot = z_t0 - SKIRT_DEPTH
                z_pl = z_t0 + 3.30
                n_fl_t = 10  # 1F ground plinth + 10 upper apartment stories = 11 stories total (~33.6m, exact step_103_shot_2 roofline!)
                fh_t = 3.03
                z_top_ab = z_pl + n_fl_t * fh_t
                z_top_c  = z_pl + n_fl_t * fh_t - 0.35

                # Exact photogrammetric .fsb 3-block staggered footprint (keeps z4_tree_tower11f_1 cleanly on the #83 lawn!):
                # Block A (West Block): x_u in [-15.05..-4.55], y_n in [-3.80..+7.55]
                # Block B (Center-East Front Hero Block): x_u in [-4.60..+16.15], y_n in [-1.65..+10.55]
                # Block C (North Stepped Rear Block): x_u in [-2.20..+10.15], y_n in [-15.10..-1.60]
                blocks_11f = [
                    ("A", -15.05, -4.55,  -3.80,  7.55, z_top_ab),
                    ("B",  -4.60, 16.15,  -1.65, 10.55, z_top_ab),
                    ("C",  -2.20, 10.15, -15.10, -1.60, z_top_c),
                ]
                for btag, bx0, bx1, by0, by1, bz_top in blocks_11f:
                    # Warm peach-ochre 1-story ground plinth
                    b.add_obox(ct, u_t, n_t, bx0, bx1, by0, by1, z_bot, z_pl, M["STUCCO_PEACH"], uv=3.0)
                    # Weathered light-grey precast concrete upper panel shaft
                    b.add_obox(ct, u_t, n_t, bx0, bx1, by0, by1, z_pl, bz_top, M["CONC_PANEL"], uv=3.6)
                    # Crisp low flat concrete roof parapet + galvanized zinc coping (no bulky pyramid!)
                    b.add_obox(ct, u_t, n_t, bx0 - 0.08, bx1 + 0.08, by0 - 0.08, by1 + 0.08,
                               bz_top - 0.12, bz_top + 0.44, M["CONC_PANEL"], uv=2.8,
                               skip_bottom=False, face_mats={"+z": M["FLAT_GRAVEL"]})
                    b.add_obox(ct, u_t, n_t, bx0 - 0.11, bx1 + 0.11, by0 - 0.11, by1 + 0.11,
                               bz_top + 0.44, bz_top + 0.52, M["ZINC_METAL"], uv=1.5, skip_bottom=False)

                # Slightly projecting 1-story ground-floor podium wall on right half of Block B (+n) with grey concrete cap (exact step_103_shot_2!)
                b.add_obox(ct, u_t, n_t, 6.80, 16.18, 10.52, 11.18, z_bot, z_pl - 0.35, M["STUCCO_PEACH"], uv=2.6)
                b.add_obox(ct, u_t, n_t, 6.76, 16.22, 10.50, 11.24, z_pl - 0.35, z_pl - 0.18, M["CONC_PANEL"], uv=1.8, skip_bottom=False)

                # Recessed elevator bulkhead far back on Block C/B junction
                b.add_obox(ct, u_t, n_t, 2.5, 8.8, -13.5, -5.8, z_top_c, z_top_ab + 1.15, M["CONC_PANEL"], uv=2.8)

                # Recessed ground-floor entrance doorway in the ochre-tan plinth on ESE/NE base
                b.add_obox(ct, u_t, n_t, 16.08, 16.25, -1.25, 0.65, z_t0, z_t0 + 2.45, M["ANTHRACITE"], uv=1.2)
                b.add_obox(ct, u_t, n_t, 16.10, 16.52, -1.40, 0.80, z_t0 + 2.45, z_t0 + 2.60, M["CONC_PANEL"], uv=1.2, skip_bottom=False)

                # Hairline subtle precast concrete panel joint grid seams on Block B/C's windowless ESE (+u) shear walls
                # AND Block B's SSW (+n at y=10.55) street facade (exact precast panel look in step_103_shot_2!)
                for fl in range(1, n_fl_t):
                    zj = z_pl + fl * fh_t
                    b.add_obox(ct, u_t, n_t, 16.145, 16.168, -1.62, 10.52, zj - 0.015, zj + 0.015, M["CONC_SEAM"], uv=1.0, skip_bottom=False)
                    b.add_obox(ct, u_t, n_t, 10.145, 10.168, -15.05, -1.62, zj - 0.015, zj + 0.015, M["CONC_SEAM"], uv=1.0, skip_bottom=False)
                    b.add_obox(ct, u_t, n_t, -4.55, 16.12, 10.545, 10.568, zj - 0.015, zj + 0.015, M["CONC_SEAM"], uv=1.0, skip_bottom=False)
                for y_seam in (-11.0, -6.4, 1.4, 4.45, 7.5):
                    sx_p = 16.145 if y_seam > -1.6 else 10.145
                    b.add_obox(ct, u_t, n_t, sx_p, sx_p + 0.023, y_seam - 0.015, y_seam + 0.015, z_pl, z_top_ab, M["CONC_SEAM"], uv=1.0)
                for x_seam in (-0.8, 5.1, 10.2, 13.2):
                    b.add_obox(ct, u_t, n_t, x_seam - 0.015, x_seam + 0.015, 10.545, 10.568, z_pl, z_top_ab, M["CONC_SEAM"], uv=1.0)

                # --- SSW STREET-FACING FACADES (+n, facing left-front in step_103_shot_2!) ---
                # A) Block A (+n at y_n = +7.55): TWO full 10-story CANTILEVERED PROJECTING
                #    white/cream concrete balcony stacks sticking out prominently in left silhouette (#79!)
                fc_a = ct + n_t * 7.55
                for gx_a in (-12.5, -7.2):
                    b.add_deep_window(fc_a + u_t * gx_a + UP * (z_pl - 1.15), u_t, n_t, 1.00, 0.88,
                                      M["WIN_THA7"], M["ANTHRACITE"], M["ZINC_METAL"], M["STUCCO_PEACH"],
                                      variant="win_bath", depth=0.14, add_sill=True, add_rollladen=False)
                for fl in range(n_fl_t):
                    zf = z_pl + fl * fh_t
                    for bx_a in (-12.45, -7.35):
                        b.add_balcony_unit(
                            fc_a + u_t * bx_a + UP * zf, u_t, n_t, 3.65, 1.38, fh_t - 0.06,
                            M["BALC_GREY"], M["STUCCO_CREAM"], M["DARK_PLINTH"], M["WIN_THA7"], M["WHITE_FRAME"],
                            style="solid_parapet", rail_mat=M["WHITE_FRAME"], projecting=True, cheek_mat=M["STUCCO_WHITE"],
                        )

                # B) Block B (+n at y_n = +10.55): Wide street-facing hero facade in step_103_shot_2!
                fc_b = ct + n_t * 10.55
                for gx_p in (-2.3, 1.8, 5.2):
                    b.add_deep_window(fc_b + u_t * gx_p + UP * (z_pl - 1.15), u_t, n_t, 1.05, 0.90,
                                      M["WIN_THA7"], M["ANTHRACITE"], M["ZINC_METAL"], M["STUCCO_PEACH"],
                                      variant="win_bath", depth=0.14, add_sill=True, add_rollladen=False)
                for fl in range(n_fl_t):
                    zf = z_pl + fl * fh_t
                    zc_w = zf + 0.54 * fh_t
                    # Left-center stairwell window column
                    b.add_deep_window(
                        fc_b + u_t * (-2.35) + UP * (zf + 0.44 * fh_t), u_t, n_t, 1.32, 1.12,
                        M["WIN_THA7"], M["ANTHRACITE"], M["ZINC_METAL"], M["CONC_PANEL"],
                        variant="win_2pane", depth=0.16, add_sill=True, add_rollladen=False, mullions=0,
                    )
                    # Central recessed vertical loggia: vivid crimson-terracotta balcony parapets & warm inner walls (exact step_103_shot_2!)
                    lc = fc_b + u_t * 2.40 + UP * zf
                    b.add_balcony_unit(
                        lc, u_t, n_t, 4.35, 1.02, fh_t - 0.06,
                        M["CONC_PANEL"], M["TOWER_CRIMSON"], M["DARK_PLINTH"], M["WIN_THA7"], M["WHITE_FRAME"],
                        style="solid_parapet", rail_mat=M["STUCCO_WHITE"], projecting=False, cheek_mat=M["CONC_PANEL"],
                    )
                    b.add_obox(lc, u_t, n_t, -2.18, 2.18, 0.90, 1.06, 0.84, 1.04, M["STUCCO_WHITE"], uv=1.5, skip_bottom=False)
                    b.add_obox(lc, u_t, n_t, -1.98, -1.92, 0.05, 0.92, 0.10, fh_t - 0.08, M["STUCCO_ORANGE"], uv=1.5)
                    b.add_obox(lc, u_t, n_t,  1.92,  1.98, 0.05, 0.92, 0.10, fh_t - 0.08, M["STUCCO_ORANGE"], uv=1.5)

                    # Wide horizontal white-framed tripartite apartment windows immediately right of loggia,
                    # followed by wide blank precast-concrete panel wall to the right corner (1:1 step_103_shot_2!)
                    b.add_deep_window(
                        fc_b + u_t * 7.65 + UP * zc_w, u_t, n_t, 3.15, 1.38,
                        M["WIN_THA7"], M["WHITE_FRAME"], M["ZINC_METAL"], M["CONC_PANEL"],
                        variant=twk.pick_tha7_variant(seed + 19, fl, 2, 3.15, 1.38),
                        depth=0.18, add_sill=True, add_rollladen=False, mullions=2,
                    )

                # --- NNE REAR & RE-ENTRANT STAIRWELL FACADES (facing Heinrich-Nordhoff-Str. & Altenbauna #119!) ---
                fc_cn = ct - n_t * 15.10
                fc_an = ct - n_t * 3.80
                for fl in range(n_fl_t):
                    zf = z_pl + fl * fh_t
                    zc_w = zf + 0.54 * fh_t
                    for wx_c in (0.4, 7.6):
                        b.add_deep_window(
                            fc_cn + u_t * wx_c + UP * zc_w, -u_t, -n_t, 2.10, 1.32,
                            M["WIN_THA7"], M["WHITE_FRAME"], M["ZINC_METAL"], M["CONC_PANEL"],
                            variant=twk.pick_tha7_variant(seed + 41, fl, int(wx_c), 2.10, 1.32),
                            depth=0.16, add_sill=True, add_rollladen=False, mullions=1,
                        )
                    for wx_an in (-12.4, -7.4):
                        b.add_deep_window(
                            fc_an + u_t * wx_an + UP * zc_w, -u_t, -n_t, 2.10, 1.32,
                            M["WIN_THA7"], M["WHITE_FRAME"], M["ZINC_METAL"], M["CONC_PANEL"],
                            variant=twk.pick_tha7_variant(seed + 53, fl, int(abs(wx_an)), 2.10, 1.32),
                            depth=0.16, add_sill=True, add_rollladen=False, mullions=1,
                        )
                    smat_fl = (M["TOWER_CRIMSON"], M["TOWER_MUSTARD"], M["TOWER_BLUE"])[fl % 3]
                    b.add_obox(fc_cn + u_t * 4.05, -u_t, -n_t, -0.82, 0.82, 0.0, 0.14, zf + 0.08, zf + 1.12, smat_fl, uv=1.0, skip_bottom=False)
                    b.add_obox(fc_cn + u_t * 4.05, -u_t, -n_t, -0.78, 0.78, 0.0, 0.10, zf + 1.12, zf + fh_t - 0.12, M["SPANDREL"], uv=1.0)

                # --- ROUND 3 HUNT05-06/07: WEST (-u) END FACADE + FLOOR BANDS + ROOFTOP PENTHOUSE ---
                # Camera from Friedrich-Ebert-Allee looks almost head-on at Block A west (-u) wall.
                fc_aw = ct - u_t * 15.05
                # West wall spans y_n [-3.80, +7.55] (11.35m). Horizontal axis along -n_t? face "-u": fu = n_t, fn = -u_t
                for fl in range(n_fl_t):
                    zf = z_pl + fl * fh_t
                    # Two prominent white/cream cantilevered balcony stacks on the west end facade
                    for by_w in (0.15, 5.15):
                        bc_w = fc_aw + n_t * by_w + UP * zf
                        b.add_balcony_unit(
                            bc_w, n_t, -u_t, 3.35, 1.28, fh_t - 0.06,
                            M["BALC_GREY"], M["STUCCO_CREAM"], M["DARK_PLINTH"], M["WIN_THA7"], M["WHITE_FRAME"],
                            style="solid_parapet", rail_mat=M["WHITE_FRAME"], projecting=True, cheek_mat=M["STUCCO_WHITE"],
                        )
                    # Apartment windows beside balconies (north + south columns)
                    for gx_w in (-3.05, 2.65):
                        b.add_deep_window(
                            fc_aw + n_t * gx_w + UP * (zf + 0.56 * fh_t), n_t, -u_t, 1.55, 1.36,
                            M["WIN_THA7"], M["WHITE_FRAME"], M["ZINC_METAL"], M["CONC_PANEL"],
                            variant=twk.pick_tha7_variant(seed + 71, fl, gx_w > 0, 1.55, 1.36),
                            depth=0.18, add_sill=True, add_rollladen=False, mullions=1,
                        )
                # Ground floor plinth windows/entrance on west (-u) face
                for gx_w in (-2.8, 0.15, 3.0):
                    b.add_deep_window(
                        fc_aw + n_t * gx_w + UP * (z_t0 + 1.70), n_t, -u_t, 1.15, 1.15,
                        M["WIN_THA7"], M["ANTHRACITE"], M["ZINC_METAL"], M["STUCCO_PEACH"],
                        variant="win_bath", depth=0.14, add_sill=True, add_rollladen=False,
                    )
                # Horizontal floor bands wrapping visible facades (west, SSW, ESE, rear)
                for fl in range(n_fl_t + 1):
                    zb_f = z_pl + fl * fh_t
                    # Block A (west + south bands)
                    b.add_obox(ct, u_t, n_t, -15.09, -4.52, -3.84, 7.59, zb_f - 0.085, zb_f + 0.085, M["STUCCO_CREAM"], uv=2.2, skip_bottom=False)
                    # Block B (south + east bands)
                    b.add_obox(ct, u_t, n_t, -4.52, 16.19, -1.69, 10.59, zb_f - 0.085, zb_f + 0.085, M["STUCCO_CREAM"], uv=2.2, skip_bottom=False)
                    # West face of Block A band
                    b.add_obox(ct, u_t, n_t, -15.15, -15.00, -3.84, 7.59, zb_f - 0.085, zb_f + 0.085, M["STUCCO_CREAM"], uv=2.0, skip_bottom=False)
                    # South face of Block A/B explicit proud bands
                    b.add_obox(ct, u_t, n_t, -15.15, 16.19, 10.53, 10.64, zb_f - 0.085, zb_f + 0.085, M["STUCCO_CREAM"], uv=2.0, skip_bottom=False)
                    b.add_obox(ct, u_t, n_t, -15.15, -4.50, 7.49, 7.64, zb_f - 0.085, zb_f + 0.085, M["STUCCO_CREAM"], uv=2.0, skip_bottom=False)
                    # Block C north/rear band
                    if fl < n_fl_t:
                        pass
                # Roof edge fascia & rooftop penthouse/terrace structure
                b.add_obox(ct, u_t, n_t, -15.12, -4.48, -3.86, 7.61, z_top_ab + 0.44, z_top_ab + 0.56, M["ZINC_METAL"], uv=1.4, skip_bottom=False)
                b.add_obox(ct, u_t, n_t, -4.54, 16.22, -1.69, 10.61, z_top_ab + 0.44, z_top_ab + 0.56, M["ZINC_METAL"], uv=1.4, skip_bottom=False)
                # Rooftop penthouse with flat cap + guard rail + antenna mast (visible in skyline)
                b.add_obox(ct, u_t, n_t, -13.2, -5.2, 0.6, 6.6, z_top_ab + 0.52, z_top_ab + 3.05, M["CONC_PANEL"], uv=2.8, skip_bottom=False)
                b.add_obox(ct, u_t, n_t, -13.35, -5.05, 0.45, 6.75, z_top_ab + 3.05, z_top_ab + 3.28, M["ZINC_METAL"], uv=1.6, skip_bottom=False)
                b.add_obox(ct, u_t, n_t, -12.9, -11.8, 1.0, 6.2, z_top_ab + 3.28, z_top_ab + 3.75, M["ZINC_METAL"], uv=1.2, skip_bottom=False)
                # Stair bulkhead penthouse on Block B roof
                b.add_obox(ct, u_t, n_t, 4.5, 10.8, 3.5, 8.6, z_top_ab + 0.52, z_top_ab + 2.55, M["CONC_PANEL"], uv=2.8, skip_bottom=False)
                b.add_obox(ct, u_t, n_t, 4.35, 10.95, 3.35, 8.75, z_top_ab + 2.55, z_top_ab + 2.75, M["ZINC_METAL"], uv=1.6, skip_bottom=False)
                # Rooftop rooftop terrace rail along SSW edge of Block B
                for kp in range(7):
                    ux_r = -3.6 + kp * 3.1
                    b.add_cyl(ct + u_t * ux_r + n_t * 10.35 + UP * (z_top_ab + 0.52),
                              ct + u_t * ux_r + n_t * 10.35 + UP * (z_top_ab + 1.62), 0.035, 0.035, 6, M["ZINC_METAL"])
                b.add_obox(ct, u_t, n_t, -3.8, 15.0, 10.31, 10.39, z_top_ab + 1.58, z_top_ab + 1.66, M["ZINC_METAL"], uv=1.2, skip_bottom=False)
                b.add_obox(ct, u_t, n_t, -3.8, 15.0, 10.31, 10.39, z_top_ab + 1.08, z_top_ab + 1.14, M["ZINC_METAL"], uv=1.2, skip_bottom=False)
                # Tall slim rooftop antenna mast on Block B
                b.add_cyl(ct + u_t * 2.2 + n_t * 5.2 + UP * (z_top_ab + 0.52),
                          ct + u_t * 2.2 + n_t * 5.2 + UP * (z_top_ab + 4.8), 0.11, 0.055, 8, M["ZINC_METAL"])

                collisions.append(zb.make_obb_record("uf1_z4_b113_main", "building", tw_cx, tw_cz, 30.0, 22.0, tw_yaw, z_t0 + ts.anc_y, 34.0))
                continue

            # ==================================================================
            # 7. PARKDECK HEINRICH-NORDHOFF-STR 8 (Weathered Concrete + Galvanized Steel Spiral Stair!)
            # ==================================================================
            elif role == "parkdeck_nordhoff":
                h_pd = max(4.3, min(5.6, float(w["h_tot"])))
                z_bot = z_min - SKIRT_DEPTH
                b.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + h_pd - 1.15, M["CONC_PANEL"], uv=3.4)
                # Weathered dark slate-grey precast concrete & galvanized steel upper parapet fascia
                b.add_obox(c, u, n, -hl - 0.10, hl + 0.10, -hw - 0.10, hw + 0.10,
                           z_mid + h_pd - 1.15, z_mid + h_pd, M["DARK_PLINTH"], uv=2.4,
                           skip_bottom=False, face_mats={"+z": M["FLAT_GRAVEL"]})
                # Perimeter galvanized rooftop parking safety railing (posts + 2 rails)
                for side_r in ("+n", "-n", "+u", "-u"):
                    fc_r, fu_r, fn_r, sp_r = ul.face_frame(c, u, n, hl - 0.15, hw - 0.15, side_r)
                    b.add_obox(fc_r, fu_r, fn_r, -sp_r * 0.5, sp_r * 0.5, -0.03, 0.03, z_mid + h_pd + 0.92, z_mid + h_pd + 0.98, M["ZINC_METAL"], uv=1.0, skip_bottom=False)
                    b.add_obox(fc_r, fu_r, fn_r, -sp_r * 0.5, sp_r * 0.5, -0.025, 0.025, z_mid + h_pd + 0.48, z_mid + h_pd + 0.53, M["ZINC_METAL"], uv=1.0, skip_bottom=False)
                    n_rp = max(3, int(round(sp_r / 2.2)))
                    for ip in range(n_rp + 1):
                        ox_r = -sp_r * 0.5 + sp_r * (ip / n_rp)
                        b.add_cyl(fc_r + fu_r * ox_r + UP * (z_mid + h_pd), fc_r + fu_r * ox_r + UP * (z_mid + h_pd + 0.98), 0.03, 0.03, 6, M["ZINC_METAL"])

                # Ground-level entrance portal & ribbed steel garage entry gate
                rb_side = ul.pick_road_side(u, n, cx, cz, ul.RB_CX, ul.RB_CZ)
                fc0, fu, fn, span = ul.face_frame(c, u, n, hl, hw, rb_side)
                if span >= 5.0:
                    b.add_obox(fc0, fu, fn, -2.2, 2.2, 0.0, 0.25, z_mid, z_mid + 2.85, M["PARKDECK_TEAL"], uv=1.5)
                    b.add_uv_plate(fc0 + fn * 0.26 + UP * (z_mid + 1.32), fu, fn, 3.6, 2.45, (0.0, 0.0, 1.0, 1.0), M["GARAGE_DOOR"])

                # Authentic weathered grey precast concrete & dark galvanized steel spiral staircase enclosure (ZERO pastel stripes!)
                if wi == 0 and L >= 6.0:
                    sc = c + u * (hl * 0.65) - n * (hw + 1.25)
                    w_sx, w_sz = ul.l2w_xy(ts, sc.x, sc.y)
                    if not guard.hits_point(w_sx, w_sz, margin_m=0.8):
                        # Lower weathered dark precast concrete plinth + precast concrete drum + dark anthracite/galvanized louver bands
                        b.add_cyl(sc - UP * 0.45, sc + UP * (z_mid + 1.15), 1.44, 1.44, 24, M["DARK_PLINTH"])
                        b.add_cyl(sc + UP * (z_mid + 1.15), sc + UP * (z_mid + h_pd + 0.55), 1.40, 1.40, 24, M["CONC_PANEL"], cap_top=True)
                        # Dark galvanized steel horizontal ring bands & vertical steel louver fins around stair drum
                        for z_ring in (1.18, 2.55, 3.92, h_pd + 0.48):
                            b.add_cyl(sc + UP * (z_mid + z_ring), sc + UP * (z_mid + z_ring + 0.12), 1.45, 1.45, 24, M["ANTHRACITE"], cap_top=(z_ring > h_pd))
                        for fin_i in range(12):
                            af = 2.0 * math.pi * fin_i / 12.0
                            fp = sc + Vector((math.cos(af) * 1.43, math.sin(af) * 1.43, 0.0))
                            b.add_cyl(fp + UP * (z_mid + 1.15), fp + UP * (z_mid + h_pd + 0.55), 0.045, 0.045, 6, M["ZINC_METAL"])
                        b.add_cyl(sc - UP * 0.4, sc + UP * (z_mid + h_pd + 1.4), 0.24, 0.24, 10, M["ZINC_METAL"], cap_top=True)
                z_base, h_use = z_mid, h_pd + 1.2

            # ==================================================================
            # 8. CITY DOENER / NIMET MARKT / NEUE APOTHEKE ROW (Heinrich-Nordhoff-Str 13-7, #74 HERO!)
            #    (Exact step_97.png & step_97_shot_1_shot1.png left street wall!)
            # ==================================================================
            elif role in ("city_doener_row", "nimet_markt_row", "neue_apotheke_row"):
                h_eave = 10.15
                h_ridge = h_eave + 3.85
                z_bot = z_min - SKIRT_DEPTH
                z_gf = z_mid + 3.45
                wall_m = M["STUCCO_WHITE"]

                b.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_gf, M["DARK_PLINTH"], uv=2.8)
                b.add_obox(c, u, n, -hl, hl, -hw, hw, z_gf, z_mid + h_eave, wall_m, uv=3.2)

                road_side = ul.pick_road_side(u, n, cx, cz, 1105.0, -405.0)
                fc0, fu, fn, span = ul.face_frame(c, u, n, hl, hw, road_side)

                # Subtle cool dove-grey horizontal spandrel panel bands on 2F/3F street facade (exact step_97.png!)
                fl_h = (h_eave - 3.55) / 2.0
                for fl_sp in range(2):
                    z_sp0 = z_gf + fl_sp * fl_h
                    b.add_obox(fc0, fu, fn, -span * 0.49, span * 0.49, 0.0, 0.04, z_sp0 + 0.04, z_sp0 + 0.86, M["STUCCO_DOVE"], uv=2.4, skip_bottom=False)

                if role == "city_doener_row":
                    # In step_97_shot_1_shot1.png, z4_b120 spans px=0..237: left/north half (-fu) shows
                    # royal-blue Nimet Markt fascia + produce window, right/south half (+fu) shows CITY DOENER!
                    half_s = span * 0.48
                    b.add_shopfront_row(
                        fc0 - fu * (span * 0.245), fu, fn, half_s, z_mid, 3.40,
                        M["DARK_PLINTH"], M["ANTHRACITE"], M["WIN_THA7"],
                        "nimet_markt", M["SIGNS"], M["SHOP_BLUE"], produce_poster=True,
                    )
                    b.add_shopfront_row(
                        fc0 + fu * (span * 0.245), fu, fn, half_s, z_mid, 3.40,
                        M["DARK_PLINTH"], M["ANTHRACITE"], M["WIN_THA7"],
                        "city_doener", M["SIGNS"], M["TIMBER_DARK"], produce_poster=False,
                    )
                else:
                    sign_key = "nimet_markt" if role == "nimet_markt_row" else "neue_apotheke"
                    fascia_m = M["SHOP_BLUE"] if role == "nimet_markt_row" else M["SHOP_YELLOW"]
                    b.add_shopfront_row(
                        fc0, fu, fn, span, z_mid, 3.40,
                        M["DARK_PLINTH"], M["ANTHRACITE"], M["WIN_THA7"],
                        sign_key, M["SIGNS"], fascia_m,
                        produce_poster=(role == "nimet_markt_row"),
                    )

                # Projecting red German Apotheken-A blade sign on Neue Apotheke (step_97.png!)
                if role == "neue_apotheke_row" and bid == "z4_b125":
                    ap_c = fc0 - fu * (span * 0.36) + fn * 0.72 + UP * (z_gf - 0.15)
                    b.add_sign_plate(ap_c, fn, -fu, 0.85, 0.85, "apotheke_a", M["SIGNS"], back_mat=M["WHITE_FRAME"], depth=0.08)

                # Iconic clipped dark-green organic hedge directly in front of City Doener half (step_97_shot_1 & step_103.png!)
                if role == "city_doener_row":
                    hp0 = fc0 + fu * (span * 0.02) + fn * 2.15
                    hp1 = fc0 + fu * (span * 0.46) + fn * 2.15
                    w0x, w0z = ul.l2w_xy(ts, hp0.x, hp0.y)
                    w1x, w1z = ul.l2w_xy(ts, hp1.x, hp1.y)
                    if not guard.hits_point(w0x, w0z, margin_m=0.6) and not guard.hits_point(w1x, w1z, margin_m=0.6):
                        def _doener_road(lx_q, ly_q):
                            qxw, qzw = ul.l2w_xy(ts, lx_q, ly_q)
                            return guard.hits_point(qxw, qzw, margin_m=0.35)
                        ul.add_low_leaf_hedge(
                            b.bm, b.uv, (hp0.x, hp0.y), (hp1.x, hp1.y), z_fn_local,
                            width=0.80, height=1.04, leaf_mat_idx=M["HEDGE_LEAF_G"],
                            seed=9701, layers=3, card_size=0.86, is_road_fn=_doener_road,
                        )

                # Exact 2F & 3F window rhythm from step_97.png & step_97_shot_1:
                # 2 single square casement windows + 1 wide 3-pane horizontal tripartite ribbon window on right!
                for fl in range(2):
                    zc_f = z_gf + 0.10 + (fl + 0.55) * fl_h
                    for wx_frac, ww_f, mul_f in ((-0.34, 1.48, 0), (-0.06, 1.48, 0), (0.28, 3.25, 2)):
                        b.add_deep_window(
                            fc0 + fu * (span * wx_frac) + UP * zc_f, fu, fn, ww_f, 1.28,
                            M["WIN_THA7"], M["WHITE_FRAME"], M["ZINC_METAL"], wall_m,
                            variant=twk.pick_tha7_variant(seed + int(wx_frac * 20), fl, mul_f, ww_f, 1.28),
                            depth=0.18, add_sill=True, add_rollladen=True, rollladen_mat=M["ANTHRACITE"], mullions=mul_f,
                        )
                # Gable & rear windows
                _add_regular_facade_windows(
                    b, c, u, n, hl, hw, z_gf + 0.12, 2, fl_h,
                    M, wall_m, M["WHITE_FRAME"], M["ZINC_METAL"],
                    seed=seed + 7, bay_step=3.8, win_w=1.40, win_h=1.28, skip_sides=(road_side,),
                )
                # Steep dark charcoal-slate pitched roof + crisp white soffits + gutters + downspouts + chimney
                b.add_pitched_roof_crafted(
                    c, u, n, hl, hw, z_mid + h_eave, z_mid + h_ridge, z_mid,
                    M["ROOF_SLATE"], wall_m, M["STUCCO_WHITE"], M["ZINC_METAL"], M["CLINKER_BRICK"],
                    ov_eave=0.48, ov_gable=0.34, add_gutters=True, add_chimney=True, seed=seed,
                )
                z_base, h_use = z_mid, h_ridge + 0.5

            # ==================================================================
            # 9. REAR GARAGES & ANNEXES (z4_b107, z4_b096, z4_b138)
            # ==================================================================
            else:
                h_g = max(3.2, min(5.4, float(w["h_tot"])))
                z_bot = z_min - SKIRT_DEPTH
                b.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + h_g, M["STUCCO_WHITE"], uv=3.0)
                b.add_obox(c, u, n, -hl - 0.12, hl + 0.12, -hw - 0.12, hw + 0.12,
                           z_mid + h_g - 0.18, z_mid + h_g + 0.22, M["ANTHRACITE"], uv=1.8,
                           skip_bottom=False, face_mats={"+z": M["FLAT_GRAVEL"]})
                # Real ribbed steel GarageDoorSteelDE doors (never emissive!)
                fc0, fu, fn, span = ul.face_frame(c, u, n, hl, hw, "+n")
                n_gd = max(1, int(span / 3.1))
                for gi in range(n_gd):
                    ox = -span * 0.5 + (gi + 0.5) * (span / n_gd)
                    b.add_uv_plate(fc0 + fu * ox + UP * (z_mid + 1.25), fu, fn, min(2.45, span / n_gd - 0.45), 2.15,
                                   (0.0, 0.0, 1.0, 1.0), M["GARAGE_DOOR"], back_mat=M["ANTHRACITE"], depth=0.05)
                z_base, h_use = z_mid, h_g + 0.3

            collisions.append(zb.make_obb_record(f"uf1_{bid}_w{wi}", "building", cx, cz, L, W, yaw, z_base + ts.anc_y, h_use))

    # ==========================================================================
    # 10. #80 FOREGROUND-LEFT LIGHT WARM-GREY / OFF-WHITE COMMERCIAL ENVELOPE
    #     Encloses z4_b064 (cx=991.74, cz=-333.17) so bz_z4_rathaus_shell_kirchbaunaer's
    #     bright red brick never bleeds through, using a bright off-white/light-grey
    #     2-story commercial podium + sky-blended pale upper setback behind tall P1 lindens!
    # ==========================================================================
    m80_cx, m80_cz, m80_L, m80_W, m80_yaw = 991.74, -333.17, 26.25, 11.66, 1.5664
    if not guard.hits_obb_exact(m80_cx, m80_cz, m80_L + 0.25, m80_W + 0.25, m80_yaw):
        u80, n80 = ul.wing_basis(m80_yaw)
        lx80, ly80 = ul.w2l_xy(ts, m80_cx, m80_cz)
        c80 = Vector((lx80, ly80, 0.0))
        z80_0 = ts.surface_y(m80_cx, m80_cz, mode="max_ground") - ts.anc_y
        hl80, hw80 = m80_L * 0.5, m80_W * 0.5
        # 2-story (~7.25m) crisp off-white commercial facade visible beneath the P1 tree canopy:
        b.add_obox(c80, u80, n80, -hl80, hl80, -hw80, hw80, z80_0 - SKIRT_DEPTH, z80_0 + 3.40, M["STUCCO_DOVE"], uv=2.8)
        b.add_obox(c80, u80, n80, -hl80, hl80, -hw80, hw80, z80_0 + 3.40, z80_0 + 7.25, M["STUCCO_WHITE"], uv=3.2)
        b.add_obox(c80, u80, n80, -hl80 - 0.12, hl80 + 0.12, -hw80 - 0.12, hw80 + 0.12,
                   z80_0 + 7.15, z80_0 + 7.45, M["ZINC_METAL"], uv=1.8, skip_bottom=False)
        _add_regular_facade_windows(
            b, c80, u80, n80, hl80, hw80, z80_0 + 3.50, 1, 3.55,
            M, M["STUCCO_WHITE"], M["ANTHRACITE"], M["ZINC_METAL"],
            seed=8080, bay_step=3.75, win_w=1.75, win_h=1.42, mullions=1, add_rollladen=False,
        )
        # Pale sky-grey upper screen shell (7.45..14.65m, tight around Z4_MarktstrRedBrick wy<=14.9m) screened behind tall P1 trees:
        b.add_obox(c80, u80, n80, -hl80 + 0.02, hl80 - 0.02, -hw80 + 0.02, hw80 - 0.02,
                   z80_0 + 7.45, z80_0 + 14.65, M["STUCCO_WHITE"], uv=3.4,
                   skip_bottom=False, face_mats={"+z": M["FLAT_GRAVEL"]})

    # ==========================================================================
    # 11. #81 & #75 GARDEN SHRUB & HEDGEROW FOLIAGE SCREENS
    #     - Direct sightline across Friedrich-Ebert-Allee central non-asphalt median
    #       (wx=998..1034, wz=-349..-345) & north garden verge screening the bare pointy
    #       grey cone in Shot 1 #81 ("here are trees")!
    #     - South P1 & Kirchbaunaer Str. 3-5 garden shrub banks framing the horizon
    #       in Shot 0 #75 ("unseenable in far front")!
    # ==========================================================================
    shrub_runs_81_75 = [
        # Low clipped leaf-only hedgerow south of FEA south edge approaching Scirocco (>=2.6m off asphalt)
        ((1034.0, -346.2), (1016.0, -347.2), 0.86, 1.22, M["HEDGE_LEAF_G"], 8111),
        ((1034.0, -346.2), (1062.0, -339.5), 0.86, 1.20, M["HEDGE_LEAF"],   8112),
        # North garden verge set back cleanly NORTH of the FEA mat0 carriageway
        ((1038.5, -357.0), (1018.0, -361.8), 0.86, 1.15, M["HEDGE_LEAF_G"], 8101),
        ((1018.0, -362.8), (1001.0, -366.4), 0.86, 1.18, M["HEDGE_LEAF"],   8102),
        # East Kirchbaunaer garden border
        ((1081.5, -296.0), (1071.5, -264.0), 0.84, 1.15, M["HEDGE_LEAF"],   7503),
    ]
    for (wx_a, wz_a), (wx_b, wz_b), sh_w, sh_h, leaf_m, sh_seed in shrub_runs_81_75:
        yaw_sh = math.atan2(wz_b - wz_a, wx_b - wx_a)
        seg_sh = math.hypot(wx_b - wx_a, wz_b - wz_a)
        mx_sh, mz_sh = 0.5 * (wx_a + wx_b), 0.5 * (wz_a + wz_b)
        if not guard.hits_obb(mx_sh, mz_sh, seg_sh + 0.8, sh_w + 0.8, yaw_sh, margin_m=0.65):
            la_x, la_y = ul.w2l_xy(ts, wx_a, wz_a)
            lb_x, lb_y = ul.w2l_xy(ts, wx_b, wz_b)
            def _shrub_road(lx_q, ly_q):
                qxw, qzw = ul.l2w_xy(ts, lx_q, ly_q)
                return guard.hits_point(qxw, qzw, margin_m=0.40)
            ul.add_low_leaf_hedge(
                b.bm, b.uv, (la_x, la_y), (lb_x, lb_y), z_fn_local,
                width=sh_w, height=sh_h, leaf_mat_idx=leaf_m,
                seed=sh_seed, layers=3, card_size=0.92, is_road_fn=_shrub_road,
            )
        else:
            print(f"  [UF1 shrub] skipped run ({wx_a},{wz_a})->({wx_b},{wz_b}) near road")

    rcs.auto_ground_bmesh(b, ts, floor_margin=0.45, gap_thresh=0.015)
    export_dir = os.path.join(UF1_DIR, "exports")
    final_glb = os.path.join(GAME_LANDMARKS_DIR, "uf1_hotel_scirocco_corners.glb")
    res = ul.export_uf1_glb("uf1_hotel_scirocco_corners", b, mats, export_dir, final_glb, max_mb=3.45,
                            extra_stats={"buildings": len(bldgs), "masks": uf1_masks, "collisions": collisions})

    with open(os.path.join(UF1_DIR, "uf1_buildings_meta.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=True)
    print("Done uf1_hotel_scirocco_corners.glb!")


if __name__ == "__main__":
    build_uf1_buildings()
