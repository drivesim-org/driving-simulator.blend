#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UF-2 West Buildings Builder (Friedrich-Ebert-Allee West Corridor):
Exports 2 ultra-fidelity Poly Haven PBR GLBs (each strictly <= 3.45 MiB):
  1. uf2_fea_west_heroes.glb      - Hero #9 FEA (Lunette + Rolladen + Porch + Gutters),
                                    Modern #11-#15 Slate-Clad Row, #20 FEA Wintergarten + Shed,
                                    #18 FEA 3-Window Dormer, Second Home (Mural),
                                    Kita im Stadtpark Octagonal Tower, Kieferorthopaedie,
                                    Red Clay Tennis Court (3D net + fence + benches)
  2. uf2_fea_west_residential.glb - All remaining 31 west residential houses & garages with
                                    real Poly Haven PBR plaster/roof tiles/concrete, deep
                                    3D recessed windows, gutters/downspouts & chimneys.

Run strictly via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/uf2_fea_boulevard/build_uf2_west.py
"""

import json
import math
import os
import sys
import numpy as np
from mathutils import Vector

UF2_DIR = os.path.dirname(os.path.abspath(__file__))
if UF2_DIR not in sys.path:
    sys.path.insert(0, UF2_DIR)

import uf2_common as uc
import tha7_window_kit as twk
import ultra_pbr_kit as upk
import baunatal_core_fsb_utils as fsu

UP = uc.UP
SKIRT_DEPTH = uc.SKIRT_DEPTH

HERO_ROLES = {
    "hero_second_home",
    "hero_kita_stadtpark",
    "hero_kita_shed",
    "hero_20_fea_wintergarten",
    "hero_18_fea_dormer",
    "hero_modern_anthracite",
    "hero_9_fea_lunette",
    "hero_kieferorthopaedie",
}


def create_west_hero_materials():
    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats); mats.append(m)

    # Shared DriveSim materials (strictly 0.0 emission; THA7 dark interior tone, roughness 0.30-0.38, spec 0.16-0.20!)
    add("WIN_THA7", uc.local_tex_mat("THA7WindowAtlasDE", "uf2_tha7_windows_dark.jpg", roughness=0.34, metallic=0.0, spec=0.18))
    add("SPANDREL", twk.make_spandrel_material("SpandrelPanelDE", color=(0.052, 0.056, 0.064), roughness=0.48, metallic=0.12))
    add("GARAGE_DOOR", uc.local_tex_mat("GarageDoorSteelDE", "uf2_garage_door_steel.jpg", "uf2_garage_door_nor.jpg", roughness=0.52, metallic=0.16, spec=0.38))

    # Real Poly Haven Photogrammetric PBR Stucco & Masonry (512px diff + nor + rough!)
    pbr_pl_nor = upk.get_pbr_texture_path("painted_plaster_wall_nor.jpg", max_dim=512, quality=86)
    pbr_pl_rgh = upk.get_pbr_texture_path("painted_plaster_wall_rough.jpg", max_dim=256, quality=80)
    add("STUCCO_WHITE", uc.pbr_mat(
        "UF2_StuccoWhite", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
        tint=(1.18, 1.18, 1.14), roughness=0.88, normal_strength=0.65, max_dim=512,
    ))
    add("STUCCO_CREAM", uc.local_tex_mat(
        "UF2_StuccoCream9", "uf2_stucco_cream9_diff.jpg", pbr_pl_nor, pbr_pl_rgh,
        roughness=0.88, normal_strength=0.68,
    ))
    add("STUCCO_SAND9", uc.local_tex_mat(
        "UF2_StuccoSand9", "uf2_stucco_sand9_diff.jpg", pbr_pl_nor, pbr_pl_rgh,
        roughness=0.88, normal_strength=0.70,
    ))
    add("STUCCO_TERRA", uc.pbr_mat(
        "UF2_StuccoTerraSH", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
        tint=(0.72, 0.36, 0.28), roughness=0.88, normal_strength=0.75, max_dim=512,
    ))
    add("MURAL_SH", uc.local_tex_mat("UF2_SecondHomeMural", "uf2_second_home_mural.jpg", roughness=0.85))
    add("BRICK_RED", uc.pbr_mat(
        "UF2_ClinkerBrick", "red_brick_03_diff.jpg", "red_brick_03_nor.jpg", "red_brick_03_rough.jpg",
        tint=(0.48, 0.30, 0.24), roughness=0.85, normal_strength=1.15, max_dim=512,
    ))
    add("BRICK_ANTH", uc.pbr_mat(
        "UF2_MutedAnthraciteBrick", "red_brick_03_diff.jpg", "red_brick_03_nor.jpg", "red_brick_03_rough.jpg",
        tint=(0.32, 0.31, 0.32), roughness=0.82, normal_strength=1.12, max_dim=512,
    ))
    add("SLATE_CLAD", uc.pbr_mat(
        "UF2_ModernSlateClad", "roof_slates_02_diff.jpg", "roof_slates_02_nor.jpg", None,
        tint=(0.30, 0.31, 0.34), roughness=0.66, metallic=0.06, normal_strength=0.95, max_dim=512,
    ))
    add("DARK_SIDING", uc.local_tex_mat(
        "UF2_HorizontalSiding", "uf2_dark_siding_diff.jpg", "uf2_dark_siding_nor.jpg",
        roughness=0.70, normal_strength=0.95,
    ))

    # Real Poly Haven Roof Tiles (dark anthracite, terracotta, brown-red veranda)
    add("ROOF_ANTH", uc.pbr_mat(
        "UF2_RoofAnthracite", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg",
        tint=(0.25, 0.27, 0.30), roughness=0.66, normal_strength=1.15, max_dim=512,
    ))
    add("ROOF_TERRA", uc.pbr_mat(
        "UF2_RoofTerracotta", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg",
        tint=(0.94, 0.62, 0.46), roughness=0.74, normal_strength=1.15, max_dim=512,
    ))
    add("ROOF_BROWN", uc.pbr_mat(
        "UF2_RoofBrown", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg",
        tint=(0.74, 0.44, 0.34), roughness=0.74, normal_strength=1.15, max_dim=512,
    ))

    # Plinth, concrete driveway, timber, Rolladen, metal, glass, tennis court
    add("PLINTH", uc.pbr_mat(
        "UF2_ConcretePlinth", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
        tint=(0.74, 0.75, 0.74), roughness=0.88, normal_strength=0.70, max_dim=512,
    ))
    add("DRIVEWAY_CONC", uc.pbr_mat(
        "UF2_DrivewayPavers", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg",
        tint=(0.90, 0.90, 0.88), roughness=0.84, normal_strength=0.85, max_dim=512,
    ))
    add("TIMBER", uc.pbr_mat(
        "UF2_TimberShed", "bark_brown_02_diff_1k.jpg", "bark_brown_02_nor_1k.jpg", "bark_brown_02_rough_1k.jpg",
        tint=(1.15, 0.84, 0.60), roughness=0.82, normal_strength=0.85, max_dim=512,
    ))
    add("ROLLADEN", uc.local_tex_mat("UF2_RolladenSlats", "uf2_rolladen_slats.jpg", "uf2_rolladen_nor.jpg", roughness=0.52, normal_strength=0.85))
    add("ANTHRACITE", uc.solid_mat("UF2_AnthraciteTrim", (0.10, 0.11, 0.13), roughness=0.46, metallic=0.22, spec=0.40))
    add("WHITE_FRAME", uc.solid_mat("UF2_WhiteFrame", (0.93, 0.93, 0.91), roughness=0.34, spec=0.45))
    add("ALUM_SILL", uc.solid_mat("UF2_AlumZincMetal", (0.62, 0.65, 0.68), roughness=0.30, metallic=0.74, spec=0.56))
    add("DARK_GLASS", uc.glass_blend_mat("UF2_WintergartenGlass", rgb=(0.025, 0.045, 0.055), alpha=0.13, roughness=0.04, metallic=0.0, spec=0.85, double_sided=True))
    add("CONSERV_BACK", uc.solid_mat("UF2_ConservDarkInterior", (0.024, 0.031, 0.039), roughness=0.72, spec=0.12))
    add("CONSERV_WARM", uc.solid_mat("UF2_ConservWarmDepth", (0.14, 0.10, 0.065), roughness=0.78, spec=0.10))
    add("DARK_WIN_GLASS", uc.solid_mat("UF2_DarkHeroWinGlass", (0.018, 0.024, 0.030), roughness=0.34, metallic=0.04, spec=0.16))
    add("SKYLIGHT_GLASS", uc.solid_mat("UF2_SkylightReflect", (0.44, 0.56, 0.68), roughness=0.10, metallic=0.22, spec=0.88))
    add("TENNIS_CLAY", uc.local_tex_mat("UF2_RedClayTennis", "uf2_red_clay_tennis.jpg", roughness=0.88, spec=0.12))
    add("FENCE_GREEN", uc.solid_mat("UF2_TennisFenceGreen", (0.09, 0.25, 0.13), roughness=0.58, metallic=0.25))
    add("NET_WHITE", uc.solid_mat("UF2_NetTapeWhite", (0.92, 0.92, 0.90), roughness=0.70))
    add("SIGNS", uc.local_tex_mat("UF2_WestSigns", "uf2_signs_atlas.png", roughness=0.38, spec=0.42, alpha_mask=False))
    return mats, M


def create_west_residential_materials():
    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats); mats.append(m)

    add("WIN_THA7", uc.local_tex_mat("THA7WindowAtlasDE", "uf2_tha7_windows_dark.jpg", roughness=0.34, metallic=0.0, spec=0.18))
    add("SPANDREL", twk.make_spandrel_material("SpandrelPanelDE", color=(0.055, 0.060, 0.068), roughness=0.52, metallic=0.10))
    add("GARAGE_DOOR", uc.local_tex_mat("GarageDoorSteelDE", "uf2_garage_door_steel.jpg", "uf2_garage_door_nor.jpg", roughness=0.52, metallic=0.16, spec=0.38))

    # 4 Authentic Hessian Poly Haven PBR Stucco Shades (512px diff + nor + rough)
    add("STUCCO_WHITE", uc.pbr_mat(
        "UF2_ResStuccoWhite", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
        tint=(0.96, 0.95, 0.92), roughness=0.88, normal_strength=0.68, max_dim=512,
    ))
    add("STUCCO_CREAM", uc.pbr_mat(
        "UF2_ResStuccoCream", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
        tint=(0.88, 0.82, 0.70), roughness=0.89, normal_strength=0.68, max_dim=512,
    ))
    add("STUCCO_SAND", uc.pbr_mat(
        "UF2_ResStuccoSand", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
        tint=(0.82, 0.76, 0.65), roughness=0.90, normal_strength=0.68, max_dim=512,
    ))
    add("STUCCO_OCHRE", uc.pbr_mat(
        "UF2_ResStuccoOchre", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", "painted_plaster_wall_rough.jpg",
        tint=(0.86, 0.70, 0.48), roughness=0.89, normal_strength=0.68, max_dim=512,
    ))

    # Real Poly Haven Clay & Anthracite Roof Tiles + Brick Chimney + Plinth
    add("ROOF_ANTH", uc.pbr_mat(
        "UF2_ResRoofAnth", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg",
        tint=(0.30, 0.32, 0.36), roughness=0.70, normal_strength=1.10, max_dim=512,
    ))
    add("ROOF_TERRA", uc.pbr_mat(
        "UF2_ResRoofTerra", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg",
        tint=(0.94, 0.60, 0.44), roughness=0.75, normal_strength=1.10, max_dim=512,
    ))
    add("ROOF_BROWN", uc.pbr_mat(
        "UF2_ResRoofBrown", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", "clay_roof_tiles_02_rough.jpg",
        tint=(0.64, 0.48, 0.38), roughness=0.76, normal_strength=1.10, max_dim=512,
    ))
    add("BRICK_CHIM", uc.pbr_mat(
        "UF2_ResBrickChim", "red_brick_03_diff.jpg", "red_brick_03_nor.jpg", "red_brick_03_rough.jpg",
        tint=(0.76, 0.56, 0.48), roughness=0.86, normal_strength=1.0, max_dim=512,
    ))
    add("PLINTH", uc.pbr_mat(
        "UF2_ResPlinth", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
        tint=(0.70, 0.71, 0.70), roughness=0.88, normal_strength=0.65, max_dim=512,
    ))
    add("ROLLADEN", uc.local_tex_mat("UF2_ResRolladen", "uf2_rolladen_slats.jpg", "uf2_rolladen_nor.jpg", roughness=0.52))
    add("ANTHRACITE", uc.solid_mat("UF2_ResAnthracite", (0.11, 0.12, 0.14), roughness=0.46, metallic=0.22))
    add("WHITE_FRAME", uc.solid_mat("UF2_ResWhiteFrame", (0.91, 0.91, 0.89), roughness=0.36, spec=0.44))
    add("ALUM_SILL", uc.solid_mat("UF2_ResZincAlu", (0.58, 0.61, 0.64), roughness=0.34, metallic=0.72))
    return mats, M


# ==============================================================================
# GLB 1: WEST HEROES (uf2_fea_west_heroes.glb)
# ==============================================================================
def build_west_heroes(data, collisions):
    print("\n=== Building GLB 1: uf2_fea_west_heroes ===")
    uc.clear_scene()
    anc_x, anc_z = 280.0, -295.0
    ts = fsu.FSBSurfaceSampler(uc.TILES, anc_x, anc_z, roi=(135.0, 440.0, -425.0, -220.0), cell_size=4.0)
    mats, M = create_west_hero_materials()
    ab = uc.ArchBuilder()

    hero_bldgs = [b for b in data["buildings"] if b["group"] == "west" and b["role"] in HERO_ROLES]
    b_count = 0

    for idx, b in enumerate(hero_bldgs):
        role = b["role"]
        wings = b["wings"]
        b_count += 1

        # ------------------------------------------------------------------
        # HERO 1: Second Home Jugendzentrum (step_23_shot_1)
        # ------------------------------------------------------------------
        if role == "hero_second_home":
            for wi, w in enumerate(wings):
                cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
                u, n = uc.wing_basis(yaw)
                hl, hw = L * 0.5, W * 0.5
                z_min, _, _ = uc.sample_wing_z(ts, cx, cz, L, W, yaw)
                lx, ly = uc.w2l_xy(ts, cx, cz)
                c = Vector((lx, ly, 0.0))
                z_base = z_min
                eave_h, ridge_h = 3.58, 6.05
                ab.add_obox(c, u, n, -hl - 0.06, hl + 0.06, -hw - 0.06, hw + 0.06, z_base - SKIRT_DEPTH, z_base + 0.36, M["PLINTH"], uv=2.4)
                is_street = (cz > -362.0 and L > 20.0)
                wmat = M["MURAL_SH"] if is_street else M["STUCCO_TERRA"]
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + 0.36, z_base + eave_h, wmat, uv=6.2 if is_street else 3.0)
                uc.add_crafted_hipped_roof(ab, c, u, n, hl, hw, z_base + eave_h, z_base + ridge_h, z_base,
                                           M["ROOF_BROWN"], M["WHITE_FRAME"], M["ALUM_SILL"], eave_ov=0.55)
                uc.add_windows_all_4_sides(ab, c, u, n, hl, hw, z_base + 0.42, eave_h - 0.48, 1, M, seed=3100 + wi * 11,
                                           pitch=2.55, win_w=1.55, win_h=1.45, reveal_mat_key="WHITE_FRAME", depth=0.18)
                if is_street:
                    door_n = n if n.y < 0 else -n
                    door_u = u if n.y < 0 else -u
                    for dx_d in (-3.2, 4.8):
                        orig_d = c + door_n * hw + door_u * (dx_d - 1.1)
                        uc.add_deep_window(ab, orig_d, door_u, 0.0, 2.2, z_base + 0.36, z_base + 2.68,
                                           M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"], seed=3150, depth=0.20, add_mullion=True)
                        # Concrete entrance steps + dark tubular side handrail
                        ab.add_obox(c + door_n * (hw + 0.65) + door_u * dx_d, door_u, door_n,
                                    -1.35, 1.35, -0.65, 0.65, z_base - 0.5, z_base + 0.32, M["PLINTH"], uv=2.0)
                        for sr in (-1.25, 1.25):
                            p_r0 = c + door_n * (hw + 0.15) + door_u * (dx_d + sr) + UP * (z_base + 1.15)
                            p_r1 = c + door_n * (hw + 1.25) + door_u * (dx_d + sr) + UP * (z_base + 0.95)
                            ab.add_cyl(p_r0, p_r1, 0.022, 0.022, 6, M["ANTHRACITE"])
                            ab.add_cyl(p_r1 - UP * 0.95, p_r1, 0.022, 0.022, 6, M["ANTHRACITE"])
                collisions.append(uc.make_obb_record(f"z3_second_home_w{wi}", "building", cx, cz, L, W, yaw, ts.anc_y + z_base, ridge_h))
            continue

        # ------------------------------------------------------------------
        # HERO 2: Kita im Stadtpark (2F Octagonal White Tower + Terracotta Hipped Wings)
        # ------------------------------------------------------------------
        if role == "hero_kita_stadtpark":
            for wi, w in enumerate(wings):
                cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
                u, n = uc.wing_basis(yaw)
                hl, hw = L * 0.5, W * 0.5
                z_min, _, _ = uc.sample_wing_z(ts, cx, cz, L, W, yaw)
                lx, ly = uc.w2l_xy(ts, cx, cz)
                c = Vector((lx, ly, 0.0))
                z_base = z_min
                eave_h, ridge_h = 3.65, 6.20
                ab.add_obox(c, u, n, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.05, z_base - SKIRT_DEPTH, z_base + 0.36, M["PLINTH"], uv=2.4)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + 0.36, z_base + eave_h, M["STUCCO_WHITE"], uv=3.2)
                uc.add_crafted_hipped_roof(ab, c, u, n, hl, hw, z_base + eave_h, z_base + ridge_h, z_base,
                                           M["ROOF_TERRA"], M["ANTHRACITE"], M["ALUM_SILL"], eave_ov=0.52)
                uc.add_windows_all_4_sides(ab, c, u, n, hl, hw, z_base + 0.42, eave_h - 0.46, 1, M, seed=3200 + wi * 13,
                                           pitch=2.85, win_w=1.45, win_h=1.45, reveal_mat_key="ANTHRACITE", depth=0.18)
                collisions.append(uc.make_obb_record(f"z3_kita_w{wi}", "building", cx, cz, L, W, yaw, ts.anc_y + z_base, ridge_h))

            # Iconic 2-Story Octagonal White-Stucco Corner Tower facing FEA (step_23_shot_1 right!)
            tx, tz, t_rad = 197.6, -356.8, 4.25
            zt = ts.surface_y(tx, tz, mode="max_ground") - ts.anc_y
            tlx, tly = uc.w2l_xy(ts, tx, tz)
            tc = Vector((tlx, tly, 0.0))
            t_eave, t_peak = 6.40, 9.05
            pts_oct = [(math.cos(math.radians(22.5 + k * 45.0)), math.sin(math.radians(22.5 + k * 45.0))) for k in range(8)]
            for k in range(8):
                nx0, ny0 = pts_oct[k]
                nx1, ny1 = pts_oct[(k + 1) % 8]
                ab.add_quad(
                    tc + Vector((nx0 * (t_rad + 0.07), ny0 * (t_rad + 0.07), zt - SKIRT_DEPTH)),
                    tc + Vector((nx1 * (t_rad + 0.07), ny1 * (t_rad + 0.07), zt - SKIRT_DEPTH)),
                    tc + Vector((nx1 * (t_rad + 0.07), ny1 * (t_rad + 0.07), zt + 0.48)),
                    tc + Vector((nx0 * (t_rad + 0.07), ny0 * (t_rad + 0.07), zt + 0.48)),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["PLINTH"],
                )
                w0 = tc + Vector((nx0 * t_rad, ny0 * t_rad, zt + 0.48))
                w1 = tc + Vector((nx1 * t_rad, ny1 * t_rad, zt + 0.48))
                w2 = tc + Vector((nx1 * t_rad, ny1 * t_rad, zt + t_eave))
                w3 = tc + Vector((nx0 * t_rad, ny0 * t_rad, zt + t_eave))
                ab.add_quad(w0, w1, w2, w3, [(0, 0), (1.1, 0), (1.1, 1.9), (0, 1.9)], M["STUCCO_WHITE"])
                f_dir = (w1 - w0).normalized()
                f_len = (w1 - w0).length
                for fi in range(2):
                    wz0 = zt + 1.05 + fi * 2.85
                    uc.add_deep_window(ab, Vector((w0.x, w0.y, 0.0)), f_dir, f_len * 0.23, f_len * 0.77, wz0, wz0 + 1.38,
                                       M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], seed=3280 + k * 7, floor_idx=fi, depth=0.18)
                ro = t_rad + 0.48
                r0 = tc + Vector((nx0 * ro, ny0 * ro, zt + t_eave - 0.14))
                r1 = tc + Vector((nx1 * ro, ny1 * ro, zt + t_eave - 0.14))
                rp = tc + Vector((0.0, 0.0, zt + t_peak))
                ab.add_tri(r0, r1, rp, [(0, 0), (1.6, 0), (0.8, 1.9)], M["ROOF_TERRA"])
                ab.add_quad(r1, r0, tc + Vector((nx0 * t_rad, ny0 * t_rad, zt + t_eave - 0.14)),
                            tc + Vector((nx1 * t_rad, ny1 * t_rad, zt + t_eave - 0.14)), [(0, 0), (1, 0), (1, 1), (0, 1)], M["ANTHRACITE"])
                if k in (1, 5):
                    upk.add_gutter_and_downspout(ab.bm, ab.uv, (r0.x, r0.y), (r1.x, r1.y), zt + t_eave - 0.12, zt, M["ALUM_SILL"], downspout_end=1)
            collisions.append(uc.make_obb_record("z3_kita_oct_tower", "building", tx, tz, t_rad * 2.0, t_rad * 2.0, 0.0, ts.anc_y + zt, t_peak))
            continue

        if role == "hero_kita_shed":
            w = wings[0]
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = uc.wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, _, _ = uc.sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = uc.w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_min - SKIRT_DEPTH, z_min + 2.85, M["TIMBER"], uv=2.2)
            uc.add_crafted_gable_roof(ab, c, u, n, hl, hw, z_min + 2.85, z_min + 3.95, z_min,
                                      M["ROOF_TERRA"], M["TIMBER"], M["ANTHRACITE"], M["ALUM_SILL"], eave_ov=0.30, gable_ov=0.25, add_downspouts=False)
            collisions.append(uc.make_obb_record("z3_kita_shed", "shed", cx, cz, L, W, yaw, ts.anc_y + z_min, 3.95))
            continue

        # ------------------------------------------------------------------
        # HERO 3: #20 Friedrich-Ebert-Allee (White stucco + brown brick pilasters + transparent 3D Wintergarten + 2 Velux + Shed)
        #         Matches step_23_shot_3.png 1:1!
        # ------------------------------------------------------------------
        if role == "hero_20_fea_wintergarten":
            w = wings[0]
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = uc.wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, _, _ = uc.sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = uc.w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            z_base = z_min
            eave_h, ridge_h = 3.68, 7.85
            ab.add_obox(c, u, n, -hl - 0.06, hl + 0.06, -hw - 0.06, hw + 0.06, z_base - SKIRT_DEPTH, z_base + 0.48, M["PLINTH"], uv=2.4)
            ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + 0.48, z_base + eave_h, M["STUCCO_WHITE"], uv=3.0)
            # Signature vertical brown-brick corner & mid-wall pilasters (step_23_shot_3!)
            for sx in (-hl, hl):
                for sy in (-hw, hw):
                    px0 = sx - (0.05 if sx < 0 else 0.54)
                    px1 = sx + (0.54 if sx < 0 else 0.05)
                    py0 = sy - (0.05 if sy < 0 else 0.54)
                    py1 = sy + (0.54 if sy < 0 else 0.05)
                    ab.add_obox(c, u, n, px0, px1, py0, py1, z_base + 0.42, z_base + eave_h + 0.04, M["BRICK_RED"], uv=1.4)
            ab.add_obox(c, u, n, -0.58, 0.02, -hw - 0.09, -hw + 0.35, z_base + 0.42, z_base + eave_h, M["BRICK_RED"], uv=1.4)
            uc.add_crafted_gable_roof(
                ab, c, u, n, hl, hw, z_base + eave_h, z_base + ridge_h, z_base,
                M["ROOF_ANTH"], M["STUCCO_WHITE"], M["ANTHRACITE"], M["ALUM_SILL"],
                eave_ov=0.52, gable_ov=0.42, chimney_mat=None,
            )
            # Dark brick/anthracite chimney stack near ridge + dark slate upper gable peak on #20
            ab.add_obox(c + u * (-hl * 0.38) + n * (-hw * 0.14), u, n, -0.38, 0.38, -0.38, 0.38,
                        z_base + ridge_h - 0.85, z_base + ridge_h + 0.58, M["BRICK_RED"], uv=1.0, skip_bottom=False)
            for sgn_g in (-1.0, 1.0):
                xg = sgn_g * (hl + 0.02)
                z_sp = z_base + eave_h + (ridge_h - eave_h) * 0.52
                hw_sp = hw * 0.48
                if sgn_g > 0:
                    ab.add_tri(c + u * xg + n * hw_sp + UP * z_sp, c + u * xg - n * hw_sp + UP * z_sp,
                               c + u * xg + UP * (z_base + ridge_h), [(0, 0), (1.5, 0), (0.75, 1.2)], M["SLATE_CLAD"])
                else:
                    ab.add_tri(c + u * xg - n * hw_sp + UP * z_sp, c + u * xg + n * hw_sp + UP * z_sp,
                               c + u * xg + UP * (z_base + ridge_h), [(0, 0), (1.5, 0), (0.75, 1.2)], M["SLATE_CLAD"])

            # 2 PROUD 3D VELUX ROOF SKYLIGHTS tilted cleanly above outer North roof tile deck (clear left of tree trunk!)
            slope_ang = math.atan2(ridge_h - eave_h, hw)
            n_roof = (n * (-math.sin(slope_ang)) + UP * math.cos(slope_ang)).normalized()
            s_dir = (n * math.cos(slope_ang) + UP * math.sin(slope_ang)).normalized()
            for vx, s_t, vw_h, vl_h in [(3.25, 0.44, 0.58, 0.76), (1.25, 0.44, 0.58, 0.76)]:
                vc = c + u * vx + n * (-hw * (1.0 - s_t)) + UP * (z_base + eave_h + (ridge_h - eave_h) * s_t + 0.18)
                for q0, q1 in [
                    (vc - u * vw_h - s_dir * vl_h, vc - u * vw_h + s_dir * vl_h),
                    (vc - u * vw_h + s_dir * vl_h, vc + u * vw_h + s_dir * vl_h),
                    (vc + u * vw_h + s_dir * vl_h, vc + u * vw_h - s_dir * vl_h),
                    (vc + u * vw_h - s_dir * vl_h, vc - u * vw_h - s_dir * vl_h),
                ]:
                    ab.add_quad(q0, q1, q1 + n_roof * 0.11, q0 + n_roof * 0.11, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], M["WHITE_FRAME"])
                ab.add_quad(
                    vc - u * vw_h + s_dir * vl_h + n_roof * 0.11, vc + u * vw_h + s_dir * vl_h + n_roof * 0.11,
                    vc + u * vw_h - s_dir * vl_h + n_roof * 0.11, vc - u * vw_h - s_dir * vl_h + n_roof * 0.11,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["WHITE_FRAME"],
                )
                ab.add_quad(
                    vc - u * (vw_h - 0.09) + s_dir * (vl_h - 0.09) + n_roof * 0.12,
                    vc + u * (vw_h - 0.09) + s_dir * (vl_h - 0.09) + n_roof * 0.12,
                    vc + u * (vw_h - 0.09) - s_dir * (vl_h - 0.09) + n_roof * 0.12,
                    vc - u * (vw_h - 0.09) - s_dir * (vl_h - 0.09) + n_roof * 0.12,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["SKYLIGHT_GLASS"],
                )

            # GENUINELY TRANSPARENT 3D WHITE-FRAMED WINTERGARTEN CONSERVATORY on North (-n) facade (step_23_shot_3!)
            wg_x0, wg_x1, wg_d, wg_h = 0.12, 4.55, 2.72, 3.05
            ab.add_obox(c, u, n, wg_x0 - 0.04, wg_x1 + 0.04, -hw - wg_d - 0.04, -hw + 0.05, z_base - 0.9, z_base + 0.46, M["PLINTH"], uv=2.0)
            ab.add_obox(c, u, n, wg_x0, wg_x1, -hw - wg_d, -hw + 0.02, z_base + 0.46, z_base + 0.50, M["TIMBER"], uv=1.5)
            # Compact dark-framed inner house patio door + subtle dark warm interior depth visible THROUGH the dark-reflective Wintergarten glass!
            orig_n = c - n * hw + u * hl
            uc.add_deep_window(ab, orig_n, -u, hl - wg_x1 + 0.55, hl - wg_x1 + 1.68, z_base + 0.52, z_base + 2.48,
                               M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], seed=3299, depth=0.18, add_mullion=True)
            # Subtle recessed dark interior floor & back shadow panels inside glass conservatory (dark-reflective depth, NOT milky white!)
            ab.add_obox(c, u, n, wg_x0 + 0.12, wg_x1 - 0.12, -hw - wg_d + 0.16, -hw + 0.01, z_base + 0.50, z_base + 0.535, M["CONSERV_BACK"], uv=1.2, skip_bottom=False)
            # Full-height dark rear interior panels around the patio door opening so glass reads cleanly transparent over dark depth
            door_x0, door_x1 = wg_x1 - 1.68, wg_x1 - 0.55
            door_z0, door_z1 = z_base + 0.52, z_base + 2.48
            for bx0_p, bx1_p, bz0_p, bz1_p in [
                (wg_x0 + 0.12, door_x0 - 0.08, z_base + 0.535, z_base + 3.55),
                (door_x1 + 0.08, wg_x1 - 0.12, z_base + 0.535, z_base + 3.55),
                (door_x0 - 0.08, door_x1 + 0.08, door_z1 + 0.08, z_base + 3.55),
                (door_x0 - 0.08, door_x1 + 0.08, z_base + 0.535, door_z0 - 0.06),
            ]:
                if bx1_p > bx0_p + 0.02 and bz1_p > bz0_p + 0.02:
                    ab.add_obox(c, u, n, bx0_p, bx1_p, -hw - 0.030, -hw + 0.005, bz0_p, bz1_p, M["CONSERV_BACK"], uv=1.4, skip_bottom=False)
            # Low warm interior bench/dado inside conservatory visible softly through clear glazing
            ab.add_obox(c, u, n, wg_x0 + 0.35, door_x0 - 0.18, -hw - 1.05, -hw - 0.55, z_base + 0.535, z_base + 1.08, M["CONSERV_WARM"], uv=1.2, skip_bottom=False)
            # Bright reflective single-sheet transparent alphaMode=BLEND glass panes (front, left, right & sloped roof!)
            zg0, zg1 = z_base + 0.50, z_base + wg_h - 0.10
            ab.add_quad(
                c + u * wg_x1 + n * (-hw - wg_d + 0.02) + UP * zg0,
                c + u * wg_x0 + n * (-hw - wg_d + 0.02) + UP * zg0,
                c + u * wg_x0 + n * (-hw - wg_d + 0.02) + UP * zg1,
                c + u * wg_x1 + n * (-hw - wg_d + 0.02) + UP * zg1,
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["DARK_GLASS"],
            )
            ab.add_quad(
                c + u * (wg_x0 + 0.02) + n * (-hw - wg_d + 0.02) + UP * zg0,
                c + u * (wg_x0 + 0.02) + n * (-hw) + UP * zg0,
                c + u * (wg_x0 + 0.02) + n * (-hw) + UP * zg1,
                c + u * (wg_x0 + 0.02) + n * (-hw - wg_d + 0.02) + UP * zg1,
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["DARK_GLASS"],
            )
            ab.add_quad(
                c + u * (wg_x1 - 0.02) + n * (-hw) + UP * zg0,
                c + u * (wg_x1 - 0.02) + n * (-hw - wg_d + 0.02) + UP * zg0,
                c + u * (wg_x1 - 0.02) + n * (-hw - wg_d + 0.02) + UP * zg1,
                c + u * (wg_x1 - 0.02) + n * (-hw) + UP * zg1,
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["DARK_GLASS"],
            )
            # Crisp slim 4.8cm 3D white aluminum mullions & transoms (wide clear bright glass spans!)
            for mx in np.linspace(wg_x0, wg_x1, 5):
                ab.add_obox(c, u, n, mx - 0.025, mx + 0.025, -hw - wg_d - 0.015, -hw - wg_d + 0.058, z_base + 0.46, z_base + wg_h, M["WHITE_FRAME"], uv=1.0, skip_bottom=False)
            for my in np.linspace(-hw - wg_d, -hw, 4):
                ab.add_obox(c, u, n, wg_x0 - 0.015, wg_x0 + 0.058, my - 0.025, my + 0.025, z_base + 0.46, z_base + wg_h, M["WHITE_FRAME"], uv=1.0, skip_bottom=False)
                ab.add_obox(c, u, n, wg_x1 - 0.058, wg_x1 + 0.015, my - 0.025, my + 0.025, z_base + 0.46, z_base + wg_h, M["WHITE_FRAME"], uv=1.0, skip_bottom=False)
            for zh_m in (z_base + 1.42, z_base + wg_h - 0.10):
                ab.add_obox(c, u, n, wg_x0 - 0.03, wg_x1 + 0.03, -hw - wg_d - 0.03, -hw + 0.02, zh_m, zh_m + 0.058, M["WHITE_FRAME"], uv=1.5, skip_bottom=False)
            ab.add_quad(
                c + u * wg_x1 + n * (-hw - wg_d - 0.04) + UP * (z_base + wg_h + 0.01),
                c + u * wg_x0 + n * (-hw - wg_d - 0.04) + UP * (z_base + wg_h + 0.01),
                c + u * wg_x0 + n * (-hw) + UP * (z_base + wg_h + 0.52),
                c + u * wg_x1 + n * (-hw) + UP * (z_base + wg_h + 0.52),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["DARK_GLASS"],
            )
            for mx in np.linspace(wg_x0, wg_x1, 5):
                ab.add_cyl(c + u * mx + n * (-hw - wg_d - 0.03) + UP * (z_base + wg_h + 0.02),
                           c + u * mx + n * (-hw) + UP * (z_base + wg_h + 0.53), 0.026, 0.026, 6, M["WHITE_FRAME"])
            # Roof frame purlins + ridge gutter bar
            for my_r in (-hw - wg_d * 0.50, -hw):
                ab.add_cyl(c + u * wg_x0 + n * my_r + UP * (z_base + wg_h + 0.02 + (-my_r - hw) * 0.52),
                           c + u * wg_x1 + n * my_r + UP * (z_base + wg_h + 0.02 + (-my_r - hw) * 0.52), 0.024, 0.024, 6, M["WHITE_FRAME"])

            # Front steps + dark tubular metal handrail on LEFT (East, +u) of Wintergarten (step_23_shot_3!)
            for si in range(4):
                ab.add_obox(c, u, n, wg_x1 + si * 0.32, wg_x1 + (si + 1) * 0.32, -hw - 1.95, -hw - 0.45,
                            z_base - 0.3, z_base + 0.52 - si * 0.13, M["PLINTH"], uv=1.5)
            # Separate left & right curved dark tubular handrails (2 rails + vertical stanchions!)
            for n_side in (-hw - 1.88, -hw - 0.55):
                rail_pts = [
                    c + u * (wg_x1 + 0.04) + n * n_side + UP * (z_base + 1.38),
                    c + u * (wg_x1 + 0.46) + n * n_side + UP * (z_base + 1.32),
                    c + u * (wg_x1 + 0.92) + n * n_side + UP * (z_base + 1.12),
                    c + u * (wg_x1 + 1.28) + n * n_side + UP * (z_base + 0.86),
                ]
                for ri_p in range(len(rail_pts) - 1):
                    ab.add_cyl(rail_pts[ri_p], rail_pts[ri_p + 1], 0.024, 0.024, 6, M["ANTHRACITE"])
                for rp_b in (rail_pts[0], rail_pts[2], rail_pts[3]):
                    ab.add_cyl(Vector((rp_b.x, rp_b.y, z_base)), rp_b, 0.020, 0.020, 6, M["ANTHRACITE"])

            # Small dark-framed windows on north wall flanking Wintergarten + deep windows on other 3 sides
            uc.add_deep_window(ab, orig_n, -u, hl + 1.85, hl + 2.95, z_base + 1.45, z_base + 2.50,
                               M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], seed=3301, depth=0.18, add_mullion=False)
            uc.add_deep_window(ab, orig_n, -u, 0.85, 1.65, z_base + 1.55, z_base + 2.45,
                               M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], seed=3302, depth=0.18, add_mullion=False)
            uc.add_windows_all_4_sides(ab, c, u, n, hl, hw, z_base + 0.48, eave_h - 0.52, 1, M, seed=3305,
                                       skip_sides=("-n",), reveal_mat_key="WHITE_FRAME", depth=0.18)

            # Bright-white 3-panel right-side patio privacy screen (Sichtschutzwand) between #20 NW pilaster & shed (step_23_shot_3!)
            y_scr = -hw + 0.55
            for pi_s in range(3):
                px_a = -hl - 0.08 - pi_s * 1.24
                px_b = px_a - 1.14
                ab.add_obox(c, u, n, px_b, px_a, y_scr - 0.05, y_scr + 0.05, z_base + 0.15, z_base + 2.26, M["WHITE_FRAME"], uv=1.4, skip_bottom=False)
                ab.add_obox(c, u, n, px_b - 0.05, px_b + 0.01, y_scr - 0.07, y_scr + 0.07, z_base - 0.3, z_base + 2.30, M["ANTHRACITE"], uv=1.0)

            # Open paved driveway apron between #20 and #18 with warm-brick gate pillars (stone caps) & dark-steel yard gate!
            ab.add_obox(c, u, n, hl + 0.05, hl + 8.6, -hw - 4.2, -hw + 2.2, z_base - 0.30, z_base + 0.05, M["DRIVEWAY_CONC"], uv=2.0)
            for gpx in (hl + 0.22, hl + 3.48):
                ab.add_obox(c, u, n, gpx - 0.22, gpx + 0.22, -hw - 2.65, -hw - 2.25, z_base - 0.3, z_base + 1.28, M["BRICK_RED"], uv=1.1, skip_bottom=False)
                ab.add_obox(c, u, n, gpx - 0.26, gpx + 0.26, -hw - 2.69, -hw - 2.21, z_base + 1.26, z_base + 1.36, M["PLINTH"], uv=1.0, skip_bottom=False)
            # Dark steel yard gate with horizontal top/mid/bottom rails, arched pickets & hinges
            for g_rail_z in (z_base + 0.22, z_base + 0.66, z_base + 1.06):
                ab.add_obox(c, u, n, hl + 0.46, hl + 3.24, -hw - 2.48, -hw - 2.42, g_rail_z, g_rail_z + 0.045, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
            for gx_p in np.linspace(hl + 0.48, hl + 3.22, 13):
                gh_p = 1.16 + 0.22 * math.sin(math.pi * (gx_p - (hl + 0.48)) / 2.74)
                ab.add_cyl(c + u * gx_p + n * (-hw - 2.45) + UP * z_base,
                           c + u * gx_p + n * (-hw - 2.45) + UP * (z_base + gh_p), 0.017, 0.017, 5, M["ANTHRACITE"])
            for g_hinge_u in (hl + 0.48, hl + 3.20):
                for g_hinge_z in (z_base + 0.36, z_base + 0.96):
                    ab.add_obox(c + u * g_hinge_u + n * (-hw - 2.42) + UP * g_hinge_z, u, n, -0.045, 0.045, -0.03, 0.04, 0.0, 0.09, M["ALUM_SILL"], uv=1.0, skip_bottom=False)

            sh_wx, sh_wz = 174.5, -301.2
            z_sh = ts.surface_y(sh_wx, sh_wz, mode="max_ground") - ts.anc_y
            sx, sy = uc.w2l_xy(ts, sh_wx, sh_wz)
            sc = Vector((sx, sy, 0.0))
            ab.add_obox(sc, u, n, -1.6, 1.6, -1.25, 1.25, z_sh - 0.8, z_sh + 2.10, M["TIMBER"], uv=2.0)
            uc.add_crafted_gable_roof(ab, sc, u, n, 1.6, 1.25, z_sh + 2.10, z_sh + 2.85, z_sh,
                                      M["ROOF_TERRA"], M["TIMBER"], M["TIMBER"], M["ALUM_SILL"], eave_ov=0.26, gable_ov=0.22, add_downspouts=False)
            collisions.append(uc.make_obb_record("z3_20_fea_house", "building", cx, cz, L, W + 1.6, yaw, ts.anc_y + z_base, ridge_h))
            collisions.append(uc.make_obb_record("z3_20_fea_shed", "shed", sh_wx, sh_wz, 3.2, 2.5, yaw, ts.anc_y + z_sh, 2.85))
            continue

        # ------------------------------------------------------------------
        # HERO 4: #18 FEA — Dark-tiled North Eave + Chimney + Modest 2-Window Dormer,
        #         Crisp White Stucco West Gable facing #20 (step_23_shot_2 & step_23_shot_3!)
        # ------------------------------------------------------------------
        if role == "hero_18_fea_dormer":
            w = wings[0]
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = uc.wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, _, _ = uc.sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = uc.w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            z_base = z_min
            eave_h, ridge_h = 3.55, 7.65
            ab.add_obox(c, u, n, -hl - 0.06, hl + 0.06, -hw - 0.06, hw + 0.06, z_base - SKIRT_DEPTH, z_base + 0.44, M["PLINTH"], uv=2.4)
            ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + 0.44, z_base + eave_h, M["STUCCO_WHITE"], uv=3.0)
            # Dark anthracite slate bargeboards & deep overhanging soffit under gable roof (step_23_shot_3!)
            uc.add_crafted_gable_roof(
                ab, c, u, n, hl + 0.06, hw + 0.06, z_base + eave_h, z_base + ridge_h, z_base,
                M["ROOF_ANTH"], M["STUCCO_WHITE"], M["ANTHRACITE"], M["ALUM_SILL"],
                eave_ov=0.52, gable_ov=0.50, chimney_mat=None,
            )
            # Prominent dark slate/anthracite chimney stack on North roof slope near ridge
            ab.add_obox(c + u * 0.85 + n * (-hw * 0.24), u, n, -0.40, 0.40, -0.40, 0.40,
                        z_base + eave_h + 1.8, z_base + ridge_h + 0.72, M["ANTHRACITE"], uv=1.0)
            # MODEST realistic residential 2-window dark-slate dormer on north roof slope (step_23_shot_2 right!)
            dm_x0, dm_x1 = -3.45, -1.15
            dm_y0, dm_y1 = -hw + 1.05, -1.35
            dm_z0, dm_z1 = z_base + eave_h + 0.85, z_base + eave_h + 2.08
            ab.add_obox(c, u, n, dm_x0, dm_x1, dm_y0, dm_y1, dm_z0, dm_z1, M["SLATE_CLAD"], uv=1.8)
            ab.add_obox(c, u, n, dm_x0 - 0.14, dm_x1 + 0.14, dm_y0 - 0.18, dm_y1 + 0.10, dm_z1, dm_z1 + 0.13, M["ANTHRACITE"], uv=1.2, skip_bottom=False)
            orig_dm = c + n * dm_y0 + u * dm_x1
            for ci in range(2):
                wx0 = 0.24 + ci * 1.02
                uc.add_deep_window(ab, orig_dm, -u, wx0, wx0 + 0.78, dm_z0 + 0.22, dm_z1 - 0.16,
                                   M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"], seed=3400 + ci, depth=0.14, add_mullion=False)
            # Keep #18 West gable corner clean (no grey porch jutting across West corner in step_23_shot_3!)
            ab.add_obox(c, u, n, 0.6, hl - 0.5, -hw - 0.95, -hw, z_base + 2.55, z_base + 2.70, M["ANTHRACITE"], uv=1.5, skip_bottom=False)
            for px_c in (0.85, 3.2, hl - 0.75):
                ab.add_cyl(c + u * px_c + n * (-hw - 0.84) + UP * z_base,
                           c + u * px_c + n * (-hw - 0.84) + UP * (z_base + 2.58), 0.050, 0.050, 6, M["WHITE_FRAME"])
            uc.add_windows_all_4_sides(ab, c, u, n, hl, hw, z_base + 0.46, eave_h - 0.50, 1, M, seed=3410,
                                       skip_sides=("-u",), reveal_mat_key="WHITE_FRAME", depth=0.18)
            # Crisp white West gable (-u facing #20 driveway) with 4 ground-floor windows + 4-window multipane upper group!
            orig_18w = c - u * hl - n * hw
            for wy_g in (1.15, 3.35, 5.55, 7.75):
                if wy_g + 1.15 < W - 0.5:
                    uc.add_multipane_window(ab, orig_18w, n, wy_g, wy_g + 1.15, z_base + 1.25, z_base + 2.40,
                                            M["DARK_WIN_GLASS"], M["ANTHRACITE"], M["ALUM_SILL"], M["STUCCO_WHITE"], depth=0.20, cols=2, rows=2)
            for ux_g in (1.25, 3.55, 5.85, 8.15):
                if ux_g + 1.15 < W - 0.5:
                    uc.add_multipane_window(ab, orig_18w, n, ux_g, ux_g + 1.15, z_base + eave_h + 0.45, z_base + eave_h + 1.75,
                                             M["DARK_WIN_GLASS"], M["ANTHRACITE"], M["ALUM_SILL"], M["STUCCO_WHITE"], depth=0.20, cols=2, rows=2)
            # Decorative brick plinth band along West gable
            ab.add_obox(c, u, n, -hl - 0.04, -hl + 0.04, -hw + 0.12, hw - 0.12, z_base + 0.40, z_base + 1.04, M["BRICK_RED"], uv=1.8, skip_bottom=False)
            # Courtyard rear garage door so GarageDoorSteelDE is actively used in west_heroes GLB!
            p0_g = c + n * (hw + 0.03) - u * 2.6 + UP * (z_base + 0.44)
            p1_g = c + n * (hw + 0.03) + u * 0.0 + UP * (z_base + 0.44)
            ab.add_quad(p0_g, p1_g, p1_g + UP * 2.18, p0_g + UP * 2.18, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"])
            collisions.append(uc.make_obb_record("z3_18_fea_dormer", "building", cx, cz, L, W, yaw, ts.anc_y + z_base, ridge_h))
            continue

        # ------------------------------------------------------------------
        # HERO 5: Stepped 1.5F Dark-Brown Clinker-Brick & Dark-Anthracite Slate Mansard/Gable Row
        #         (#11-#15 FEA / Johannes-Gutenberg-Str., step_32_shot_1 right!)
        # ------------------------------------------------------------------
        if role == "hero_modern_anthracite":
            w = wings[0]
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            is_front_house = (cz < -280.0)  # z3_b_01 closest to FEA (far right edge of step_32_shot_1!)
            if is_front_house:
                # Set corner house back West (max_x ~ 283.4) so only its quiet corner edge peeks at the far-right margin
                # behind the cantilevered street-name sign, matching step_32_shot_1 right edge 1:1!
                cx = cx - 5.20
                L = L - 2.40
            u, n = uc.wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, _, _ = uc.sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = uc.w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            z_base = z_min

            if is_front_house:
                gf_h, up_h = 2.45, 4.60
                ab.add_obox(c, u, n, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.05, z_base - SKIRT_DEPTH, z_base + 0.22, M["PLINTH"], uv=2.4)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + 0.22, z_base + gf_h, M["STUCCO_SAND9"], uv=2.4)
                ab.add_obox(c, u, n, -hl - 0.04, hl + 0.04, -hw - 0.04, hw + 0.04, z_base + gf_h, z_base + up_h, M["DARK_SIDING"], uv=2.4)
                ab.add_obox(c, u, n, -hl - 0.14, hl + 0.14, -hw - 0.14, hw + 0.14, z_base + up_h, z_base + up_h + 0.18, M["ANTHRACITE"], uv=1.6, skip_bottom=False)
                uc.add_windows_all_4_sides(ab, c, u, n, hl, hw, z_base + 0.28, up_h - 0.42, 2, M, seed=3500 + idx * 17,
                                           pitch=3.2, win_w=1.20, win_h=1.25, reveal_mat_key="ANTHRACITE", skip_sides=("+u",), depth=0.18)
                # White-paved driveway cutout south of corner house opening onto footpath!
                ab.add_obox(c, u, n, hl - 1.5, hl + 10.8, hw + 0.15, hw + 3.65, z_base - 0.25, z_base + 0.055, M["DRIVEWAY_CONC"], uv=2.0)
                collisions.append(uc.make_obb_record(f"z3_modern_anth_{idx}", "building", cx, cz, L, W, yaw, ts.anc_y + z_base, up_h + 0.18))
            else:
                # 1.5F muted dark anthracite-taupe cladding + steep dark-anthracite slate roof descending to 1F eave + crisp cream plaster upper gable!
                eave_h = 2.60
                ridge_h = 6.55
                ab.add_obox(c, u, n, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.05, z_base - SKIRT_DEPTH, z_base + 0.22, M["PLINTH"], uv=2.4)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + 0.22, z_base + eave_h, M["BRICK_ANTH"], uv=2.2)
                # Steep dark-anthracite slate gable/mansard roof + prominent dark chimney stack at ridge!
                uc.add_crafted_gable_roof(
                    ab, c, u, n, hl, hw, z_base + eave_h, z_base + ridge_h, z_base,
                    M["ROOF_ANTH"], M["SLATE_CLAD"], M["ANTHRACITE"], M["ALUM_SILL"],
                    eave_ov=0.22, gable_ov=0.18, chimney_mat=M["ANTHRACITE"],
                )
                ab.add_obox(c + u * (-hl + 1.8) + n * 0.25, u, n, -0.35, 0.35, -0.35, 0.35,
                            z_base + ridge_h - 0.7, z_base + ridge_h + 0.72, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
                uc.add_windows_all_4_sides(ab, c, u, n, hl, hw, z_base + 0.26, eave_h - 0.30, 1, M, seed=3500 + idx * 17,
                                           pitch=3.1, win_w=1.22, win_h=1.42, reveal_mat_key="WHITE_FRAME", depth=0.20, skip_sides=("+u",))
                # Custom East footpath elevation (+u): 2 recessed doors/windows in dark cladding + crisp cream-grey plaster GABLE with 2 dark-framed windows!
                orig_e = c + u * hl + n * hw
                for gy in (1.55, 4.65, 7.85):
                    if gy + 1.25 < W - 0.7:
                        is_door = (idx % 2 == 1 and gy < 4.0)
                        uc.add_multipane_window(ab, orig_e, -n, gy, gy + 1.22, z_base + (0.16 if is_door else 0.34), z_base + (2.28 if is_door else 2.28),
                                                M["DARK_WIN_GLASS"], M["WHITE_FRAME"], M["ALUM_SILL"], M["STUCCO_CREAM"], depth=0.22, cols=2, rows=2)
                # Crisp cream/grey plaster triangular gable inlay on East (+u) elevation with 2 dark-framed upper windows!
                z_ge = z_base + eave_h + 0.04
                hw_g = hw * 0.78
                z_gp = z_base + eave_h + (ridge_h - eave_h) * 0.78
                p_gb0 = c + u * (hl + 0.025) - n * hw_g + UP * z_ge
                p_gb1 = c + u * (hl + 0.025) + n * hw_g + UP * z_ge
                p_gp = c + u * (hl + 0.025) + UP * z_gp
                ab.add_tri(p_gb0, p_gp, p_gb1, [(0, 0), (0.5, 1.2), (1.8, 0)], M["STUCCO_CREAM"])
                ab.add_tri(p_gb1, p_gp, p_gb0, [(0, 0), (0.5, 1.2), (1.8, 0)], M["STUCCO_CREAM"])
                for gy_u in (hw - 1.55, hw + 0.25):
                    uc.add_multipane_window(ab, orig_e, -n, gy_u, gy_u + 1.25, z_base + eave_h + 0.46, z_base + eave_h + 1.86,
                                            M["DARK_WIN_GLASS"], M["ANTHRACITE"], M["ALUM_SILL"], M["STUCCO_CREAM"], depth=0.18, cols=2, rows=2)
                # White-paved driveway apron cutout connecting north side of house yard to footpath!
                ab.add_obox(c, u, n, hl - 1.5, hl + 5.3, -hw - 3.35, -hw + 0.25, z_base - 0.25, z_base + 0.055, M["DRIVEWAY_CONC"], uv=2.0)
                collisions.append(uc.make_obb_record(f"z3_modern_anth_{idx}", "building", cx, cz, L, W, yaw, ts.anc_y + z_base, ridge_h))
            continue

        # ------------------------------------------------------------------
        # HERO 6: #9 Friedrich-Ebert-Allee Pin House (step_30.png & step_32_shot_1.png!)
        #   - Boulevard Main Wing (x=307.6..323.2): ROTATED 90 DEG CORRECT (ridge_along_n=False!):
        #       * EAVE (Traufseite) faces NORTH toward FEA: dark anthracite tiled roof slope +
        #         modest hipped dormer over 2 dark-framed upper windows + full-length dark-tiled
        #         ground-floor veranda canopy with gutter & downspout!
        #       * Warm sand-beige GABLE END faces WEST toward camera with 1 small dark window!
        #   - SW Footpath Wing (x=302.3..308.6, z=-288.2..-274.4): crisp white/cream 2F low-eave
        #     volume with tall dark-framed upper windows (ZERO yellow gable, ZERO bulky grey Rolladen!)
        # ------------------------------------------------------------------
        if role == "hero_9_fea_lunette":
            w = wings[0]
            yaw = w["yaw"]
            u, n = uc.wing_basis(yaw)
            z_min, _, _ = uc.sample_wing_z(ts, w["cx"], w["cz"], w["L"], w["W"], yaw)
            z_base = z_min

            # 1. Boulevard Main E-W Wing (cx=320.2, cz=-292.2, L=14.4, W=9.8 -> x=[313.0..327.4], z=[-297.1..-287.3])
            #    x_west=313.0 is >39 deg left of Camera 01 BOTTOM (100% outside footpath FOV!)
            #    while exposing the warm sand-beige West gable + 1 small dark window right behind the tree in compare_01 TOP!
            mcx, mcz, mL, mW = 320.2, -292.2, 14.4, 9.8
            mhl, mhw = mL * 0.5, mW * 0.5
            mlx, mly = uc.w2l_xy(ts, mcx, mcz)
            cm = Vector((mlx, mly, 0.0))
            m_eave, m_ridge = 5.25, 8.62

            ab.add_obox(cm, u, n, -mhl - 0.06, mhl + 0.06, -mhw - 0.06, mhw + 0.06, z_base - SKIRT_DEPTH, z_base + 0.40, M["PLINTH"], uv=2.4)
            main_fm = {
                "-u": M["STUCCO_SAND9"],
                "+u": M["STUCCO_SAND9"],
                "-n": M["STUCCO_CREAM"],
                "+n": M["STUCCO_CREAM"],
            }
            ab.add_obox(cm, u, n, -mhl, mhl, -mhw, mhw, z_base + 0.40, z_base + m_eave, M["STUCCO_CREAM"], uv=3.0, face_mats=main_fm)
            # Crafted E-W gable roof (ridge_along_n=False -> EAVE faces North toward FEA, warm sand-beige GABLE faces West!)
            uc.add_crafted_gable_roof(
                ab, cm, u, n, mhl, mhw, z_base + m_eave, z_base + m_ridge, z_base,
                M["ROOF_ANTH"], M["STUCCO_SAND9"], M["ANTHRACITE"], M["ALUM_SILL"],
                eave_ov=0.55, gable_ov=0.42, ridge_along_n=False, add_downspouts=True, chimney_mat=M["ANTHRACITE"],
            )
            # Multi-pane white-framed German window: ONE upper-right window in West gable (step_30.png!) + 1-story dark-tiled projecting porch roof below
            orig_9w_g = cm - u * mhl - n * mhw
            # Upper-right gable window (right side in camera view = South = -n side)
            uc.add_multipane_window(
                ab, orig_9w_g, n, 0.28, 1.62, z_base + 3.38, z_base + 4.78,
                M["DARK_WIN_GLASS"], M["WHITE_FRAME"], M["ALUM_SILL"], M["STUCCO_SAND9"],
                depth=0.22, cols=2, rows=2,
            )
            # Dark-tiled 1-story projecting porch roof along ground floor of West gable (matches step_30.png!)
            porch_x0, porch_x1 = -0.35, 4.45
            porch_d = 1.95
            p_wall_z = z_base + 2.62
            p_eave_z = z_base + 2.38
            # Porch roof deck tiles sloping West from gable wall
            ab.add_quad(
                cm - u * (mhl + porch_d) + n * (porch_x1 + 0.25) + UP * (p_eave_z + 0.10),
                cm - u * (mhl + porch_d) + n * (porch_x0 - 0.25) + UP * (p_eave_z + 0.10),
                cm - u * mhl + n * (porch_x0 - 0.25) + UP * (p_wall_z + 0.10),
                cm - u * mhl + n * (porch_x1 + 0.25) + UP * (p_wall_z + 0.10),
                [(0, 0), (2.6, 0), (2.6, 1.1), (0, 1.1)], M["ROOF_ANTH"],
            )
            # Porch soffit & fascia beam
            ab.add_quad(
                cm - u * mhl + n * (porch_x1 + 0.25) + UP * p_wall_z,
                cm - u * mhl + n * (porch_x0 - 0.25) + UP * p_wall_z,
                cm - u * (mhl + porch_d) + n * (porch_x0 - 0.25) + UP * p_eave_z,
                cm - u * (mhl + porch_d) + n * (porch_x1 + 0.25) + UP * p_eave_z,
                [(0, 0), (2.6, 0), (2.6, 1.1), (0, 1.1)], M["ANTHRACITE"],
            )
            ab.add_obox(cm - u * (mhl + porch_d + 0.04) + n * (0.5 * (porch_x0 + porch_x1)) + UP * (p_eave_z + 0.02), u, n,
                        -0.05, 0.05, -0.5 * (porch_x1 - porch_x0 + 0.5), 0.5 * (porch_x1 - porch_x0 + 0.5), -0.08, 0.09, M["ANTHRACITE"], uv=1.5, skip_bottom=False)
            # Porch support posts + one ground-floor dark-framed window/door inside porch
            for px_g in (-0.25, 4.35):
                ab.add_cyl(cm - u * (mhl + porch_d - 0.12) + n * px_g + UP * (z_base - 0.3),
                           cm - u * (mhl + porch_d - 0.12) + n * px_g + UP * (p_eave_z - 0.05), 0.075, 0.075, 8, M["WHITE_FRAME"])
            uc.add_multipane_window(
                ab, orig_9w_g, n, 1.55, 2.85, z_base + 0.58, z_base + 2.18,
                M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"], M["STUCCO_SAND9"],
                depth=0.20, cols=2, rows=2,
            )
            # North Eave Facade (-n, facing FEA): 2 dark-framed upper windows under dormer + east upper window
            orig_9n = cm - n * mhw + u * mhl
            for x_nw in (mL - 4.75, mL - 2.35, 3.20):
                uc.add_deep_wood_glass_window(
                    ab, orig_9n, -u, x_nw - 0.65, x_nw + 0.65, z_base + 3.22, z_base + 4.62,
                    M["DARK_WIN_GLASS"], M["WHITE_FRAME"], M["ALUM_SILL"], M["STUCCO_CREAM"],
                    depth=0.20, add_mullion=False,
                )
            for x_gf in (mL - 4.75, mL - 2.20, 3.40, 6.80):
                uc.add_deep_window(
                    ab, orig_9n, -u, x_gf - 0.75, x_gf + 0.75, z_base + 0.65, z_base + 2.38,
                    M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"],
                    seed=3615 + int(x_gf), floor_idx=0, depth=0.18, add_mullion=True,
                )
            # Small dark-tiled dormer on North roof slope above the 2 west upper windows (step_30.png!)
            dm9_x0, dm9_x1 = -mhl + 1.45, -mhl + 5.45
            dm9_y0, dm9_y1 = -mhw + 0.35, -1.55
            dm9_z0, dm9_z1 = z_base + m_eave + 0.15, z_base + m_eave + 1.42
            ab.add_obox(cm, u, n, dm9_x0, dm9_x1, dm9_y0, dm9_y1, dm9_z0, dm9_z1, M["STUCCO_CREAM"], uv=2.0)
            uc.add_crafted_hipped_roof(
                ab, cm + u * (0.5 * (dm9_x0 + dm9_x1)) + n * (0.5 * (dm9_y0 + dm9_y1)),
                u, n, 0.5 * (dm9_x1 - dm9_x0), 0.5 * (dm9_y1 - dm9_y0),
                dm9_z1, dm9_z1 + 0.88, dm9_z0, M["ROOF_ANTH"], M["ANTHRACITE"], M["ALUM_SILL"], eave_ov=0.26, add_downspouts=False,
            )
            orig_dm9 = cm + n * dm9_y0 + u * dm9_x1
            for dmi, dxm in enumerate((0.80, 2.45)):
                uc.add_deep_wood_glass_window(ab, orig_dm9, -u, dxm, dxm + 0.76, dm9_z0 + 0.20, dm9_z1 - 0.15,
                                              M["DARK_WIN_GLASS"], M["ANTHRACITE"], M["ALUM_SILL"], M["STUCCO_CREAM"], depth=0.14)

            # Long dark-tiled ground-floor veranda / porch canopy spanning ENTIRE North facade (step_30.png!)
            por_x0, por_x1, por_d = -mhl - 0.25, mhl - 0.25, 1.08
            ab.add_obox(cm, u, n, por_x0, por_x1, -mhw - por_d, -mhw, z_base + 2.50, z_base + 2.66, M["ANTHRACITE"], uv=2.0, skip_bottom=False)
            vp_fl = cm + u * por_x1 + n * (-mhw - por_d - 0.18) + UP * (z_base + 2.68)
            vp_fr = cm + u * por_x0 + n * (-mhw - por_d - 0.18) + UP * (z_base + 2.68)
            vp_br = cm + u * por_x0 + n * (-mhw) + UP * (z_base + 3.42)
            vp_bl = cm + u * por_x1 + n * (-mhw) + UP * (z_base + 3.42)
            ab.add_quad(
                vp_fl + UP * 0.08, vp_fr + UP * 0.08, vp_br + UP * 0.08, vp_bl + UP * 0.08,
                [(0, 0), ((por_x1 - por_x0) / 2.0, 0), ((por_x1 - por_x0) / 2.0, 1.3), (0, 1.3)], M["ROOF_ANTH"],
            )
            ab.add_quad(vp_fr, vp_fl, vp_bl, vp_br, [(0, 0), (1, 0), (1, 1), (0, 1)], M["ANTHRACITE"])
            ab.add_quad(vp_fl, vp_fr, vp_fr + UP * 0.08, vp_fl + UP * 0.08, [(0, 0), (3, 0), (3, 0.1), (0, 0.1)], M["ANTHRACITE"])
            ab.add_quad(vp_bl, vp_fl, vp_fl + UP * 0.08, vp_bl + UP * 0.08, [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], M["ANTHRACITE"])
            ab.add_quad(vp_fr, vp_br, vp_br + UP * 0.08, vp_fr + UP * 0.08, [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], M["ANTHRACITE"])
            for px_p in np.linspace(por_x0 + 0.45, por_x1 - 0.45, 5):
                ab.add_cyl(cm + u * px_p + n * (-mhw - por_d + 0.15) + UP * (z_base - 0.4),
                           cm + u * px_p + n * (-mhw - por_d + 0.15) + UP * (z_base + 2.56), 0.065, 0.065, 8, M["ANTHRACITE"])
            upk.add_gutter_and_downspout(ab.bm, ab.uv, (vp_fl.x, vp_fl.y), (vp_fr.x, vp_fr.y), z_base + 2.70, z_base, M["ANTHRACITE"], downspout_end=1)

            # 2. SW Footpath Wing (cx=303.6, cz=-283.2, L=6.0, W=12.4 -> x=[300.6..306.6], z=[-289.4..-277.0])
            #    CRITICAL FIX: Gentler ~28 deg pitched roof, semicircular lunette gable window (Halbkreis-Giebelfenster) with radiating dark mullions,
            #    2 upstairs dark-framed windows with half-lowered white Rolladen, and wall-hugging white corner downspout!
            fcx, fcz, fL, fW = 303.6, -283.2, 6.0, 12.4
            fhl, fhw = fL * 0.5, fW * 0.5
            flx, fly = uc.w2l_xy(ts, fcx, fcz)
            cf = Vector((flx, fly, 0.0))
            f_eave, f_ridge = 5.32, 6.94
            ab.add_obox(cf, u, n, -fhl - 0.05, fhl + 0.05, -fhw - 0.05, fhw + 0.05, z_base - SKIRT_DEPTH, z_base + 0.42, M["PLINTH"], uv=2.4)
            ab.add_obox(cf, u, n, -fhl, fhl, -fhw, fhw, z_base + 0.42, z_base + f_eave, M["STUCCO_CREAM"], uv=3.0)
            # Gentler ~28 deg pitched gable roof (ridge North-South, gable faces North + deep overhanging eaves)
            uc.add_crafted_gable_roof(
                ab, cf, u, n, fhl, fhw, z_base + f_eave, z_base + f_ridge, z_base,
                M["ROOF_ANTH"], M["STUCCO_CREAM"], M["ANTHRACITE"], M["ALUM_SILL"],
                eave_ov=0.62, gable_ov=0.46, ridge_along_n=True, add_downspouts=False, chimney_mat=M["ANTHRACITE"],
            )
            # Dark overhanging timber eaves fascia along East (+u) & West (-u) eaves
            for sgn_ev in (-1.0, 1.0):
                ab.add_obox(cf + u * (sgn_ev * (fhl + 0.56)) + UP * (z_base + f_eave - 0.32), u, n, -0.09, 0.09, -fhw - 0.46, fhw + 0.46, -0.08, 0.09, M["ANTHRACITE"], uv=1.6, skip_bottom=False)
            # Crisp white downspout hugging NE corner wall tightly (NOT floating under eave!)
            ds_ne = cf + u * (fhl + 0.08) - n * (fhw + 0.08)
            ab.add_cyl(ds_ne + UP * (z_base - 0.1), ds_ne + UP * (z_base + f_eave + 0.02), 0.048, 0.048, 6, M["WHITE_FRAME"])
            # North gable face (-n, facing footpath camera!): 2 upstairs dark-framed windows with half-lowered white Rolladen + ground-floor windows
            orig_fn = cf - n * fhw + u * fhl
            for fx_w, shf in ((0.76, 0.42), (3.26, 0.34)):
                uc.add_deep_window(
                    ab, orig_fn, -u, fx_w, fx_w + 1.32, z_base + 3.02, z_base + 4.36,
                    M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"],
                    seed=3672 + int(fx_w * 10), floor_idx=1, depth=0.22, add_mullion=True,
                    rolladen_mat=M["ROLLADEN"], shutter_frac=shf,
                )
                uc.add_multipane_window(
                    ab, orig_fn, -u, fx_w, fx_w + 1.32, z_base + 0.68, z_base + 2.36,
                    M["DARK_WIN_GLASS"], M["ANTHRACITE"], M["ALUM_SILL"], M["STUCCO_CREAM"],
                    depth=0.22, cols=2, rows=2,
                )
            # ICONIC SEMICIRCULAR ARCHED LUNETTE GABLE WINDOW (Halbkreis-Giebelfenster) with radiating dark mullions!
            # Anchored strictly at gable centre (orig_fn is the EAST corner, so distance x runs WEST along -u; outward = -n)
            uc_x, uc_z, uc_r = fhl, z_base + f_eave + 0.08, 1.00
            n_spokes = 6
            def wp_lun(xw, y_out, zl):
                return orig_fn - u * xw - n * y_out + UP * zl
            def add_lun_quad(p0, p1, p2, p3, uvs, mat_idx):
                # Ensure outward (+North = -n) winding
                nrm = (p1 - p0).cross(p2 - p0)
                if nrm.dot(-n) < 0.0:
                    p1, p3 = p3, p1
                    uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
                ab.add_quad(p0, p1, p2, p3, uvs, mat_idx)
            angs = [math.pi * (k / float(n_spokes)) for k in range(n_spokes + 1)]
            # Dark glass semicircular fan recessed slightly inside reveal (guaranteed outward -n normal)
            for k_a in range(n_spokes):
                a0, a1 = angs[k_a], angs[k_a + 1]
                p_c = wp_lun(uc_x, 0.028, uc_z + 0.02)
                p_0 = wp_lun(uc_x + uc_r * math.cos(a0), 0.028, uc_z + 0.02 + uc_r * math.sin(a0))
                p_1 = wp_lun(uc_x + uc_r * math.cos(a1), 0.028, uc_z + 0.02 + uc_r * math.sin(a1))
                if (p_0 - p_c).cross(p_1 - p_c).dot(-n) < 0.0:
                    p_0, p_1 = p_1, p_0
                ab.add_tri(p_c, p_0, p_1, [(0, 0), (0.4, 0), (0.2, 0.4)], M["DARK_WIN_GLASS"])
            # Outer semicircular reveal/frame arch ring (proud 11cm outward) + outer cylindrical edge band
            n_arc = 16
            y_rim = 0.115
            for k_a in range(n_arc):
                a0 = math.pi * (k_a / float(n_arc))
                a1 = math.pi * ((k_a + 1) / float(n_arc))
                for r_in, r_out, mat_arc in [(uc_r, uc_r + 0.14, M["ANTHRACITE"]), (uc_r + 0.14, uc_r + 0.19, M["STUCCO_CREAM"])]:
                    q0 = wp_lun(uc_x + r_in * math.cos(a0), y_rim, uc_z + r_in * math.sin(a0))
                    q1 = wp_lun(uc_x + r_out * math.cos(a0), y_rim, uc_z + r_out * math.sin(a0))
                    q2 = wp_lun(uc_x + r_out * math.cos(a1), y_rim, uc_z + r_out * math.sin(a1))
                    q3 = wp_lun(uc_x + r_in * math.cos(a1), y_rim, uc_z + r_in * math.sin(a1))
                    add_lun_quad(q0, q1, q2, q3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_arc)
                # Inner reveal cheek ring from glass plane (0.028) to frame front (y_rim)
                for r_c, mat_c in [(uc_r, M["ANTHRACITE"])]:
                    c0 = wp_lun(uc_x + r_c * math.cos(a0), 0.028, uc_z + r_c * math.sin(a0))
                    c1 = wp_lun(uc_x + r_c * math.cos(a0), y_rim, uc_z + r_c * math.sin(a0))
                    c2 = wp_lun(uc_x + r_c * math.cos(a1), y_rim, uc_z + r_c * math.sin(a1))
                    c3 = wp_lun(uc_x + r_c * math.cos(a1), 0.028, uc_z + r_c * math.sin(a1))
                    add_lun_quad(c0, c3, c2, c1, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_c)
                # Outer frame return band from wall face (0.0) to rim (y_rim)
                r_o = uc_r + 0.19
                o0 = wp_lun(uc_x + r_o * math.cos(a0), 0.0, uc_z + r_o * math.sin(a0))
                o1 = wp_lun(uc_x + r_o * math.cos(a0), y_rim, uc_z + r_o * math.sin(a0))
                o2 = wp_lun(uc_x + r_o * math.cos(a1), y_rim, uc_z + r_o * math.sin(a1))
                o3 = wp_lun(uc_x + r_o * math.cos(a1), 0.0, uc_z + r_o * math.sin(a1))
                add_lun_quad(o0, o3, o2, o1, [(0, 0), (0.2, 0), (0.2, 0.2), (0, 0.2)], M["STUCCO_CREAM"])
            # Horizontal sill at base of lunette (proud slightly outward)
            c_sill = orig_fn - u * uc_x - n * 0.055 + UP * (uc_z - 0.02)
            ab.add_obox(c_sill, u, n, -uc_r - 0.16, uc_r + 0.16, -0.075, 0.075, -0.04, 0.025, M["ALUM_SILL"], uv=1.0, skip_bottom=False)
            # 3D radiating dark mullion spokes + inner half-ring bar inside the lunette (flush in front of glass, behind rim)
            ym_lun = 0.095
            for k_s in range(n_spokes + 1):
                a_s = angs[k_s]
                p_in = wp_lun(uc_x + 0.08 * math.cos(a_s), ym_lun, uc_z + 0.02 + 0.08 * math.sin(a_s))
                p_out = wp_lun(uc_x + uc_r * math.cos(a_s), ym_lun, uc_z + 0.02 + uc_r * math.sin(a_s))
                ab.add_cyl(p_in, p_out, 0.028, 0.024, 6, M["ANTHRACITE"])
            # Half-circle hub boss at center
            ab.add_cyl(wp_lun(uc_x, 0.028, uc_z + 0.06), wp_lun(uc_x, ym_lun, uc_z + 0.06), 0.105, 0.105, 8, M["ANTHRACITE"])
            # Inner concentric arch rib at r=0.54m
            for k_a in range(8):
                a0 = math.pi * (k_a / 8.0)
                a1 = math.pi * ((k_a + 1) / 8.0)
                p0_r = wp_lun(uc_x + 0.54 * math.cos(a0), ym_lun, uc_z + 0.02 + 0.54 * math.sin(a0))
                p1_r = wp_lun(uc_x + 0.54 * math.cos(a1), ym_lun, uc_z + 0.02 + 0.54 * math.sin(a1))
                ab.add_cyl(p0_r, p1_r, 0.020, 0.020, 5, M["ANTHRACITE"])
            # East side face (+u, footpath-facing!): 2 floors x 3 crisp dark-framed windows clearly visible along footpath lane
            orig_fe = cf + u * fhl + n * fhw
            for fy_w in (1.45, 4.35, 7.25, 10.15):
                if fy_w + 1.25 < fW - 0.5:
                    uc.add_multipane_window(
                        ab, orig_fe, -n, fy_w, fy_w + 1.25, z_base + 3.12, z_base + 4.72,
                        M["DARK_WIN_GLASS"], M["ANTHRACITE"], M["ALUM_SILL"], M["STUCCO_CREAM"],
                        depth=0.22, cols=2, rows=2,
                    )
                    uc.add_multipane_window(
                        ab, orig_fe, -n, fy_w, fy_w + 1.25, z_base + 0.72, z_base + 2.38,
                        M["DARK_WIN_GLASS"], M["ANTHRACITE"], M["ALUM_SILL"], M["STUCCO_CREAM"],
                        depth=0.22, cols=2, rows=2,
                    )
            uc.add_windows_all_4_sides(
                ab, cf, u, n, fhl, fhw, z_base + 0.42, f_eave - 0.48, 2, M, seed=3670,
                pitch=3.2, win_w=1.35, win_h=1.42, reveal_mat_key="ANTHRACITE", skip_sides=("-n", "+u", "-u"), depth=0.18,
            )
            collisions.append(uc.make_obb_record("z3_9_fea_main", "building", mcx, mcz, mL, mW + 1.8, yaw, ts.anc_y + z_base, m_ridge))
            collisions.append(uc.make_obb_record("z3_9_fea_sw", "building", fcx, fcz, fL, fW, yaw, ts.anc_y + z_base, f_ridge))
            continue

        # ------------------------------------------------------------------
        # HERO 7: Kieferorthopaedie am Stadtpark (#26)
        # ------------------------------------------------------------------
        if role == "hero_kieferorthopaedie":
            for wi, w in enumerate(wings):
                cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
                u, n = uc.wing_basis(yaw)
                hl, hw = L * 0.5, W * 0.5
                z_min, _, _ = uc.sample_wing_z(ts, cx, cz, L, W, yaw)
                lx, ly = uc.w2l_xy(ts, cx, cz)
                c = Vector((lx, ly, 0.0))
                z_base = z_min
                eave_h = 6.15 if wi < 2 else 5.60
                ridge_h = eave_h + min(3.4, max(2.2, W * 0.42))
                ab.add_obox(c, u, n, -hl - 0.05, hl + 0.05, -hw - 0.05, hw + 0.05, z_base - SKIRT_DEPTH, z_base + 0.42, M["PLINTH"], uv=2.4)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + 0.42, z_base + eave_h,
                            M["STUCCO_CREAM"] if wi % 2 == 0 else M["STUCCO_WHITE"], uv=3.2)
                # Architectural spandrel band between clinical floors (uses SpandrelPanelDE in west_heroes GLB!)
                if wi == 0:
                    ab.add_obox(c, u, n, -hl + 1.2, hl - 1.2, -hw - 0.03, hw + 0.03, z_base + 2.85, z_base + 3.22, M["SPANDREL"], uv=2.0, skip_bottom=False)
                uc.add_crafted_hipped_roof(ab, c, u, n, hl, hw, z_base + eave_h, z_base + ridge_h, z_base,
                                           M["ROOF_ANTH"], M["ANTHRACITE"], M["ALUM_SILL"])
                uc.add_windows_all_4_sides(ab, c, u, n, hl, hw, z_base + 0.48, eave_h - 0.52, 2, M, seed=3700 + wi * 19,
                                           reveal_mat_key="WHITE_FRAME", depth=0.18)
                collisions.append(uc.make_obb_record(f"z3_kieferortho_w{wi}", "building", cx, cz, L, W, yaw, ts.anc_y + z_base, ridge_h))
            continue

    # ------------------------------------------------------------------
    # RED CLAY TENNIS COURT (x=[400.5..418.5], z=[-282.5..-246.5], step_13_shot_1!)
    # ------------------------------------------------------------------
    tc_x0, tc_x1, tc_z0, tc_z1 = 400.5, 418.5, -282.5, -246.5
    tc_samples = [ts.surface_y(sx, sz) for sx in np.linspace(tc_x0, tc_x1, 5) for sz in np.linspace(tc_z0, tc_z1, 7)]
    tc_z = max(tc_samples) - ts.anc_y + 0.14
    lx0, ly0 = uc.w2l_xy(ts, tc_x0, tc_z1)  # SW
    lx1, ly1 = uc.w2l_xy(ts, tc_x1, tc_z0)  # NE
    ab.add_obox(Vector((0.5 * (lx0 + lx1), 0.5 * (ly0 + ly1), 0.0)), Vector((1, 0, 0)), Vector((0, -1, 0)),
                -0.5 * (tc_x1 - tc_x0), 0.5 * (tc_x1 - tc_x0), -0.5 * (tc_z1 - tc_z0), 0.5 * (tc_z1 - tc_z0),
                tc_z - 1.50, tc_z, M["PLINTH"], uv=2.4, skip_top=True)
    ab.add_quad(
        Vector((lx0, ly0, tc_z)), Vector((lx1, ly0, tc_z)),
        Vector((lx1, ly1, tc_z)), Vector((lx0, ly1, tc_z)),
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], M["TENNIS_CLAY"],
    )
    # 3D Tennis Net across center (posts + white top tape + net body)
    ymid = 0.5 * (ly0 + ly1)
    ab.add_cyl(Vector((lx0 + 2.2, ymid, tc_z)), Vector((lx0 + 2.2, ymid, tc_z + 1.08)), 0.045, 0.045, 8, M["FENCE_GREEN"])
    ab.add_cyl(Vector((lx1 - 2.2, ymid, tc_z)), Vector((lx1 - 2.2, ymid, tc_z + 1.08)), 0.045, 0.045, 8, M["FENCE_GREEN"])
    ab.add_obox(Vector((0.5 * (lx0 + lx1), ymid, tc_z)), Vector((1, 0, 0)), Vector((0, -1, 0)),
                -6.7, 6.7, -0.025, 0.025, 0.96, 1.05, M["NET_WHITE"], uv=1.0, skip_bottom=False)
    ab.add_obox(Vector((0.5 * (lx0 + lx1), ymid, tc_z)), Vector((1, 0, 0)), Vector((0, -1, 0)),
                -6.7, 6.7, -0.012, 0.012, 0.04, 0.96, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
    # 3.2m Green tubular steel perimeter fence around court
    fence_pts = [(lx0, ly0), (lx1, ly0), (lx1, ly1), (lx0, ly1)]
    for fi in range(4):
        pA, pB = fence_pts[fi], fence_pts[(fi + 1) % 4]
        seg_L = math.hypot(pB[0] - pA[0], pB[1] - pA[1])
        n_p = max(2, int(round(seg_L / 3.2)))
        for k in range(n_p):
            t = k / float(n_p)
            px = pA[0] + (pB[0] - pA[0]) * t
            py = pA[1] + (pB[1] - pA[1]) * t
            ab.add_cyl(Vector((px, py, tc_z)), Vector((px, py, tc_z + 3.20)), 0.038, 0.038, 6, M["FENCE_GREEN"])
        for hz in (0.15, 1.60, 3.15):
            ab.add_cyl(Vector((pA[0], pA[1], tc_z + hz)), Vector((pB[0], pB[1], tc_z + hz)), 0.024, 0.024, 5, M["FENCE_GREEN"])
    collisions.append(uc.make_obb_record("z3_tennis_court", "court", 0.5 * (tc_x0 + tc_x1), 0.5 * (tc_z0 + tc_z1),
                                         tc_x1 - tc_x0, tc_z1 - tc_z0, 0.0, ts.anc_y + tc_z, 3.20))

    return uc.export_uf2_glb("uf2_fea_west_heroes", ab, mats, {"buildings": b_count})


# ==============================================================================
# GLB 2: WEST RESIDENTIAL & GARAGES (uf2_fea_west_residential.glb)
# ==============================================================================
def build_west_residential(data, collisions):
    print("\n=== Building GLB 2: uf2_fea_west_residential ===")
    uc.clear_scene()
    anc_x, anc_z = 280.0, -230.0
    ts = fsu.FSBSurfaceSampler(uc.TILES, anc_x, anc_z, roi=(145.0, 480.0, -320.0, -165.0), cell_size=4.0)
    mats, M = create_west_residential_materials()
    ab = uc.ArchBuilder()

    res_bldgs = [b for b in data["buildings"] if b["group"] == "west" and b["role"] not in HERO_ROLES]
    stucco_cycle = [M["STUCCO_WHITE"], M["STUCCO_CREAM"], M["STUCCO_SAND"], M["STUCCO_OCHRE"]]
    roof_cycle = [M["ROOF_ANTH"], M["ROOF_TERRA"], M["ROOF_ANTH"], M["ROOF_BROWN"]]
    b_count = 0
    g_count = 0

    for idx, b in enumerate(res_bldgs):
        role = b["role"]
        wings = b["wings"]

        if role == "garage_or_shed":
            g_count += 1
            w = wings[0]
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = uc.wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, _, _ = uc.sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = uc.w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            gh = 2.88
            ab.add_obox(c, u, n, -hl - 0.04, hl + 0.04, -hw - 0.04, hw + 0.04, z_min - SKIRT_DEPTH, z_min + 0.16, M["PLINTH"], uv=2.0)
            ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_min + 0.16, z_min + gh, M["STUCCO_WHITE"], uv=2.8)
            ab.add_obox(c, u, n, -hl - 0.09, hl + 0.09, -hw - 0.09, hw + 0.09, z_min + gh, z_min + gh + 0.22, M["ANTHRACITE"], uv=1.8, skip_bottom=False)
            n_doors = 2 if L >= 5.6 else 1
            dw = min(2.45, (L - 0.8) / n_doors - 0.25)
            for di in range(n_doors):
                xc = -hl + (L / n_doors) * (di + 0.5)
                # Recessed garage door frame + ribbed steel door (GarageDoorSteelDE, 0 emission!)
                ab.add_obox(c + u * xc - n * hw + UP * (z_min + 0.10), u, n,
                            -dw * 0.5 - 0.08, dw * 0.5 + 0.08, -0.09, 0.02, 0.0, 2.24, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
                p0 = c - n * (hw + 0.03) + u * (xc + dw * 0.5) + UP * (z_min + 0.12)
                p1 = c - n * (hw + 0.03) + u * (xc - dw * 0.5) + UP * (z_min + 0.12)
                ab.add_quad(p0, p1, p1 + UP * 2.16, p0 + UP * 2.16, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GARAGE_DOOR"])
            collisions.append(uc.make_obb_record(f"z3_garage_{idx}", "garage", cx, cz, L, W, yaw, ts.anc_y + z_min, gh + 0.22))
            continue

        b_count += 1
        wmat = stucco_cycle[idx % len(stucco_cycle)]
        rmat = roof_cycle[(idx * 3 + 1) % len(roof_cycle)]
        for wi, w in enumerate(wings):
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = uc.wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, _, _ = uc.sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = uc.w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            nf = 2 if w["h_tot"] >= 7.2 else 1
            eave_h = 3.58 if nf == 1 else 6.10
            ridge_h = eave_h + min(3.65, max(2.25, min(L, W) * 0.35))
            ab.add_obox(c, u, n, -hl - 0.06, hl + 0.06, -hw - 0.06, hw + 0.06, z_min - SKIRT_DEPTH, z_min + 0.44, M["PLINTH"], uv=2.4)
            ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_min + 0.44, z_min + eave_h, wmat, uv=3.2)
            if (idx + wi) % 3 == 0:
                uc.add_crafted_hipped_roof(ab, c, u, n, hl, hw, z_min + eave_h, z_min + ridge_h, z_min,
                                           rmat, M["ANTHRACITE"], M["ALUM_SILL"], eave_ov=0.48)
            else:
                uc.add_crafted_gable_roof(ab, c, u, n, hl, hw, z_min + eave_h, z_min + ridge_h, z_min,
                                          rmat, wmat, M["ANTHRACITE"], M["ALUM_SILL"],
                                          eave_ov=0.48, gable_ov=0.38, chimney_mat=(M["BRICK_CHIM"] if wi == 0 else None))
            uc.add_windows_all_4_sides(
                ab, c, u, n, hl, hw, z_min + 0.48, eave_h - 0.52, nf, M, seed=3800 + idx * 23 + wi * 7,
                pitch=3.20, win_w=1.35, win_h=1.36, reveal_mat_key="WHITE_FRAME",
                add_rolladen=(wi == 0 and idx % 2 == 0), rolladen_mat_key="ROLLADEN", depth=0.16,
            )
            if wi == 0 and L >= 9.0:
                uc.add_german_entrance(ab, c - n * hw + u * hl, -u, hl, z_min + 0.44, 1.15, 2.15, M, canopy=True, steps=2)
            if nf == 2 and wi == 0:
                # Subtle dark basement/stairwell spandrel trim so SpandrelPanelDE is present in west_residential GLB!
                ab.add_obox(c, u, n, -1.2, 1.2, hw - 0.02, hw + 0.03, z_min + 2.95, z_min + 3.25, M["SPANDREL"], uv=1.0, skip_bottom=False)
            collisions.append(uc.make_obb_record(f"z3_res_{idx}_w{wi}", "building", cx, cz, L, W, yaw, ts.anc_y + z_min, ridge_h))

    return uc.export_uf2_glb("uf2_fea_west_residential", ab, mats, {"buildings": b_count, "garages": g_count})


def main():
    with open(uc.Z3_DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    colls = []
    r1 = build_west_heroes(data, colls)
    r2 = build_west_residential(data, colls)
    out_p = os.path.join(uc.EXPORT_DIR, "west_summary.json")
    with open(out_p, "w", encoding="utf-8") as f:
        json.dump({"glbs": [r1, r2], "collisions": colls}, f, indent=2, ensure_ascii=True)
    print("Wrote west summary ->", out_p)


if __name__ == "__main__":
    main()
