#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UF-2 East Civic & Commercial Boulevard Builder (Friedrich-Ebert-Allee #3 - #1):
Exports 1 ultra-fidelity Poly Haven PBR GLB (strictly <= 3.45 MiB):
  - uf2_fea_east_civic.glb:
      * Musikschule Baunatal e.V. (white stairwell cube + 62m ochre-caramel plaster +
        REAL 3D ANGLED BURGUNDY RAFFSTORE LOUVERS inside deep wood-framed reveals!)
      * Polizeirevier Sued-West (3F charcoal paneled + 2F sage-mint metallic + POLIZEI
        fascia/monument totem + flagpoles + entrance canopy)
      * EAM Netz Zentrallager (#3 FEA, EXACT real-world layout from step_58_shot_1/2 &
        step_15_shot_1: Poly Haven dark red-brown clinker brick + precast concrete fascia
        with 3D vertical joints + projecting taller 4x4 silver curtain wall at x=612..623.5
        + angled roof vent hood + deep recessed paired silver-mullioned windows on BOTH
        west & east wings + framed rooftop solar PV on aluminum rails!)
      * Aldi Baunatal (#3 FEA), Stadthalle Baunatal (Poly Haven board-formed brutalist
        concrete + standing-seam mansard), Best Western Hotel Ambassador & aux buildings.

Run strictly via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/uf2_fea_boulevard/build_uf2_east_civic.py
"""

import json
import math
import os
import sys
import numpy as np

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

from PIL import Image, ImageDraw
from mathutils import Vector

UF2_DIR = os.path.dirname(os.path.abspath(__file__))
if UF2_DIR not in sys.path:
    sys.path.insert(0, UF2_DIR)

import uf2_common as uc
import tha7_window_kit as twk
import ultra_pbr_kit as upk
import redzone_common as rc
import baunatal_core_fsb_utils as fsu


def _build_east_asphalt_guard(gx0=485.0, gx1=780.0, gz0=-435.0, gz1=-175.0, res=0.10):
    nx = int(math.ceil((gx1 - gx0) / res))
    nz = int(math.ceil((gz1 - gz0) / res))
    im = Image.new("L", (nx, nz), 0)
    dr = ImageDraw.Draw(im)
    for ix, iz in [(400, 399), (401, 398), (401, 399)]:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        wx, wz = tcx + gp[:, 0] * 0.02, tcz + gp[:, 2] * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats_g = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            if int(mats_g[k]) != 0:
                continue
            tri = gidx[k]
            xs, zs = wx[tri], wz[tri]
            if xs.max() < gx0 or xs.min() > gx1 or zs.max() < gz0 or zs.min() > gz1:
                continue
            dr.polygon([((float(xs[i]) - gx0) / res, (float(zs[i]) - gz0) / res) for i in range(3)], fill=255)
    arr = np.array(im) > 0

    def hit_box(wx, wz, pad=0.20):
        ix0 = max(0, int(math.floor((wx - pad - gx0) / res)))
        ix1 = min(nx - 1, int(math.ceil((wx + pad - gx0) / res)))
        iz0 = max(0, int(math.floor((wz - pad - gz0) / res)))
        iz1 = min(nz - 1, int(math.ceil((wz + pad - gz0) / res)))
        if ix0 > ix1 or iz0 > iz1:
            return False
        return bool(arr[iz0 : iz1 + 1, ix0 : ix1 + 1].any())

    return hit_box

UP = uc.UP
SKIRT_DEPTH = uc.SKIRT_DEPTH


def create_east_civic_materials():
    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats); mats.append(m)

    # Shared DriveSim materials (strictly 0.0 emission; THA7 dark interior tone, roughness 0.30-0.38, spec 0.16-0.20!)
    add("WIN_THA7", uc.local_tex_mat("THA7WindowAtlasDE", "uf2_tha7_windows_dark.jpg", roughness=0.34, metallic=0.0, spec=0.18))
    add("SPANDREL", twk.make_spandrel_material("SpandrelPanelDE", color=(0.036, 0.042, 0.050), roughness=0.38, metallic=0.14))
    add("GARAGE_DOOR", uc.local_tex_mat("GarageDoorSteelDE", "uf2_garage_door_steel.jpg", "uf2_garage_door_nor.jpg", roughness=0.52, metallic=0.16, spec=0.38))

    # Musikschule: rich warm terracotta-ochre textured plaster + crisp white + dark bronze aluminum frames + burgundy Raffstore slats!
    pbr_pl_nor = upk.get_pbr_texture_path("painted_plaster_wall_nor.jpg", max_dim=512, quality=86)
    pbr_pl_rgh = upk.get_pbr_texture_path("painted_plaster_wall_rough.jpg", max_dim=256, quality=80)
    add("MUSIK_OCHRE", uc.local_tex_mat(
        "UF2_MusikschuleOchre", "uf2_musikschule_ochre_diff.jpg", pbr_pl_nor, pbr_pl_rgh,
        roughness=0.88, normal_strength=0.88,
    ))
    add("MUSIK_WHITE", uc.pbr_mat(
        "UF2_MusikschuleWhite", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
        tint=(1.04, 1.04, 1.02), roughness=0.84, normal_strength=0.65, max_dim=512,
    ))
    add("WOOD_FRAME", uc.solid_mat("UF2_MusikDarkBronzeFrame", (0.068, 0.062, 0.058), roughness=0.40, metallic=0.58, spec=0.42))
    add("SASH_WOOD", uc.solid_mat("UF2_MusikAmberOakSash", (0.28, 0.155, 0.065), roughness=0.48, metallic=0.08, spec=0.30))
    add("MUSIK_GLASS", uc.solid_mat("UF2_MusikDarkGlass", (0.014, 0.018, 0.024), roughness=0.32, metallic=0.05, spec=0.18))
    add("BURGUNDY_SLAT", uc.local_tex_mat(
        "UF2_BurgundyRaffstoreSlat", "uf2_raffstore_burgundy_diff.jpg", "uf2_raffstore_burgundy_nor.jpg",
        roughness=0.56, metallic=0.06, spec=0.22, normal_strength=1.10,
    ))
    add("BRONZE_COPE", uc.solid_mat("UF2_BronzeCoping", (0.24, 0.21, 0.18), roughness=0.38, metallic=0.62, spec=0.48))

    # Polizeirevier Sued-West: crisp 3F dark charcoal-anthracite rear volume + 2F pale sage-mint metallic front wing (step_75_shot_3!)
    pbr_m_nor = upk.get_pbr_texture_path("metal_plate_nor.jpg", max_dim=256, quality=84)
    pbr_m_rgh = upk.get_pbr_texture_path("metal_plate_rough.jpg", max_dim=256, quality=80)
    add("POL_CHARCOAL", uc.local_tex_mat(
        "UF2_PolizeiCharcoal", "uf2_polizei_charcoal_clad.jpg", pbr_m_nor, pbr_m_rgh,
        roughness=0.52, metallic=0.24, normal_strength=0.45,
    ))
    add("POL_SAGE", uc.local_tex_mat(
        "UF2_PolizeiSage", "uf2_polizei_sage_clad.jpg", "uf2_polizei_sage_nor.jpg", pbr_m_rgh,
        roughness=0.46, metallic=0.14, spec=0.34, normal_strength=0.72,
    ))
    add("POL_LOUVER", uc.solid_mat("UF2_PolizeiSunLouver", (0.44, 0.48, 0.46), roughness=0.36, metallic=0.58, spec=0.44))
    add("EAM_RECESS", uc.solid_mat("UF2_EAMDeepRecess", (0.014, 0.017, 0.021), roughness=0.72, spec=0.08))

    # EAM Netz Zentrallager (#3 FEA): deep dark red-brown clinker brick + precast concrete fascia + dark reflective office glass + anodized dark-silver aluminum!
    pbr_br_nor = upk.get_pbr_texture_path("red_brick_03_nor.jpg", max_dim=512, quality=86)
    pbr_br_rgh = upk.get_pbr_texture_path("red_brick_03_rough.jpg", max_dim=256, quality=80)
    add("EAM_BRICK", uc.local_tex_mat(
        "UF2_EAMClinkerBrick", "uf2_eam_clinker_diff.jpg", pbr_br_nor, pbr_br_rgh,
        roughness=0.86, normal_strength=1.15,
    ))
    add("EAM_FASCIA", uc.pbr_mat(
        "UF2_EAMConcreteFascia", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
        tint=(0.86, 0.87, 0.85), roughness=0.82, normal_strength=0.80, max_dim=512,
    ))
    add("SILVER_ALU", uc.solid_mat("UF2_BrushedSilverAlu", (0.64, 0.67, 0.70), roughness=0.36, metallic=0.56, spec=0.44))
    add("EAM_ALU_SLIM", uc.solid_mat("UF2_EAMCurtainAlu", (0.25, 0.28, 0.31), roughness=0.34, metallic=0.68, spec=0.42))
    add("EAM_DARK_GLASS", uc.local_tex_mat(
        "UF2_EAMReflectiveGlass", "uf2_eam_office_glass.jpg", roughness=0.24, metallic=0.22, spec=0.72,
    ))
    add("SOLAR_PV", uc.local_tex_mat("UF2_SolarPV", "uf2_solar_pv.jpg", "uf2_solar_pv_nor.jpg", roughness=0.24, metallic=0.22, spec=0.74))

    # Aldi, Stadthalle (Poly Haven brutalist concrete_layers_02!), Hotel Ambassador
    add("ALDI_CLAD", uc.pbr_mat(
        "UF2_AldiMetalClad", "corrugated_iron_diff.jpg", "corrugated_iron_nor.jpg", "corrugated_iron_rough.jpg",
        tint=(0.24, 0.25, 0.28), roughness=0.56, metallic=0.28, normal_strength=0.85, max_dim=512,
    ))
    add("LIGHT_GREY", uc.pbr_mat(
        "UF2_LightGreyFascia", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", None,
        tint=(0.94, 0.94, 0.92), roughness=0.72, normal_strength=0.45, max_dim=256,
    ))
    add("BRUTALIST", uc.pbr_mat(
        "UF2_StadthalleBrutalist", "concrete_layers_02_diff.jpg", "concrete_layers_02_nor.jpg", "concrete_layers_02_rough.jpg",
        tint=(0.86, 0.85, 0.82), roughness=0.88, normal_strength=1.10, max_dim=512,
    ))
    add("FLAT_GRAVEL", uc.solid_mat("UF2_FlatRoofGravel", (0.42, 0.42, 0.40), roughness=0.92, spec=0.12))
    add("ROYAL_BLUE", uc.solid_mat("UF2_HotelRoyalBlue", (0.045, 0.19, 0.56), roughness=0.36, spec=0.48))
    add("SIGN_PALE", uc.solid_mat("UF2_PolizeiSignBacking", (0.86, 0.88, 0.84), roughness=0.58, spec=0.28))
    add("PLINTH", uc.pbr_mat(
        "UF2_CivicPlinth", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", None,
        tint=(0.64, 0.65, 0.64), roughness=0.88, normal_strength=0.65, max_dim=256,
    ))
    add("ANTHRACITE", uc.solid_mat("UF2_CivicAnthracite", (0.10, 0.11, 0.13), roughness=0.44, metallic=0.24))
    add("ALUM_SILL", uc.solid_mat("UF2_CivicAlumSill", (0.58, 0.60, 0.62), roughness=0.34, metallic=0.72))
    add("SIGNS", uc.local_tex_mat("UF2_CivicSigns", "uf2_signs_atlas.png", roughness=0.38, spec=0.42, alpha_mask=False))
    add("GRASS_SEDUM", uc.pbr_mat("UF2_SedumRoof", "park_grass_diff.jpg", "park_grass_nor.jpg", None, tint=(0.76, 0.82, 0.68), roughness=0.92, max_dim=256))
    add("FLAG_WHITE", uc.solid_mat("UF2_FlagWhite", (0.94, 0.94, 0.92), roughness=0.65, double_sided=True))
    add("FLAG_BLUE", uc.solid_mat("UF2_FlagBlue", (0.08, 0.28, 0.62), roughness=0.65, double_sided=True))
    return mats, M


def _add_downspout_at(ab, pos_xy, z_top, z_bot, mat_idx):
    p0 = Vector((pos_xy[0], pos_xy[1], z_bot))
    p1 = Vector((pos_xy[0], pos_xy[1], z_top))
    ab.add_cyl(p0, p1, 0.055, 0.055, 6, mat_idx)


def build_east_civic(data, collisions):
    print("\n=== Building GLB 3: uf2_fea_east_civic ===")
    uc.clear_scene()
    anc_x, anc_z = 665.0, -295.0
    ts = fsu.FSBSurfaceSampler(uc.TILES, anc_x, anc_z, roi=(490.0, 835.0, -415.0, -110.0), cell_size=4.0)
    mats, M = create_east_civic_materials()
    ab = uc.ArchBuilder()

    east_bldgs = [b for b in data["buildings"] if b["group"] == "east" and -435.0 <= b.get("cz", -300.0) <= -175.0 and 140.0 <= b.get("cx", 500.0) <= 778.0]
    hit_asph = _build_east_asphalt_guard()
    b_count = 0

    for idx, b in enumerate(east_bldgs):
        role = b["role"]
        wings = b["wings"]
        b_count += 1

        # ------------------------------------------------------------------
        # HERO A: Musikschule Baunatal e.V. (step_58_shot_4 & step_58_shot_1!)
        #   - Set properly back at cz=-351.8 (z_south=-347.1) behind flat front lawn & north sidewalk trees!
        #   - Base anchored to north sidewalk lawn grade (occludes distant Rundsporthalle dome triangles!)
        #   - Warm sunny apricot-ochre plaster, deep plaster reveals, honey-oak wood frames + dark glass
        #     (ZERO white PVC THA7 Rolladen shutter headers on hero south windows!), deep wine-burgundy
        #     3D Raffstore blinds, and bright-white NE cube peeking at far top-right!
        # ------------------------------------------------------------------
        if role == "hero_musikschule":
            z_min_raw = min(uc.sample_wing_z(ts, w["cx"], w["cz"], w["L"], w["W"], w["yaw"])[0] for w in wings)
            z_lawn = ts.surface_y(596.0, -325.2, mode="road") - ts.anc_y + 0.14
            yaw_m = 0.0
            u_m, n_m = uc.wing_basis(yaw_m)
            h_main = 8.96

            # 1. Bright White Stairwell Cube at West End (x=[564.2..570.8], z=[-356.5..-347.1])
            wc_cx, wc_cz, wc_L, wc_W = 567.5, -351.8, 6.6, 9.4
            lx, ly = uc.w2l_xy(ts, wc_cx, wc_cz)
            cc = Vector((lx, ly, 0.0))
            ab.add_obox(cc, u_m, n_m, -wc_L * 0.5 - 0.05, wc_L * 0.5 + 0.05, -wc_W * 0.5 - 0.05, wc_W * 0.5 + 0.05,
                        z_min_raw - SKIRT_DEPTH, z_lawn + 0.24, M["PLINTH"], uv=2.4)
            ab.add_obox(cc, u_m, n_m, -wc_L * 0.5, wc_L * 0.5, -wc_W * 0.5, wc_W * 0.5,
                        z_lawn + 0.24, z_lawn + h_main + 0.12, M["MUSIK_WHITE"], uv=3.2)
            ab.add_obox(cc, u_m, n_m, -wc_L * 0.5 - 0.10, wc_L * 0.5 + 0.10, -wc_W * 0.5 - 0.10, wc_W * 0.5 + 0.10,
                        z_lawn + h_main + 0.12, z_lawn + h_main + 0.28, M["BRONZE_COPE"], uv=1.6, skip_bottom=False)
            orig_cs = cc + n_m * (wc_W * 0.5) - u_m * (wc_L * 0.5)
            uc.add_deep_wood_glass_window(ab, orig_cs, u_m, 1.65, 4.95, z_lawn + 1.25, z_lawn + 6.95,
                                          M["MUSIK_GLASS"], M["ANTHRACITE"], M["ALUM_SILL"], M["MUSIK_WHITE"], depth=0.22)
            ab.add_obox(orig_cs + u_m * 3.30 + UP * (z_lawn + 4.05), u_m, n_m, -1.65, 1.65, 0.02, 0.16, -0.18, 0.18, M["SPANDREL"], uv=1.0, skip_bottom=False)
            orig_cw = cc - u_m * (wc_L * 0.5) - n_m * (wc_W * 0.5)
            uc.add_deep_window(ab, orig_cw, n_m, 2.75, 6.45, z_lawn + 1.25, z_lawn + 6.95,
                               M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], seed=4102, kind="stairwell", depth=0.22)
            collisions.append(uc.make_obb_record("z3_musikschule_white_cube", "building", wc_cx, wc_cz, wc_L, wc_W, yaw_m, ts.anc_y + z_lawn, h_main + 0.28))

            # 2. Long 2-Story Warm Sunny Apricot-Ochre Plaster Annex (x=[570.6..632.0], z=[-356.5..-347.1], 61.4m x 9.4m!)
            ma_cx, ma_cz, ma_L, ma_W = 601.3, -351.8, 61.4, 9.4
            hl, hw = ma_L * 0.5, ma_W * 0.5
            lx, ly = uc.w2l_xy(ts, ma_cx, ma_cz)
            cm = Vector((lx, ly, 0.0))
            ab.add_obox(cm, u_m, n_m, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.05, z_min_raw - SKIRT_DEPTH, z_lawn + 0.18, M["PLINTH"], uv=2.4)
            ab.add_obox(cm, u_m, n_m, -hl, hl, -hw, hw, z_lawn + 0.18, z_lawn + h_main, M["MUSIK_OCHRE"], uv=3.8)
            ab.add_obox(cm, u_m, n_m, -hl - 0.09, hl + 0.09, -hw - 0.09, hw + 0.09, z_lawn + h_main, z_lawn + h_main + 0.16, M["BRONZE_COPE"], uv=2.0, skip_bottom=False)
            ab.add_obox(cm, u_m, n_m, -hl + 0.3, hl - 0.3, -hw + 0.3, hw - 0.3, z_lawn + h_main + 0.14, z_lawn + h_main + 0.20, M["FLAT_GRAVEL"], uv=4.0)
            # Subtle vertical expansion joint (right of center in step_58_shot_4!)
            ab.add_obox(cm + u_m * 4.2 + n_m * hw, u_m, n_m, -0.022, 0.022, -0.01, 0.025, z_lawn + 0.18, z_lawn + h_main, M["BRONZE_COPE"], uv=1.0)
            for dx_ds in (-hl + 0.25, hl - 0.25):
                dp = cm + u_m * dx_ds + n_m * (hw + 0.06)
                _add_downspout_at(ab, (dp.x, dp.y), z_lawn + h_main, z_lawn, M["BRONZE_COPE"])

            # EXACT FOREGROUND-CALIBRATED SYNCOPATED SOUTH FACADE (xa = distance East from x=570.6; camera sees xa ~ 9.5..55.5!)
            orig_ms = cm + n_m * hw - u_m * hl
            south_windows = [
                # West margin (xa = 1.5..9.5)
                (1.6, 1.35, 1.05, 2.85, False), (3.4, 0.62, 1.05, 2.85, False), (5.2, 0.95, 1.05, 3.05, True),  (7.4, 1.25, 1.05, 2.85, False),
                (1.8, 0.65, 4.95, 6.82, False), (3.6, 1.35, 4.95, 6.82, True),  (5.8, 0.65, 4.95, 6.82, False), (7.6, 0.95, 4.95, 6.82, True),
                # Visible Left-to-Right across step_58_shot_4.png (xa = 10.0 .. 55.8):
                # Upper Floor (z = 4.90 .. 6.88 m):
                (10.3, 0.56, 5.20, 6.86, False), (11.8, 0.56, 4.95, 6.55, False), (13.3, 0.56, 5.20, 6.86, False),
                (14.9, 0.56, 5.20, 6.86, False), (15.9, 0.86, 4.95, 6.86, True),
                # SIGNATURE WIDE UPPER-LEFT LANDSCAPE WINDOW (warm honey-oak frame + dark reflective glass, xa=17.9..20.55!)
                (17.9, 2.65, 5.18, 6.48, False),
                (22.1, 0.56, 4.95, 6.55, False), (23.0, 1.32, 4.95, 6.86, True),
                (25.5, 0.56, 5.25, 6.86, False), (26.5, 1.32, 4.95, 6.86, False),
                # Just right of streetlamp pole (wx=598.4 -> xa=27.8):
                (28.6, 0.56, 5.20, 6.86, False), (29.8, 0.86, 4.95, 6.86, True),  (31.0, 0.56, 4.95, 6.45, False),
                # WIDE SQUARE WINE-BURGUNDY RAFFSTORE BLIND at center (xa=32.5..34.85!)
                (32.5, 2.35, 4.95, 6.88, True),  (35.1, 0.56, 4.95, 6.42, False),
                (37.0, 0.56, 5.25, 6.86, False), (38.0, 1.35, 4.95, 6.88, True),
                # Behind & right of young street tree (xa=40.5..55.5):
                (40.6, 0.88, 4.95, 6.86, True),  (42.2, 1.45, 4.95, 6.86, False), (44.4, 0.62, 5.20, 6.86, False),
                (46.2, 1.35, 4.95, 6.86, False), (49.6, 1.25, 4.95, 6.88, True),
                (51.2, 2.28, 4.95, 6.88, True),  (53.9, 0.58, 4.95, 6.88, True),  (54.9, 0.92, 4.95, 6.88, True),
                (57.2, 1.30, 4.95, 6.86, False), (59.2, 0.65, 4.95, 6.86, False),
                # Ground Floor (z = 1.05 .. 3.12 m):
                (11.4, 1.28, 1.08, 2.58, False), (13.2, 0.56, 1.08, 2.58, False), (14.1, 0.56, 1.08, 2.15, False),
                (15.7, 0.86, 0.82, 3.08, True),  (16.9, 0.52, 1.08, 2.15, False),
                (18.8, 0.56, 1.08, 2.62, False), (19.7, 1.35, 1.08, 2.62, True),
                (22.1, 0.58, 1.08, 2.62, False), (23.0, 0.58, 1.08, 2.62, False),
                (24.1, 1.38, 1.08, 2.62, False), (25.8, 0.56, 1.08, 2.62, False),
                (26.8, 0.58, 1.08, 2.62, False), (27.7, 0.58, 1.08, 2.62, False),
                # Right of lamp pole:
                (28.8, 1.45, 0.82, 3.08, True),  (30.6, 0.56, 0.82, 3.08, False),
                (32.1, 1.28, 0.82, 2.30, False), (33.7, 0.56, 0.82, 2.30, False),
                (34.8, 1.45, 0.82, 3.08, True),  (36.8, 0.58, 0.82, 3.08, False), (37.8, 0.56, 1.08, 2.35, False),
                (39.8, 1.85, 0.82, 3.08, True),  (42.4, 1.35, 1.08, 2.65, False), (44.6, 1.45, 0.82, 3.08, True),
                (47.2, 0.62, 1.08, 2.65, False), (49.4, 2.32, 0.82, 3.08, True),  (52.0, 0.58, 0.82, 3.08, False),
                (53.6, 0.58, 1.08, 2.55, False), (54.5, 0.58, 1.08, 2.55, False), (56.2, 0.58, 0.82, 2.45, False),
                (58.0, 1.35, 1.08, 2.65, False),
            ]
            for w_idx, (x0p, wp, zp0, zp1, is_blind) in enumerate(south_windows):
                xa, xb = x0p, x0p + wp
                if xb > ma_L - 0.6:
                    continue
                if is_blind:
                    # Varied lowering heights across Raffstore blinds (crisp horizontal micro-slats!)
                    bf = (0.84, 0.92, 0.78, 0.96, 0.86, 0.72, 0.90)[(w_idx + int(zp0 * 10)) % 7]
                    # Keep the wide landscape blind & center hero blinds fuller to match step_58_shot_4
                    if wp >= 2.1:
                        bf = 0.90 if zp0 > 4.0 else 0.62
                    uc.add_deep_raffstore_window(
                        ab, orig_ms, u_m, xa, xb, z_lawn + zp0, z_lawn + zp1,
                        M["BURGUNDY_SLAT"], M["WOOD_FRAME"], M["BRONZE_COPE"], M["SPANDREL"],
                        depth=0.24, slat_pitch=0.095, reveal_mat=M["MUSIK_OCHRE"], glass_mat=M["MUSIK_GLASS"], blind_frac=bf,
                    )
                else:
                    uc.add_deep_wood_glass_window(
                        ab, orig_ms, u_m, xa, xb, z_lawn + zp0, z_lawn + zp1,
                        M["MUSIK_GLASS"], M["SASH_WOOD"], M["BRONZE_COPE"], M["MUSIK_OCHRE"],
                        depth=0.24, add_mullion=(wp >= 1.22), asym_mullion_frac=(0.76 if wp >= 2.2 else 0.50),
                    )
            # Dark basement louver vent grilles near east bottom plinth (step_58_shot_4 far right!)
            for vx in (49.4, 52.8, 55.2):
                ab.add_obox(orig_ms + u_m * vx + UP * (z_lawn + 0.04), u_m, n_m, 0.0, 1.45, -0.02, 0.04, 0.0, 0.22, M["ANTHRACITE"], uv=1.0)
            # Rear (-n) & East (+u) deep THA7 windows (retains THA7WindowAtlasDE usage!) + rooftop PV + lightning rods
            uc.add_windows_all_4_sides(ab, cm, u_m, n_m, hl, hw, z_lawn + 0.5, h_main - 0.9, 2, M, seed=4180,
                                       win_kind="office", pitch=3.2, win_w=1.45, win_h=1.50, reveal_mat_key="WOOD_FRAME", skip_sides=("+n", "-u"), depth=0.18)
            uc.add_framed_solar_pv_rows(ab, cm, u_m, n_m, -hl + 4.0, hl - 4.0, -hw + 1.8, hw - 1.8, z_lawn + h_main + 0.20, M["SOLAR_PV"], M["SILVER_ALU"], n_rows=3, tilt_h=0.34)
            for lrx in np.linspace(-hl + 3.0, hl - 3.0, 6):
                ab.add_cyl(cm + u_m * lrx + n_m * (hw - 0.2) + UP * (z_lawn + h_main + 0.16),
                           cm + u_m * lrx + n_m * (hw - 0.2) + UP * (z_lawn + h_main + 0.95), 0.014, 0.010, 4, M["SILVER_ALU"])
            collisions.append(uc.make_obb_record("z3_musikschule_main", "building", ma_cx, ma_cz, ma_L, ma_W, yaw_m, ts.anc_y + z_lawn, h_main + 0.20))

            # 3. Bright-White NE Connecting Hall Cube at far top-right (x=[614.2..632.0], z=[-368.4..-356.2], rises +2.95m above ochre parapet!)
            ne_cx, ne_cz, ne_L, ne_W = 623.1, -362.3, 17.8, 12.2
            lx, ly = uc.w2l_xy(ts, ne_cx, ne_cz)
            cne = Vector((lx, ly, 0.0))
            ab.add_obox(cne, u_m, n_m, -ne_L * 0.5 - 0.05, ne_L * 0.5 + 0.05, -ne_W * 0.5 - 0.05, ne_W * 0.5 + 0.05,
                        z_min_raw - SKIRT_DEPTH, z_lawn + 0.24, M["PLINTH"], uv=2.4)
            ab.add_obox(cne, u_m, n_m, -ne_L * 0.5, ne_L * 0.5, -ne_W * 0.5, ne_W * 0.5,
                        z_lawn + 0.24, z_lawn + h_main + 2.95, M["MUSIK_WHITE"], uv=3.4)
            ab.add_obox(cne, u_m, n_m, -ne_L * 0.5 - 0.10, ne_L * 0.5 + 0.10, -ne_W * 0.5 - 0.10, ne_W * 0.5 + 0.10,
                        z_lawn + h_main + 2.95, z_lawn + h_main + 3.12, M["SILVER_ALU"], uv=2.0, skip_bottom=False)
            uc.add_windows_all_4_sides(ab, cne, u_m, n_m, ne_L * 0.5, ne_W * 0.5, z_lawn + 0.5, h_main + 1.8, 2, M, seed=4195,
                                       win_kind="office", pitch=3.4, reveal_mat_key="ANTHRACITE", skip_sides=("+n",), depth=0.18)
            collisions.append(uc.make_obb_record("z3_musikschule_ne_hall", "building", ne_cx, ne_cz, ne_L, ne_W, yaw_m, ts.anc_y + z_lawn, h_main + 3.12))
            continue

        # ------------------------------------------------------------------
        # HERO B: Polizeirevier Sued-West (step_75_shot_3!)
        #   - NO giant black POLIZEI billboard on South/East fascias (subtle small lettering on West face only!)
        #   - Cantilevered 2F pale sage-mint SW corner over deeply recessed dark-glazed entrance colonnade!
        #   - 3 small dark horizontal upper-corner louver vents on East face!
        # ------------------------------------------------------------------
        if role == "hero_polizeirevier":
            z_min_p = min(uc.sample_wing_z(ts, w["cx"], w["cz"], w["L"], w["W"], w["yaw"])[0] for w in wings)
            yaw_p = 0.0
            u_p, n_p = uc.wing_basis(yaw_p)

            # 1. West 3-story dark charcoal paneled wing
            for wi_p, (px, pz, pL, pW, pH, nf) in enumerate([
                (658.4, -381.0, 25.2, 16.5, 10.75, 3),
                (661.5, -365.0, 14.8, 16.0, 10.75, 3),
            ]):
                lx, ly = uc.w2l_xy(ts, px, pz)
                cp = Vector((lx, ly, 0.0))
                hl, hw = pL * 0.5, pW * 0.5
                ab.add_obox(cp, u_p, n_p, -hl - 0.06, hl + 0.06, -hw - 0.06, hw + 0.06, z_min_p - SKIRT_DEPTH, z_min_p + 0.62, M["PLINTH"], uv=2.4)
                ab.add_obox(cp, u_p, n_p, -hl, hl, -hw, hw, z_min_p + 0.62, z_min_p + pH, M["POL_CHARCOAL"], uv=3.2)
                ab.add_obox(cp, u_p, n_p, -hl - 0.14, hl + 0.14, -hw - 0.14, hw + 0.14, z_min_p + pH, z_min_p + pH + 0.26, M["ANTHRACITE"], uv=2.0, skip_bottom=False)
                ab.add_obox(cp, u_p, n_p, -hl + 0.4, hl - 0.4, -hw + 0.4, hw - 0.4, z_min_p + pH + 0.20, z_min_p + pH + 0.27, M["FLAT_GRAVEL"], uv=4.0)
                for z_band in (z_min_p + 3.85, z_min_p + 7.15):
                    ab.add_obox(cp, u_p, n_p, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.05, z_band, z_band + 0.14, M["ANTHRACITE"], uv=2.0, skip_bottom=False)
                uc.add_windows_all_4_sides(ab, cp, u_p, n_p, hl, hw, z_min_p + 0.72, pH - 0.95, nf, M, seed=4200 + wi_p * 23,
                                           win_kind="office", pitch=2.60, win_w=2.12, win_h=1.58, reveal_mat_key="ANTHRACITE", depth=0.20)
                collisions.append(uc.make_obb_record(f"z3_polizei_west_{wi_p}", "building", px, pz, pL, pW, yaw_p, ts.anc_y + z_min_p, pH + 0.26))

            # 2. East 2-story pale sage-mint metallic-clad wing with cantilevered SW corner & recessed ground entrance!
            epx, epz, epL, epW, epH = 685.1, -379.4, 28.4, 14.8, 7.85
            lx, ly = uc.w2l_xy(ts, epx, epz)
            ce = Vector((lx, ly, 0.0))
            hl, hw = epL * 0.5, epW * 0.5
            z_cant = z_min_p + 4.05

            # Recessed ground-floor volume at SW/South entrance (-hl .. -hl + 15.6, hw - 1.65 setback clearly visible from ESE!)
            ab.add_obox(ce, u_p, n_p, -hl + 1.4, hl + 0.06, -hw - 0.06, hw - 1.65, z_min_p - SKIRT_DEPTH, z_min_p + 0.56, M["PLINTH"], uv=2.4)
            ab.add_obox(ce, u_p, n_p, -hl + 15.6, hl + 0.06, hw - 1.65, hw + 0.06, z_min_p - SKIRT_DEPTH, z_min_p + 0.56, M["PLINTH"], uv=2.4)
            # Paved forecourt undercroft slab beneath cantilevered SW/South colonnade
            ab.add_obox(ce, u_p, n_p, -hl - 0.4, -hl + 15.8, hw - 1.85, hw + 0.4, z_min_p - SKIRT_DEPTH, z_min_p + 0.52, M["PLINTH"], uv=2.0)
            # Ground floor east main body + deeply recessed dark charcoal/glass entrance colonnade
            ab.add_obox(ce, u_p, n_p, -hl + 15.6, hl, -hw, hw, z_min_p + 0.56, z_cant, M["POL_SAGE"], uv=3.2)
            ab.add_obox(ce, u_p, n_p, -hl + 1.4, -hl + 15.6, -hw, hw - 1.65, z_min_p + 0.56, z_cant, M["POL_CHARCOAL"], uv=2.4)
            # Sleek round columns supporting the cantilevered upper story
            for cx_col in (-hl + 0.85, -hl + 5.65, -hl + 10.45, -hl + 14.85):
                ab.add_cyl(ce + u_p * cx_col + n_p * (hw - 0.30) + UP * (z_min_p + 0.50),
                           ce + u_p * cx_col + n_p * (hw - 0.30) + UP * (z_cant + 0.04), 0.14, 0.14, 10, M["SILVER_ALU"])

            # Full-footprint cantilevered 2nd story pale sage-mint volume (z_cant .. epH, skip_bottom=False for crisp soffit!)
            ab.add_obox(ce, u_p, n_p, -hl, hl, -hw, hw, z_cant, z_min_p + epH, M["POL_SAGE"], uv=3.2, skip_bottom=False)
            ab.add_obox(ce, u_p, n_p, -hl - 0.12, hl + 0.12, -hw - 0.12, hw + 0.12, z_min_p + epH, z_min_p + epH + 0.22, M["ANTHRACITE"], uv=2.0, skip_bottom=False)
            ab.add_obox(ce, u_p, n_p, -hl + 0.4, hl - 0.4, -hw + 0.4, hw - 0.4, z_min_p + epH + 0.16, z_min_p + epH + 0.23, M["FLAT_GRAVEL"], uv=4.0)

            for px_r in np.arange(-hl + 2.8, hl, 2.8):
                ab.add_obox(ce + u_p * px_r + n_p * hw, u_p, n_p, -0.022, 0.022, -0.01, 0.035,
                            (z_cant if px_r < -hl + 15.6 else z_min_p + 0.56), z_min_p + epH, M["SILVER_ALU"], uv=1.0)

            # Upper-floor ribbon windows across South, East (3 upper windows!), North & cantilevered West face
            uc.add_windows_all_4_sides(ab, ce, u_p, n_p, hl, hw, z_cant + 0.18, epH - 4.05 - 0.85, 1, M, seed=4240,
                                       win_kind="office", pitch=2.55, win_w=2.08, win_h=1.46, reveal_mat_key="ANTHRACITE", skip_sides=("+u",), depth=0.24)
            # East end wall (+u, facing Camera 04 in step_75_shot_3!): recessed dark-framed upper ribbon windows + horizontal sun-breaker louvers!
            orig_pe_e = ce + u_p * hl + n_p * hw
            for ey_w in (1.4, 4.1, 6.8):
                uc.add_deep_window(ab, orig_pe_e, -n_p, ey_w, ey_w + 2.02, z_cant + 0.32, z_cant + 1.76,
                                   M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], seed=4250 + int(ey_w), kind="office", depth=0.24)
            # Horizontal metallic sun-breaker louvers across upper sage wing (South + West + East facades!) & dark parapet flashing
            ab.add_obox(ce, u_p, n_p, -hl - 0.16, hl + 0.16, -hw - 0.16, hw + 0.16, z_min_p + epH - 0.14, z_min_p + epH + 0.24, M["ANTHRACITE"], uv=2.2, skip_bottom=False)
            ab.add_obox(ce, u_p, n_p, -hl - 0.19, hl + 0.19, -hw - 0.19, hw + 0.19, z_min_p + epH + 0.18, z_min_p + epH + 0.26, M["ANTHRACITE"], uv=2.0, skip_bottom=False)
            # Continuous horizontal aluminum sun-breaker louver blades on South & West upper ribbon windows
            orig_pe_s = ce + n_p * hw - u_p * hl
            for s_z in (z_cant + 0.56, z_cant + 0.84, z_cant + 1.12, z_cant + 1.40, z_cant + 1.68):
                ab.add_obox(orig_pe_s + u_p * 16.2 + UP * s_z, u_p, n_p, 0.0, epL - 17.2, 0.04, 0.21, -0.020, 0.020, M["POL_LOUVER"], uv=1.0, skip_bottom=False)
            orig_pe_w = ce - u_p * hl + n_p * hw
            for s_z in (z_cant + 0.56, z_cant + 0.84, z_cant + 1.12, z_cant + 1.40, z_cant + 1.68):
                ab.add_obox(orig_pe_w + UP * s_z, n_p, -u_p, -hw + 1.2, hw - 1.2, 0.04, 0.21, -0.020, 0.020, M["POL_LOUVER"], uv=1.0, skip_bottom=False)
            for vy_l in (10.1, 11.7, 13.3):
                ab.add_obox(orig_pe_e - n_p * vy_l + UP * (z_min_p + epH - 0.76), -n_p, u_p,
                            0.0, 1.25, -0.01, 0.05, 0.0, 0.36, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
            # Ground-floor windows on east non-recessed section of South wall (leave recessed dark entrance colonnade clearly open!)
            for gx_p in np.arange(16.6, epL - 2.2, 2.55):
                uc.add_deep_window(ab, orig_pe_s, u_p, float(gx_p), float(gx_p) + 2.04, z_min_p + 1.05, z_min_p + 2.55,
                                   M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], seed=4260 + int(gx_p), kind="office", depth=0.24)
            # 3D projecting entrance canopy over the recessed SW/South entrance colonnade (clean sage/anthracite edge + 2 slender support posts)
            ab.add_obox(ce + u_p * (-hl + 7.9) + n_p * (hw + 0.45), u_p, n_p, -7.6, 7.6, -0.85, 0.85, z_min_p + 2.92, z_min_p + 3.12, M["ANTHRACITE"], uv=2.0, skip_bottom=False)
            ab.add_obox(ce + u_p * (-hl + 7.9) + n_p * (hw + 0.88), u_p, n_p, -7.6, 7.6, -0.06, 0.06, z_min_p + 2.94, z_min_p + 3.10, M["POL_SAGE"], uv=1.4, skip_bottom=False)
            # 3D raised DARK-BLUE "POLIZEI" block lettering on bright pale backing fascia (crisp & legible from Camera 04!)
            def _add_3d_polizei(orig_p, u_pdir, z_b, h_letter, mat_idx, back_mat_idx):
                n_pdir = u_pdir.cross(UP).normalized()
                def wp(lx, ly, lz):
                    return orig_p + u_pdir * lx + n_pdir * ly + UP * lz
                def prism(x0b, x1b, z0b, z1b, d0b, d1b, mat_i):
                    # Outward front face + 4 extruded side faces (crisp raised relief)
                    ab.add_quad(wp(x0b, d1b, z0b), wp(x1b, d1b, z0b), wp(x1b, d1b, z1b), wp(x0b, d1b, z1b),
                                [(0, 0), (1, 0), (1, 1), (0, 1)], mat_i)
                    ab.add_quad(wp(x0b, d1b, z1b), wp(x1b, d1b, z1b), wp(x1b, d0b, z1b), wp(x0b, d0b, z1b),
                                [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], mat_i)
                    ab.add_quad(wp(x1b, d1b, z0b), wp(x1b, d0b, z0b), wp(x1b, d0b, z1b), wp(x1b, d1b, z1b),
                                [(0, 0), (1, 0), (1, 1), (0, 1)], mat_i)
                    ab.add_quad(wp(x0b, d0b, z0b), wp(x0b, d1b, z0b), wp(x0b, d1b, z1b), wp(x0b, d0b, z1b),
                                [(0, 0), (1, 0), (1, 1), (0, 1)], mat_i)
                def bar(x0b, x1b, z0b, z1b, d0b=0.045, d1b=0.145):
                    prism(x0b, x1b, z0b, z1b, d0b, d1b, mat_idx)
                z_t = z_b + h_letter
                st = max(0.13, h_letter * 0.205)
                cw = max(0.32, h_letter * 0.62)
                gap = st * 1.42
                # P (closed upper bowl)
                cx0 = 0.0
                bar(cx0, cx0 + st, z_b, z_t)
                bar(cx0 + cw - st, cx0 + cw, z_b + h_letter * 0.50, z_t)
                bar(cx0, cx0 + cw, z_t - st, z_t)
                bar(cx0, cx0 + cw, z_b + h_letter * 0.50 - st, z_b + h_letter * 0.50)
                # O (clean square ring)
                cx1 = cx0 + cw + gap
                bar(cx1, cx1 + st, z_b, z_t)
                bar(cx1 + cw - st, cx1 + cw, z_b, z_t)
                bar(cx1 + st, cx1 + cw - st, z_t - st, z_t)
                bar(cx1 + st, cx1 + cw - st, z_b, z_b + st)
                # L
                cx2 = cx1 + cw + gap
                bar(cx2, cx2 + st, z_b, z_t)
                bar(cx2, cx2 + cw * 0.92, z_b, z_b + st)
                # I
                cx3 = cx2 + cw * 0.92 + gap
                bar(cx3, cx3 + st, z_b, z_t)
                # Z (clean continuous diagonal quad)
                cx4 = cx3 + st + gap
                bar(cx4, cx4 + cw, z_t - st, z_t)
                bar(cx4, cx4 + cw, z_b, z_b + st)
                wd = st * 1.15
                bx0 = cx4 + st * 0.42
                bx1 = bx0 + wd
                tx1 = cx4 + cw - st * 0.42
                tx0 = tx1 - wd
                zb_d = z_b + st
                zt_d = z_t - st
                ab.add_quad(wp(bx0, 0.145, zb_d), wp(bx1, 0.145, zb_d),
                            wp(tx1, 0.145, zt_d), wp(tx0, 0.145, zt_d),
                            [(0, 0), (1, 0), (1, 1), (0, 1)], mat_idx)
                ab.add_quad(wp(bx0, 0.045, zb_d), wp(bx1, 0.045, zb_d),
                            wp(bx1, 0.145, zb_d), wp(bx0, 0.145, zb_d),
                            [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], mat_idx)
                # E
                cx5 = cx4 + cw + gap
                bar(cx5, cx5 + st, z_b, z_t)
                bar(cx5, cx5 + cw * 0.90, z_t - st, z_t)
                bar(cx5, cx5 + cw * 0.80, z_b + h_letter * 0.47, z_b + h_letter * 0.47 + st)
                bar(cx5, cx5 + cw * 0.90, z_b, z_b + st)
                # I
                cx6 = cx5 + cw * 0.90 + gap
                bar(cx6, cx6 + st, z_b, z_t)
                total_w = cx6 + st
                # Bright pale backing panel mounted flush on facade behind blue 3D letters
                prism(-0.22, total_w + 0.22, z_b - 0.13, z_t + 0.13, 0.0, 0.048, back_mat_idx)
                return total_w
            # South-facing upper-fascia POLIZEI (facing Camera 04 across roundabout!) + East-facing end-wall POLIZEI on East facade of sage wing
            # South face: u_pdir=+u_p (+X East), n_pdir=+u_p x UP = -Y (South outward toward camera!)
            _add_3d_polizei(ce + u_p * (hl - 15.6) + n_p * hw + UP * (z_min_p + epH - 1.28), u_p, 0.0, 0.86, M["ROYAL_BLUE"], M["SIGN_PALE"])
            # East face: run along North (-n_p = +Y) with outward normal (-n_p) x UP = +X (East toward Camera 04!)
            orig_pe_east_face = ce + u_p * hl + n_p * (hw - 0.85) + UP * (z_min_p + epH - 1.28)
            _add_3d_polizei(orig_pe_east_face, -n_p, 0.0, 0.86, M["ROYAL_BLUE"], M["SIGN_PALE"])

            # Blue-and-white POLIZEI monument totem + 2 slender galvanized flagpoles at forecourt
            mx, mz = 676.0, -357.2
            zm = ts.surface_y(mx, mz, mode="max_ground") - ts.anc_y
            mlx, mly = uc.w2l_xy(ts, mx, mz)
            mc = Vector((mlx, mly, 0.0))
            ab.add_obox(mc, u_p, n_p, -0.64, 0.64, -0.14, 0.14, zm - 0.5, zm + 2.38, M["ANTHRACITE"], uv=1.0)
            ab.add_sign_quad(mc + u_p * (-0.60) + n_p * 0.15 + UP * (zm + 0.38), mc + u_p * 0.60 + n_p * 0.15 + UP * (zm + 0.38),
                             mc + u_p * 0.60 + n_p * 0.15 + UP * (zm + 2.30), mc + u_p * (-0.60) + n_p * 0.15 + UP * (zm + 2.30), "polizei_monument", M["SIGNS"])
            ab.add_sign_quad(mc + u_p * 0.60 - n_p * 0.15 + UP * (zm + 0.38), mc + u_p * (-0.60) - n_p * 0.15 + UP * (zm + 0.38),
                             mc + u_p * (-0.60) - n_p * 0.15 + UP * (zm + 2.30), mc + u_p * 0.60 - n_p * 0.15 + UP * (zm + 2.30), "polizei_monument", M["SIGNS"])
            for fi, (fx, fz, fmat) in enumerate([(681.5, -361.0, M["FLAG_BLUE"]), (684.5, -361.0, M["FLAG_WHITE"])]):
                if hit_asph(fx, fz, pad=0.35):
                    continue
                zf = ts.surface_y(fx, fz, mode="max_ground") - ts.anc_y
                flx, fly = uc.w2l_xy(ts, fx, fz)
                fc = Vector((flx, fly, 0.0))
                ab.add_cyl(fc + UP * (zf - 0.3), fc + UP * (zf + 7.2), 0.055, 0.032, 6, M["SILVER_ALU"])
                ab.add_quad(fc + UP * (zf + 5.6), fc + u_p * 1.45 + n_p * 0.25 + UP * (zf + 5.55),
                            fc + u_p * 1.45 + n_p * 0.25 + UP * (zf + 7.05), fc + UP * (zf + 7.10),
                            [(0, 0), (1, 0), (1, 1), (0, 1)], fmat)
            ab.add_obox(ce + u_p * (-2.0) + n_p * (-1.5), u_p, n_p, -2.6, 2.6, -1.8, 1.8, z_min_p + epH + 0.20, z_min_p + epH + 1.50, M["LIGHT_GREY"], uv=2.0)
            for ax_p in (-7.0, 4.0):
                ab.add_cyl(ce + u_p * ax_p + UP * (z_min_p + epH + 0.20),
                           ce + u_p * ax_p + UP * (z_min_p + epH + 3.85), 0.030, 0.015, 5, M["SILVER_ALU"])
            for wx_fw in np.arange(650.0, 696.0, 2.2):
                wz_fw = -355.2
                if not hit_asph(float(wx_fw), wz_fw, pad=1.30):
                    zfw = ts.surface_y(float(wx_fw), wz_fw, mode="max_ground") - ts.anc_y
                    flx, fly = uc.w2l_xy(ts, float(wx_fw), wz_fw)
                    ab.add_obox(Vector((flx, fly, 0.0)), u_p, n_p, -1.05, 1.05, -0.14, 0.14, zfw - 0.35, zfw + 0.52, M["EAM_FASCIA"], uv=1.6)
            # White single-story utility/garage container box + white forecourt sign boards in east police forecourt (step_75_shot_3!)
            for c_try_x, c_try_z in [(704.5, -364.2), (701.5, -365.5), (692.0, -369.0)]:
                if not hit_asph(c_try_x, c_try_z, pad=3.0):
                    zct = ts.surface_y(c_try_x, c_try_z, mode="max_ground") - ts.anc_y
                    clx, cly = uc.w2l_xy(ts, c_try_x, c_try_z)
                    cct = Vector((clx, cly, 0.0))
                    ab.add_obox(cct, u_p, n_p, -2.5, 2.5, -1.30, 1.30, zct - 0.35, zct + 2.45, M["MUSIK_WHITE"], uv=2.2)
                    ab.add_obox(cct, u_p, n_p, -2.56, 2.56, -1.36, 1.36, zct + 2.45, zct + 2.58, M["SILVER_ALU"], uv=1.5, skip_bottom=False)
                    break
            for us_x, us_z in [(698.5, -360.2), (709.0, -361.4)]:
                if not hit_asph(us_x, us_z, pad=1.0):
                    zus = ts.surface_y(us_x, us_z, mode="max_ground") - ts.anc_y
                    ulx, uly = uc.w2l_xy(ts, us_x, us_z)
                    cus = Vector((ulx, uly, 0.0))
                    ab.add_obox(cus, n_p, u_p, -0.55, 0.55, -0.06, 0.06, zus - 0.2, zus + 1.55, M["MUSIK_WHITE"], uv=1.0)
                    ab.add_sign_quad(cus - n_p * 0.50 + u_p * 0.07 + UP * (zus + 0.45), cus + n_p * 0.50 + u_p * 0.07 + UP * (zus + 0.45),
                                     cus + n_p * 0.50 + u_p * 0.07 + UP * (zus + 1.48), cus - n_p * 0.50 + u_p * 0.07 + UP * (zus + 1.48),
                                     "white_util_sign", M["SIGNS"])
            collisions.append(uc.make_obb_record("z3_polizei_east", "building", epx, epz, epL, epW, yaw_p, ts.anc_y + z_min_p, epH + 0.24))
            continue

        # ------------------------------------------------------------------
        # HERO C: EAM Netz Zentrallager (#3 FEA / 5 Rudolf-Diesel-Str.)
        #         EXACT REAL-WORLD ORIENTATION verified against step_58_shot_1,
        #         step_58_shot_2, step_50_shot_4 & step_15_shot_1 satellite!
        #         - Projecting taller 4x4 silver curtain wall bay at x=[612.0..623.5]!
        #         - Deeply recessed vertical paired silver-mullioned windows along BOTH
        #           West wing (x=579..610) AND East wing (x=625..656)!
        #         - Real Poly Haven red_brick_03 + precast concrete_wall_008 fascia with
        #           3D vertical panel expansion joints + angled roof vent hood + solar PV!
        # ------------------------------------------------------------------
        if role == "hero_eam_netz":
            yaw_e = 0.0
            u_e, n_e = uc.wing_basis(yaw_e)
            z_min_e = min(
                ts.surface_y(580, -304), ts.surface_y(656, -304),
                ts.surface_y(562, -230), ts.surface_y(582, -290),
            ) - ts.anc_y

            h_brick = 5.06
            h_fascia = 1.38
            h_tot = h_brick + h_fascia  # 6.44 m (100% occludes distant Hotel Ambassador tower & matches step_58_shot_1!)

            # Verified pure dark reflective glass pane interiors inside THA7WindowAtlasDE (ZERO white PVC residential frames!)
            eam_dark_glass_uvs = [
                (0.272, 0.580, 0.314, 0.960),
                (0.354, 0.580, 0.396, 0.960),
                (0.436, 0.580, 0.478, 0.960),
                (0.521, 0.080, 0.563, 0.460),
                (0.603, 0.080, 0.645, 0.460),
                (0.685, 0.080, 0.727, 0.460),
            ]

            def _add_eam_paired_windows(orig, udir, wall_len, z_b, start_x=2.6, end_x=None, pitch=5.2, seed=4300, use_dark_glass=True):
                """Deeply recessed tall vertical commercial windows with slim brushed-silver aluminum mullions/transoms & dark reflective glass."""
                n_out = udir.cross(UP).normalized()
                lim = (wall_len - 2.4) if end_x is None else min(end_x, wall_len - 1.0)
                x = start_x
                col = 0
                bw_tot = 2.16
                row_zs = [0.14, 1.12, 2.14, 3.16, h_brick - 0.06]
                while x + bw_tot <= lim:
                    # Deep dark brick reveal cheeks + slim 4.5 cm anodized dark-silver aluminum jambs & center mullion!
                    for x_j in (x, x + bw_tot * 0.5, x + bw_tot):
                        ab.add_obox(orig + udir * x_j + UP * (z_b + 0.14), udir, n_out,
                                    -0.022, 0.022, 0.015, 0.068, 0.0, h_brick - 0.18, M["EAM_ALU_SLIM"], uv=1.0, skip_bottom=False)
                    for rz in row_zs:
                        ab.add_obox(orig + udir * x + UP * (z_b + rz), udir, n_out,
                                    -0.022, bw_tot + 0.022, 0.015, 0.064, -0.020, 0.020, M["EAM_ALU_SLIM"], uv=1.0, skip_bottom=False)
                    for sub in range(2):
                        sx0 = x + 0.024 + sub * (bw_tot * 0.5)
                        sx1 = x + (sub + 1) * (bw_tot * 0.5) - 0.024
                        for r_i in range(4):
                            za = z_b + row_zs[r_i] + 0.022
                            zb = z_b + row_zs[r_i + 1] - 0.022
                            p0 = orig + udir * sx0 + n_out * 0.026 + UP * za
                            p1 = orig + udir * sx1 + n_out * 0.026 + UP * za
                            p2 = orig + udir * sx1 + n_out * 0.026 + UP * zb
                            p3 = orig + udir * sx0 + n_out * 0.026 + UP * zb
                            if r_i == 0:
                                ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["SPANDREL"])
                            elif use_dark_glass:
                                ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["EAM_DARK_GLASS"])
                            else:
                                u0, v0, u1, v1 = eam_dark_glass_uvs[(seed + col * 5 + sub * 3 + r_i) % len(eam_dark_glass_uvs)]
                                ab.add_quad(p0, p1, p2, p3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M["WIN_THA7"])
                    x += pitch
                    col += 1

            # Wing 1: North Main Wing along FEA (x=[578.0..658.0], z=[-305.2..-285.5], 80.0m x 19.7m)
            nw_cx, nw_cz, nw_L, nw_W = 618.0, -295.35, 80.0, 19.7
            lx, ly = uc.w2l_xy(ts, nw_cx, nw_cz)
            cnw = Vector((lx, ly, 0.0))
            hl, hw = nw_L * 0.5, nw_W * 0.5
            ab.add_obox(cnw, u_e, n_e, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.05, z_min_e - SKIRT_DEPTH, z_min_e + 0.18, M["PLINTH"], uv=2.4)
            ab.add_obox(cnw, u_e, n_e, -hl, hl, -hw, hw, z_min_e + 0.18, z_min_e + h_brick, M["EAM_BRICK"], uv=2.4)
            # Precast concrete upper fascia with proud overhang & dark top coping + 3D vertical panel joints!
            ab.add_obox(cnw, u_e, n_e, -hl - 0.12, hl + 0.12, -hw - 0.12, hw + 0.12, z_min_e + h_brick, z_min_e + h_tot, M["EAM_FASCIA"], uv=3.6, skip_bottom=False)
            ab.add_obox(cnw, u_e, n_e, -hl - 0.16, hl + 0.16, -hw - 0.16, hw + 0.16, z_min_e + h_tot, z_min_e + h_tot + 0.10, M["ANTHRACITE"], uv=2.0, skip_bottom=False)
            ab.add_obox(cnw, u_e, n_e, -hl + 0.3, hl - 0.3, -hw + 0.3, hw - 0.3, z_min_e + h_tot + 0.06, z_min_e + h_tot + 0.12, M["FLAT_GRAVEL"], uv=4.0)
            # 3D vertical precast fascia panel joint grooves every 3.5m along north facade!
            for jx in np.arange(-hl + 3.5, hl, 3.5):
                ab.add_obox(cnw + u_e * jx - n_e * (hw + 0.12), u_e, n_e, -0.02, 0.02, -0.02, 0.01, z_min_e + h_brick, z_min_e + h_tot, M["ANTHRACITE"], uv=1.0)

            # North street facade (-n faces North toward FEA; orig_eam_n is East end x=658, udir=-u_e runs E->W!)
            # So world x = 658.0 - x_local!
            # Real-world 4x4 bay is at world x = [611.5 .. 623.0] -> x_local = [35.0 .. 46.5]!
            orig_eam_n = cnw - n_e * hw + u_e * hl
            # East brick wing paired windows: world x = [628.5 .. 655.5] -> x_local = [2.5 .. 29.5] (seen receding in step_58_shot_1!)
            _add_eam_paired_windows(orig_eam_n, -u_e, nw_L, z_min_e, start_x=2.6, end_x=29.5, pitch=5.15, seed=4310)
            # West brick wing paired windows: world x = [580.5 .. 610.5] -> x_local = [47.5 .. 77.5] (seen right of bay in step_58_shot_2!)
            _add_eam_paired_windows(orig_eam_n, -u_e, nw_L, z_min_e, start_x=47.5, end_x=77.8, pitch=5.15, seed=4315)
            # East (+u) and South (+n) facades paired windows
            _add_eam_paired_windows(cnw + u_e * hl + n_e * hw, -n_e, nw_W, z_min_e, start_x=2.4, end_x=nw_W - 2.4, pitch=5.0, seed=4320, use_dark_glass=True)
            _add_eam_paired_windows(cnw + n_e * hw - u_e * hl, u_e, nw_L, z_min_e, start_x=3.0, end_x=nw_L - 3.0, pitch=5.6, seed=4325, use_dark_glass=False)

            # ICONIC PROUD PROJECTING 4x4 CURTAIN-WALL BAY at world x=[613.5..626.5] (matches x_screen in step_58_shot_1!)
            # Crisp slim brushed-silver aluminum mullions & transoms over DARK REFLECTIVE GLAZING (NEVER milky white!)
            bay_wx0 = 613.5 - nw_cx
            bay_wx1 = 626.5 - nw_cx
            h_bay_glass = 5.96
            h_bay_tot = h_bay_glass + 1.40
            # Deeply recessed dark-silver/anodized slim mullions + dark reflective office glass with interior blinds/columns + thick concrete fascia!
            ab.add_obox(cnw, u_e, n_e, bay_wx0 - 0.36, bay_wx1 + 0.36, -hw - 0.58, -hw + 2.5, z_min_e - SKIRT_DEPTH, z_min_e + h_bay_glass, M["EAM_BRICK"], uv=2.4)
            ab.add_obox(cnw, u_e, n_e, bay_wx0 - 0.50, bay_wx1 + 0.50, -hw - 0.72, -hw + 2.5, z_min_e + h_bay_glass, z_min_e + h_bay_tot, M["EAM_FASCIA"], uv=3.6, skip_bottom=False)
            ab.add_obox(cnw, u_e, n_e, bay_wx0 - 0.56, bay_wx1 + 0.56, -hw - 0.78, -hw + 2.5, z_min_e + h_bay_tot, z_min_e + h_bay_tot + 0.12, M["ANTHRACITE"], uv=2.0, skip_bottom=False)
            ab.add_obox(cnw, u_e, n_e, bay_wx0 - 0.56, bay_wx1 + 0.56, -hw - 0.80, -hw - 0.76, z_min_e + 0.18, z_min_e + 0.52, M["ANTHRACITE"], uv=2.0, skip_bottom=False)
            orig_bay = cnw - n_e * (hw + 0.58) + u_e * bay_wx1
            bay_w = bay_wx1 - bay_wx0
            col_xs = [0.0, 2.70, 5.40, 8.10, 10.80, 11.90, bay_w]
            # Dark recessed shadow surround backing 0.10m behind anodized mullions
            ab.add_quad(orig_bay - u_e * bay_w - n_e * 0.10 + UP * (z_min_e + 0.14),
                        orig_bay - n_e * 0.10 + UP * (z_min_e + 0.14),
                        orig_bay - n_e * 0.10 + UP * (z_min_e + h_bay_glass - 0.06),
                        orig_bay - u_e * bay_w - n_e * 0.10 + UP * (z_min_e + h_bay_glass - 0.06),
                        [(0, 0), (1, 0), (1, 1), (0, 1)], M["EAM_RECESS"])
            # Deeply recessed slim dark-silver anodized aluminum mullions (projecting 0.08m forward of glass plane!)
            for idx_m, mx in enumerate(col_xs):
                hw_m = 0.024 if (idx_m == 0 or idx_m == len(col_xs) - 1) else 0.018
                ab.add_obox(orig_bay - u_e * mx + UP * (z_min_e + 0.14), -u_e, -n_e,
                            -hw_m, hw_m, -0.11, 0.075, 0.0, h_bay_glass - 0.10, M["EAM_ALU_SLIM"], uv=1.0, skip_bottom=False)
            for ri in range(5):
                rz = z_min_e + 0.14 + (h_bay_glass - 0.18) * (ri / 4.0)
                hh_t = 0.022 if (ri == 0 or ri == 4) else 0.016
                ab.add_obox(orig_bay + UP * rz, -u_e, -n_e,
                            -0.026, bay_w + 0.026, -0.11, 0.070, -hh_t, hh_t, M["EAM_ALU_SLIM"], uv=1.0, skip_bottom=False)
            cell_h = (h_bay_glass - 0.18) / 4.0
            for ri in range(4):
                za = z_min_e + 0.14 + ri * cell_h + 0.024
                zb = z_min_e + 0.14 + (ri + 1) * cell_h - 0.024
                for ci in range(len(col_xs) - 1):
                    xa = col_xs[ci] + 0.024
                    xb = col_xs[ci + 1] - 0.024
                    p0 = orig_bay - u_e * xa - n_e * 0.045 + UP * za
                    p1 = orig_bay - u_e * xb - n_e * 0.045 + UP * za
                    p2 = orig_bay - u_e * xb - n_e * 0.045 + UP * zb
                    p3 = orig_bay - u_e * xa - n_e * 0.045 + UP * zb
                    if ri == 0:
                        ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["SPANDREL"])
                    else:
                        ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["EAM_DARK_GLASS"])
            # Signature dark sheet-metal angled rooftop exhaust/ventilation hood clearly visible against sky just East of 4x4 bay step!
            vh_c = cnw + u_e * (bay_wx1 + 3.25) + n_e * (-hw + 0.45)
            ab.add_obox(vh_c, u_e, n_e, -0.95, 0.95, -0.85, 0.85, z_min_e + h_tot + 0.02, z_min_e + h_tot + 1.35, M["BRONZE_COPE"], uv=1.8)
            ab.add_obox(vh_c + u_e * 0.15 - n_e * 0.35, u_e, n_e, -1.12, 1.12, -1.08, 0.65, z_min_e + h_tot + 1.25, z_min_e + h_tot + 2.15, M["BRONZE_COPE"], uv=1.5, skip_bottom=False)
            ab.add_quad(
                vh_c + u_e * 1.20 + n_e * (-1.48) + UP * (z_min_e + h_tot + 1.38),
                vh_c + u_e * (-0.90) + n_e * (-1.48) + UP * (z_min_e + h_tot + 1.38),
                vh_c + u_e * (-0.90) + n_e * 0.58 + UP * (z_min_e + h_tot + 2.38),
                vh_c + u_e * 1.20 + n_e * 0.58 + UP * (z_min_e + h_tot + 2.38),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["ANTHRACITE"],
            )
            # Framed rooftop solar PV arrays on North Wing + slender rooftop lightning arrestors (step_58_shot_1!)
            uc.add_framed_solar_pv_rows(ab, cnw, u_e, n_e, -hl + 4.5, -8.5, -hw + 2.4, hw - 2.4, z_min_e + h_tot + 0.12, M["SOLAR_PV"], M["SILVER_ALU"], n_rows=6, tilt_h=0.45)
            uc.add_framed_solar_pv_rows(ab, cnw, u_e, n_e, 8.0, hl - 4.0, -hw + 2.4, hw - 2.4, z_min_e + h_tot + 0.12, M["SOLAR_PV"], M["SILVER_ALU"], n_rows=6, tilt_h=0.45)
            for lrx in (-hl + 2.0, -14.0, bay_wx0 - 0.2, bay_wx1 + 0.2, 18.0, hl - 2.0):
                z_lr = (h_bay_tot + 0.10) if (bay_wx0 - 0.5 <= lrx <= bay_wx1 + 0.5) else (h_tot + 0.10)
                ab.add_cyl(cnw + u_e * lrx - n_e * (hw - 0.15) + UP * (z_min_e + z_lr),
                           cnw + u_e * lrx - n_e * (hw - 0.15) + UP * (z_min_e + z_lr + 1.15), 0.014, 0.010, 4, M["SILVER_ALU"])
            # Subtle white wall plaque on east brick facade (seen in step_58_shot_1!) + EAM sign
            ab.add_sign_quad(
                orig_eam_n - u_e * 2.5 - n_e * 0.14 + UP * (z_min_e + h_brick + 0.14),
                orig_eam_n - u_e * 5.8 - n_e * 0.14 + UP * (z_min_e + h_brick + 0.14),
                orig_eam_n - u_e * 5.8 - n_e * 0.14 + UP * (z_min_e + h_tot - 0.14),
                orig_eam_n - u_e * 2.5 - n_e * 0.14 + UP * (z_min_e + h_tot - 0.14),
                "eam_logo", M["SIGNS"],
            )
            ab.add_obox(orig_eam_n - u_e * 19.2 - n_e * 0.04 + UP * (z_min_e + 2.35), -u_e, -n_e, -0.75, 0.75, 0.0, 0.06, -0.55, 0.55, M["LIGHT_GREY"], uv=1.0)
            collisions.append(uc.make_obb_record("z3_eam_north_wing", "building", nw_cx, nw_cz, nw_L, nw_W, yaw_e, ts.anc_y + z_min_e, h_tot))

            # Wing 2: West Wing along Rudolf-Diesel-Strasse (x=[560.2..584.5], z=[-293.5..-226.5])
            ww_cx, ww_cz, ww_L, ww_W = 572.35, -260.0, 24.3, 67.0
            lx, ly = uc.w2l_xy(ts, ww_cx, ww_cz)
            cww = Vector((lx, ly, 0.0))
            whl, whw = ww_L * 0.5, ww_W * 0.5
            ab.add_obox(cww, u_e, n_e, -whl - 0.05, whl + 0.05, -whw - 0.05, whw + 0.05, z_min_e - SKIRT_DEPTH, z_min_e + 0.18, M["PLINTH"], uv=2.4)
            ab.add_obox(cww, u_e, n_e, -whl, whl, -whw, whw, z_min_e + 0.18, z_min_e + h_brick, M["EAM_BRICK"], uv=2.4)
            ab.add_obox(cww, u_e, n_e, -whl - 0.12, whl + 0.12, -whw - 0.12, whw + 0.12, z_min_e + h_brick, z_min_e + h_tot, M["EAM_FASCIA"], uv=3.6, skip_bottom=False)
            ab.add_obox(cww, u_e, n_e, -whl - 0.16, whl + 0.16, -whw - 0.16, whw + 0.16, z_min_e + h_tot, z_min_e + h_tot + 0.10, M["ANTHRACITE"], uv=2.0, skip_bottom=False)
            ab.add_obox(cww, u_e, n_e, -whl + 0.3, whl - 0.3, -whw + 0.3, whw - 0.3, z_min_e + h_tot + 0.06, z_min_e + h_tot + 0.12, M["FLAT_GRAVEL"], uv=4.0)
            _add_eam_paired_windows(cww - u_e * whl - n_e * whw, n_e, ww_W, z_min_e, start_x=3.0, end_x=ww_W - 3.0, pitch=5.4, seed=4360)
            _add_eam_paired_windows(cww + u_e * whl + n_e * whw, -n_e, ww_W, z_min_e, start_x=3.0, end_x=ww_W - 3.0, pitch=5.8, seed=4365)
            for dz_l in (-12.0, -4.0, 4.0):
                p0 = cww + u_e * (whl + 0.04) + n_e * (dz_l + 1.8) + UP * (z_min_e + 0.18)
                p1 = cww + u_e * (whl + 0.04) + n_e * (dz_l - 1.8) + UP * (z_min_e + 0.18)
                ab.add_quad(p0, p1, p1 + UP * 3.4, p0 + UP * 3.4, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"])
            uc.add_framed_solar_pv_rows(ab, cww, u_e, n_e, -whl + 2.5, whl - 2.5, -whw + 4.0, whw - 4.0, z_min_e + h_tot + 0.12, M["SOLAR_PV"], M["SILVER_ALU"], n_rows=14, tilt_h=0.42)
            collisions.append(uc.make_obb_record("z3_eam_west_wing", "building", ww_cx, ww_cz, ww_L, ww_W, yaw_e, ts.anc_y + z_min_e, h_tot))
            continue

        # ------------------------------------------------------------------
        # HERO D: Aldi Baunatal (#3 FEA, x=[671.5..704.0], z=[-264.5..-206.0])
        # ------------------------------------------------------------------
        if role == "hero_aldi_baunatal":
            ax, az, aL, aW = 687.75, -235.25, 32.5, 58.5
            u_a, n_a = uc.wing_basis(0.0)
            hl, hw = aL * 0.5, aW * 0.5
            z_min_a, _, _ = uc.sample_wing_z(ts, ax, az, aL, aW, 0.0)
            lx, ly = uc.w2l_xy(ts, ax, az)
            ca = Vector((lx, ly, 0.0))
            ah = 6.15
            ab.add_obox(ca, u_a, n_a, -hl - 0.06, hl + 0.06, -hw - 0.06, hw + 0.06, z_min_a - SKIRT_DEPTH, z_min_a + 0.32, M["PLINTH"], uv=2.4)
            ab.add_obox(ca, u_a, n_a, -hl, hl, -hw + 2.6, hw, z_min_a + 0.32, z_min_a + ah - 1.25, M["EAM_BRICK"], uv=2.8)
            ab.add_obox(ca, u_a, n_a, -hl - 0.22, hl + 0.22, -hw - 0.22, hw + 0.22, z_min_a + ah - 1.25, z_min_a + ah, M["LIGHT_GREY"], uv=3.2, skip_bottom=False)
            ab.add_obox(ca, u_a, n_a, -hl - 0.28, hl + 0.28, -hw - 0.28, hw + 0.28, z_min_a + ah, z_min_a + ah + 0.25, M["ANTHRACITE"], uv=2.0, skip_bottom=False)
            ab.add_obox(ca, u_a, n_a, -hl + 0.4, hl - 0.4, -hw + 0.4, hw - 0.4, z_min_a + ah + 0.20, z_min_a + ah + 0.26, M["FLAT_GRAVEL"], uv=4.0)
            orig_an = ca - n_a * (hw - 2.6) + u_a * hl
            for bi in range(6):
                xa = 2.5 + bi * 4.55
                uc.add_deep_window(ab, orig_an, -u_a, xa, xa + 4.15, z_min_a + 0.35, z_min_a + 3.90,
                                   M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], seed=4400 + bi, kind="office", depth=0.22)
            for cx_col in (-hl + 1.0, -hl * 0.35, hl * 0.35, hl - 1.0):
                ab.add_cyl(ca + u_a * cx_col - n_a * (hw - 0.5) + UP * (z_min_a - 0.5),
                           ca + u_a * cx_col - n_a * (hw - 0.5) + UP * (z_min_a + ah - 1.22), 0.20, 0.20, 10, M["SILVER_ALU"])
            ab.add_sign_quad(
                ca + u_a * 4.5 - n_a * (hw + 0.26) + UP * (z_min_a + ah - 1.35),
                ca + u_a * (-4.5) - n_a * (hw + 0.26) + UP * (z_min_a + ah - 1.35),
                ca + u_a * (-4.5) - n_a * (hw + 0.26) + UP * (z_min_a + ah + 0.95),
                ca + u_a * 4.5 - n_a * (hw + 0.26) + UP * (z_min_a + ah + 0.95),
                "aldi_logo", M["SIGNS"],
            )
            ab.add_sign_quad(
                ca + u_a * (hl + 0.26) - n_a * (hw - 12.0) + UP * (z_min_a + ah - 1.35),
                ca + u_a * (hl + 0.26) - n_a * (hw - 3.5) + UP * (z_min_a + ah - 1.35),
                ca + u_a * (hl + 0.26) - n_a * (hw - 3.5) + UP * (z_min_a + ah + 0.95),
                ca + u_a * (hl + 0.26) - n_a * (hw - 12.0) + UP * (z_min_a + ah + 0.95),
                "aldi_logo", M["SIGNS"],
            )
            for dz_d in (12.0, 19.0):
                p0 = ca - u_a * (hl + 0.04) + n_a * (dz_d - 1.6) + UP * (z_min_a + 0.30)
                p1 = ca - u_a * (hl + 0.04) + n_a * (dz_d + 1.6) + UP * (z_min_a + 0.30)
                ab.add_quad(p0, p1, p1 + UP * 3.1, p0 + UP * 3.1, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"])
            uc.add_framed_solar_pv_rows(ab, ca, u_a, n_a, -hl + 1.8, hl - 1.8, -hw + 2.5, hw - 2.5, z_min_a + ah + 0.26, M["SOLAR_PV"], M["SILVER_ALU"], n_rows=14, tilt_h=0.45)
            # ALDI pylon totem & shopping-cart shelter strictly in non-asphalt forecourt islands (step_64!)
            py_x, py_z = 714.0, -297.2
            if not hit_asph(py_x, py_z, pad=1.2):
                zpy = ts.surface_y(py_x, py_z, mode="max_ground") - ts.anc_y
                plx, ply = uc.w2l_xy(ts, py_x, py_z)
                cpy = Vector((plx, ply, 0.0))
                ab.add_cyl(cpy + UP * (zpy - 0.3), cpy + UP * (zpy + 4.6), 0.16, 0.14, 8, M["SILVER_ALU"])
                ab.add_obox(cpy, u_a, n_a, -1.15, 1.15, -0.20, 0.20, zpy + 4.5, zpy + 6.7, M["ROYAL_BLUE"], uv=1.0, skip_bottom=False)
                for sgn_py in (-1.0, 1.0):
                    ab.add_sign_quad(
                        cpy + u_a * (-1.05 * sgn_py) + n_a * (0.22 * sgn_py) + UP * (zpy + 4.6),
                        cpy + u_a * (1.05 * sgn_py) + n_a * (0.22 * sgn_py) + UP * (zpy + 4.6),
                        cpy + u_a * (1.05 * sgn_py) + n_a * (0.22 * sgn_py) + UP * (zpy + 6.6),
                        cpy + u_a * (-1.05 * sgn_py) + n_a * (0.22 * sgn_py) + UP * (zpy + 6.6),
                        "aldi_logo", M["SIGNS"],
                    )
            collisions.append(uc.make_obb_record("z3_aldi_baunatal", "building", ax, az, aL, aW, 0.0, ts.anc_y + z_min_a, ah + 0.25))
            continue

        # Remaining small east buildings within Z3/UF2 boundary
        for wi, w in enumerate(wings):
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = uc.wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, _, _ = uc.sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = uc.w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            bh = min(5.2, max(3.2, w["h_tot"]))
            ab.add_obox(c, u, n, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.05, z_min - SKIRT_DEPTH, z_min + 0.25, M["PLINTH"], uv=2.0)
            ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_min + 0.25, z_min + bh, M["MUSIK_WHITE"], uv=3.0)
            ab.add_obox(c, u, n, -hl - 0.09, hl + 0.09, -hw - 0.09, hw + 0.09, z_min + bh, z_min + bh + 0.22, M["ANTHRACITE"], uv=1.5, skip_bottom=False)
            uc.add_windows_all_4_sides(ab, c, u, n, hl, hw, z_min + 0.30, bh - 0.40, 1, M, seed=4500 + idx * 13, reveal_mat_key="ANTHRACITE", depth=0.16)
            collisions.append(uc.make_obb_record(f"z3_east_aux_{idx}", "building", cx, cz, L, W, yaw, ts.anc_y + z_min, bh + 0.22))

    # NOTE: Stadthalle Baunatal (wx>=766, owned by bz_z4_europaplatz_cineplex_aral) and
    # Best Western Hotel Ambassador (wz>=-224, owned by zob_sector_marktplatz_civic) are
    # intentionally NOT duplicated here so 0 overlapping 3D geometries exist in landmarks.json!
    return uc.export_uf2_glb("uf2_fea_east_civic", ab, mats, {"buildings": b_count})


def main():
    with open(uc.Z3_DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    colls = []
    r3 = build_east_civic(data, colls)
    out_p = os.path.join(uc.EXPORT_DIR, "east_summary.json")
    with open(out_p, "w", encoding="utf-8") as f:
        json.dump({"glbs": [r3], "collisions": colls}, f, indent=2, ensure_ascii=True)
    print("Wrote east summary ->", out_p)


if __name__ == "__main__":
    main()
