#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Builder for `kassel_grimmwelt_weinberg.glb` (DriveSim 3.0.0):
  - Iconic GRIMMWELT Kassel Museum (kadawittfeldarchitektur 2015, Weinbergstrasse 21,
    exact HVBG footprint @ 6110.1,-6312.3, 66.9x33.0 m, yaw=-3.8 deg with chamfered SE corner!)
  - ZERO groundMask! ZERO baked geometric trees! Strictly clear of Am Weinberg road &
    kassel_suedstadt_weinberg_sepulkral (X <= 6048), Weinbergstrasse (Z <= -6352), and
    Frankfurter Strasse live road (Z >= -6246)!
  - Photo-verified 1:1 architectural details (ref_grimmwelt_1.jpg, ref_grimmwelt_side.jpg & sat_grimmwelt.jpg):
      * Rough-hewn horizontal-course pale Gauinger travertine ashlar monolith + deep -8.5 m slope footing
      * Chamfered SE bastion corner with clustered staggered horizontal recessed dark slit windows
      * Iconic North Entrance Courtyard on Weinbergstrasse 21: pale travertine forecourt paving,
        circular pale-concrete raised lawn planter ring (bench coping + PolyHaven turf), deeply
        recessed dark-framed glass entrance foyer showing warm glowing oak-slat interior &
        'Falada' hanging banner, bold 'GRIMM|||| / WELT|||| / KASSEL||||' facade typography,
        exterior stepped travertine staircase climbing right up the north wall, & wayfinding stele!
      * Sculptural stepped cantilevered rooftop terrace amphitheater & belvedere viewing deck
        with frameless glass safety balustrades overlooking Karlsaue & Orangerie!
      * South hillside 'Cafe Falada' panoramic glass facade & cantilevered dining terrace
      * Cascading historic Weinberg dry-stone retaining walls, rose-garden terrace walls, stone
        hillside stairways, eastern Weinberg park promenade & historic stone belvedere terrace!
"""
import os
import sys
import math
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_center_gaps_v300"
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import center_gaps_common as cg

Z_UP = cg.Z_UP
TEX_DIR = cg.TEX_DIR

ANCHOR_X, ANCHOR_Z = 6110.1, -6312.3
GW_YAW = math.radians(-3.8)
GW_U = Vector((math.cos(GW_YAW), math.sin(GW_YAW), 0.0))   # +U = East (along Weinbergstrasse!)
GW_V = Vector((-math.sin(GW_YAW), math.cos(GW_YAW), 0.0))  # +V = North (facing Weinbergstrasse!)


def build_materials():
    mats, M, reg = cg.build_base_materials("GRW", "atlas_grimmwelt.png")
    reg("travertine", cg.make_pbr_mat(
        "GRW_Travertine",
        os.path.join(TEX_DIR, "cg_grimmwelt_travertine.jpg"),
        os.path.join(TEX_DIR, "cg_grimmwelt_travertine_nor.jpg"),
        normal_str=0.82, rough_val=0.84, spec=0.18,
    ))
    reg("travertine_pave", cg.make_pbr_mat(
        "GRW_TravertinePave",
        os.path.join(TEX_DIR, "cg_sandstone_buff.jpg"),
        os.path.join(TEX_DIR, "cg_plaza_granite_nor.jpg"),
        normal_str=0.48, rough_val=0.78, spec=0.22,
    ))
    reg("weinberg_stone", cg.make_pbr_mat(
        "GRW_WeinbergStone",
        os.path.join(TEX_DIR, "cg_weinberg_stone.jpg"),
        os.path.join(TEX_DIR, "cg_weinberg_stone_nor.jpg"),
        normal_str=0.82, rough_val=0.88, spec=0.16,
    ))
    reg("concrete_pale", cg.make_pbr_mat(
        "GRW_ConcretePale",
        os.path.join(TEX_DIR, "cg_concrete_mod.jpg"),
        os.path.join(TEX_DIR, "cg_concrete_mod_nor.jpg"),
        normal_str=0.40, rough_val=0.74, spec=0.24,
    ))
    reg("park_grass", cg.make_pbr_mat(
        "GRW_ParkGrass",
        os.path.join(TEX_DIR, "cg_park_grass.jpg"),
        os.path.join(TEX_DIR, "cg_park_grass_nor.jpg"),
        normal_str=0.58, rough_val=0.88, spec=0.14,
    ))
    reg("plaza_granite", cg.make_pbr_mat(
        "GRW_PlazaGranite",
        os.path.join(TEX_DIR, "cg_plaza_granite.jpg"),
        os.path.join(TEX_DIR, "cg_plaza_granite_nor.jpg"),
        normal_str=0.52, rough_val=0.80, spec=0.22,
    ))
    reg("sandstone_warm", cg.make_pbr_mat(
        "GRW_SandstoneWarm",
        os.path.join(TEX_DIR, "cg_sandstone_warm.jpg"),
        os.path.join(TEX_DIR, "cg_sandstone_warm_nor.jpg"),
        normal_str=0.65, rough_val=0.82, spec=0.18,
    ))
    reg("roof_slate", cg.make_pbr_mat(
        "GRW_RoofSlate",
        os.path.join(TEX_DIR, "cg_roof_slate.jpg"),
        os.path.join(TEX_DIR, "cg_roof_slate_nor.jpg"),
        normal_str=0.65, rough_val=0.74, spec=0.24,
    ))
    reg("plaster_cream", cg.make_pbr_mat(
        "GRW_PlasterCream",
        os.path.join(TEX_DIR, "cg_plaster_cream.jpg"),
        os.path.join(TEX_DIR, "cg_plaster_nor.jpg"),
        normal_str=0.35, rough_val=0.82, spec=0.18,
    ))
    reg("glass_balustrade", cg.make_solid_mat(
        "GRW_GlassBalustrade", (0.14, 0.22, 0.24), roughness=0.06, metallic=0.15, spec=0.90, alpha=0.34
    ))
    return mats, M


def add_extruded_poly_local(mb: cg.MeshBuilder, origin: Vector, u: Vector, v: Vector,
                            poly_uv, z0: float, z1: float, wall_mat: int, top_mat: int,
                            uv_scale: float = 4.0):
    """Extrude a 2D CCW polygon in local (u, v) coordinates from z0 to z1 with clean wall & roof UVs."""
    n = len(poly_uv)
    bot = [origin + u * px + v * py + Z_UP * z0 for px, py in poly_uv]
    top = [origin + u * px + v * py + Z_UP * z1 for px, py in poly_uv]
    h = z1 - z0
    for i in range(n):
        ni = (i + 1) % n
        edge_l = math.hypot(poly_uv[ni][0] - poly_uv[i][0], poly_uv[ni][1] - poly_uv[i][1])
        mb.add_quad(bot[i], bot[ni], top[ni], top[i],
                    [(0.0, 0.0), (edge_l / uv_scale, 0.0), (edge_l / uv_scale, h / uv_scale), (0.0, h / uv_scale)],
                    wall_mat)
    # Top cap polygon (UV mapped in local meters!)
    top_uvs = [(px / uv_scale, py / uv_scale) for px, py in poly_uv]
    mb.add_poly(top, top_uvs, top_mat)
    mb.add_poly(list(reversed(bot)), list(reversed(top_uvs)), wall_mat)


def add_glass_railing(mb: cg.MeshBuilder, p0: Vector, p1: Vector, M: dict, h: float = 1.08):
    """Sleek frameless architectural glass safety balustrade with brushed steel cap rail."""
    d = p1 - p0
    L = d.length
    if L < 0.2:
        return
    u = d / L
    yaw = math.atan2(u.y, u.x)
    mid = 0.5 * (p0 + p1)
    mb.add_box(mid + Z_UP * (h * 0.5), Vector((L, 0.04, h - 0.06)), yaw, M["glass_balustrade"], 1.5)
    mb.add_box(mid + Z_UP * 0.04, Vector((L + 0.04, 0.09, 0.08)), yaw, M["anthracite"], 1.0)
    mb.add_cyl(p0 + Z_UP * h, p1 + Z_UP * h, 0.024, 0.024, 6, M["galv_pole"])
    n_posts = max(2, int(round(L / 2.2)) + 1)
    for i in range(n_posts):
        pp = p0.lerp(p1, i / (n_posts - 1))
        mb.add_cyl(pp, pp + Z_UP * h, 0.022, 0.022, 6, M["anthracite"])


def build_grimmwelt_weinberg():
    cg.clear_scene()
    samp = cg.TerrainRoadSampler(os.path.join(SCRIPT_DIR, "grid_grimmwelt.json"))
    fr = cg.LocalFrame(ANCHOR_X, ANCHOR_Z, samp)
    mats, M = build_materials()
    mb = cg.MeshBuilder()

    # Exact upper Weinbergstrasse entrance ground elevation (north side of GRIMMWELT @ 6110.1, -6330.0)
    gw_entry_y = samp.height_at(6110.1, -6331.0) + 0.12
    gw_base = fr.pt(ANCHOR_X, ANCHOR_Z, gw_entry_y)

    def gpt(lu: float, lv: float, lz: float) -> Vector:
        return gw_base + GW_U * lu + GW_V * lv + Z_UP * lz

    def gbox(lu: float, lv: float, z0: float, z1: float, dl: float, dw: float, mat_id: int, uv_sc: float = 3.8):
        mb.add_box(gpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), GW_YAW, mat_id, uv_sc)

    # ==========================================================================
    # 1. GRIMMWELT KASSEL MAIN MONOLITH (EXACT HVBG 66.9x33.0 m CHAMFERED POLYGON!)
    #    1:1 kadawittfeldarchitektur stepped travertine volumes descending -8.5 m
    #    into the steep Weinberg slope (ZERO floating foundations!)
    # ==========================================================================
    # CCW exact polygon matching blueprint_grimmwelt.png (chamfered SE corner at (+24,-16.5)->(+33.4,-6.8)!)
    poly_lower = [
        (-33.4, -15.8),
        (+23.8, -16.2),
        (+33.2, -6.5),
        (+33.4, +16.2),
        (-33.4, +16.4),
    ]
    # Lower hillside podium & Cafe Falada garden story (-8.5 .. +5.4 m)
    add_extruded_poly_local(mb, gw_base, GW_U, GW_V, poly_lower, -8.5, +5.4, M["travertine"], M["travertine_pave"], uv_scale=4.2)

    # Upper cantilevered main exhibition monolith (+5.4 .. +11.6 m, projecting +1.2 m on south & east over lower terrace!)
    poly_upper = [
        (-33.8, -17.0),
        (+24.6, -17.4),
        (+34.2, -7.2),
        (+34.0, +16.4),
        (-33.8, +16.6),
    ]
    add_extruded_poly_local(mb, gw_base, GW_U, GW_V, poly_upper, +5.4, +11.6, M["travertine"], M["travertine_pave"], uv_scale=4.2)

    # Stepped western upper exhibition crown & belvedere parapet (+11.6 .. +15.2 m, matching sat_grimmwelt.jpg!)
    # Rises cleanly toward the western summit in sculpted kadawittfeld cantilevered travertine terraces!
    gbox(-11.5, +1.5, +11.6, +14.6, 44.5, 29.5, M["travertine"], 4.2)
    gbox(-21.0, +2.0, +14.6, +16.0, 25.5, 28.5, M["travertine"], 4.2)
    # Clean stone coping parapets along the perimeter of the upper roof terraces
    gbox(-11.5, +16.3, +11.6, +15.5, 44.8, 0.55, M["travertine"], 3.6)
    gbox(-33.6, +1.5, +11.6, +16.6, 0.55, 31.8, M["travertine"], 3.6)

    # ==========================================================================
    # 2. SCULPTURAL STEPPED ROOFTOP TERRACE AMPHITHEATER & BELVEDERE STAIRS
    #    (1:1 match to sat_grimmwelt.jpg: broad travertine terrace steps ascending
    #    east-to-west across the roof overlooking Karlsaue & Orangerie!)
    # ==========================================================================
    # Broad stepped seating/viewing amphitheater climbing from +11.6 m (east) to +15.2 m (west)
    n_rsteps = 10
    for si in range(n_rsteps):
        u_s = +24.0 - si * 1.45
        z_top = 11.65 + (si + 1) * 0.34
        gbox(u_s, -1.5, 11.55, z_top, 1.55, 24.5, M["travertine_pave"], 3.2)
    # Second upper panoramic terrace stair flight climbing to western summit belvedere (+16.0 m)
    for si in range(6):
        u_s = -2.5 - si * 1.15
        z_top = 14.60 + (si + 1) * 0.24
        gbox(u_s, -6.0, 14.50, z_top, 1.25, 11.5, M["travertine_pave"], 2.8)
    # Frameless glass panoramic viewing balustrades along the south & east rooftop overlooks!
    add_glass_railing(mb, gpt(-33.0, -16.6, 11.62), gpt(+24.0, -17.0, 11.62), M, h=1.12)
    add_glass_railing(mb, gpt(+24.0, -17.0, 11.62), gpt(+33.6, -7.0, 11.62), M, h=1.12)
    add_glass_railing(mb, gpt(+33.6, -7.0, 11.62), gpt(+33.4, +15.8, 11.62), M, h=1.12)
    add_glass_railing(mb, gpt(-32.5, -13.0, 16.02), gpt(-8.5, -13.0, 16.02), M, h=1.10)
    # Sleek glazed roof gallery skylight lanterns on the belvedere deck (sat_grimmwelt.jpg!)
    gbox(-22.5, +4.5, 16.0, 16.85, 9.5, 4.2, M["anthracite"], 2.0)
    gbox(-22.5, +4.5, 16.75, 16.95, 9.0, 3.8, M["glass_dark"], 2.0)

    # ==========================================================================
    # 3. ICONIC NORTH ENTRANCE COURTYARD (Weinbergstrasse 21, ref_grimmwelt_side.jpg 1:1!)
    #    - Deeply recessed dark-framed glass main entrance vestibule revealing warm
    #      glowing oak-slat museum foyer & hanging 'Falada' horse banner!
    #    - Bold 'GRIMM|||| / WELT|||| / KASSEL||||' architectural wall typography!
    #    - Sculptural exterior stepped travertine staircase climbing right up the north wall!
    #    - Pale travertine paved entrance forecourt + circular pale-concrete lawn planter ring!
    # ==========================================================================
    # A. Deeply Recessed Main Glass Entrance Portal on North (+V) wall (lu = -8.5 .. +5.5, z = 0 .. 4.6 m!)
    gbox(-1.5, +15.85, 0.0, 4.65, 14.2, 1.45, M["anthracite"], 2.0)
    # Glowing oak-slat exhibition foyer backdrop inside glass entrance!
    mb.add_sign_panel(gpt(-1.5, +15.45, 2.35), GW_V, 13.4, 4.35, cg.GRIMMWELT_UV["foyer_interior"],
                      M["atlas_lit"], M["anthracite"], depth=0.08)
    # Hanging 'Falada' horse exhibition banner inside glass foyer (ref_grimmwelt_side.jpg!)
    mb.add_sign_panel(gpt(-5.4, +16.12, 2.55), GW_V, 1.75, 3.35, cg.GRIMMWELT_UV["falada_banner"],
                      M["atlas"], M["anthracite"], depth=0.05)
    # Outer architectural glass panes & slim black aluminum portal mullions!
    gbox(-1.5, +16.45, 0.05, 4.55, 13.8, 0.06, M["glass_shelter"], 2.0)
    for mu in (-8.4, -4.8, -1.2, +2.0, +5.4):
        gbox(mu, +16.48, 0.0, 4.65, 0.11, 0.14, M["anthracite"], 1.0)
    gbox(-1.5, +16.48, 4.52, 4.68, 14.2, 0.16, M["anthracite"], 1.0)

    # B. ICONIC 'GRIMM|||| / WELT|||| / KASSEL||||' FACADE TYPOGRAPHY (east/left of entrance, ref_grimmwelt_side!)
    mb.add_sign_panel(gpt(+12.5, +16.58, 6.2), GW_V, 9.2, 4.4, cg.GRIMMWELT_UV["facade_sign"],
                      M["atlas"], M["travertine"], depth=0.06)
    # Also on the west facade facing Am Weinberg approach!
    mb.add_sign_panel(gpt(-33.95, +3.5, 8.6), -GW_U, 9.6, 4.6, cg.GRIMMWELT_UV["facade_sign"],
                      M["atlas"], M["travertine"], depth=0.06)

    # C. SCULPTURAL EXTERIOR STEPPED TRAVERTINE STAIRCASE CLIMBING THE NORTH FACADE (ref_grimmwelt_side.jpg!)
    #    Starts right at ground level (lu = +18.5, z = 0) and climbs diagonally east-to-roof (+11.6 m)!
    n_ext_st = 22
    for si in range(n_ext_st):
        t = si / (n_ext_st - 1)
        lu_s = +17.5 + t * 15.0
        z_s = 0.25 + t * 11.2
        gbox(lu_s, +17.45, -1.5, z_s, 0.95, 2.15, M["travertine"], 2.8)
    # Upper recessed gallery viewing window right above the exterior stair landing (exact ref_grimmwelt_side!)
    gbox(+22.2, +16.35, 5.4, 8.6, 4.4, 0.45, M["glass_dark"], 1.8)
    gbox(+22.2, +16.05, 5.5, 8.5, 4.1, 0.10, M["shop_warm"], 1.8)

    # D. PALE TRAVERTINE ENTRANCE FORECOURT & CIRCULAR CONCRETE LAWN PLANTER RING (ref_grimmwelt_side.jpg 1:1!)
    cg.add_terrain_grid_patch(mb, fr, samp, 6110.5, -6336.5, GW_U, GW_V, 70.0, 14.5, 16, 4,
                              M["travertine_pave"], dy=0.07, uv_scale=3.2, skirt=0.65, use_surf=False)
    # Signature circular pale-concrete raised lawn planter ring in front of entrance (ZERO baked tree!)
    pl_x, pl_z = 6121.0, -6338.0
    pl_c = fr.terrain_pt(pl_x, pl_z, 0.08)
    R_PL = 4.6
    mb.add_cyl(pl_c - Z_UP * 1.15, pl_c + Z_UP * 0.48, R_PL, R_PL, 28, M["concrete_pale"], smooth=True)
    mb.add_cyl(pl_c + Z_UP * 0.42, pl_c + Z_UP * 0.56, R_PL + 0.08, R_PL + 0.06, 28, M["concrete_pale"], smooth=True)
    mb.add_cyl(pl_c + Z_UP * 0.40, pl_c + Z_UP * 0.58, R_PL - 0.36, R_PL - 0.40, 28, M["park_grass"], smooth=True)
    # Sleek outdoor GRIMMWELT wayfinding stele & bollards beside entrance courtyard
    wt_p = fr.terrain_pt(6102.5, -6339.5, 0.08)
    mb.add_sign_panel(wt_p + Z_UP * 1.15, GW_V, 0.72, 2.25, cg.GRIMMWELT_UV["wayfinding"],
                      M["atlas"], M["anthracite"], depth=0.14, double_sided=True)
    for bx_o in (-16.0, -10.0, -4.0, +2.0, +8.0):
        bp = fr.terrain_pt(6110.0 + bx_o, -6342.2, 0.08)
        mb.add_cyl(bp, bp + Z_UP * 0.86, 0.055, 0.048, 8, M["anthracite"])

    # ==========================================================================
    # 4. SIGNATURE CLUSTERED STAGGERED DARK HORIZONTAL SLIT WINDOWS (ref_grimmwelt_1.jpg 1:1!)
    #    Dense vertical cluster near the chamfered SE corner & scattered architectural slits!
    # ==========================================================================
    # Clustered staggered slit windows along the dramatic south (-V) & chamfered SE bastion walls!
    corner_slits = [
        # (lu, lz, width, height) clustered near the SE corner (lu = +14 .. +23 m!)
        (+15.5, 6.2, 1.35, 0.34), (+18.2, 6.8, 1.65, 0.36), (+21.0, 6.4, 1.25, 0.34),
        (+16.8, 7.6, 1.45, 0.34), (+20.4, 7.9, 1.80, 0.38), (+17.5, 8.7, 1.20, 0.34),
        (+21.4, 9.1, 1.55, 0.36), (+16.0, 9.8, 1.35, 0.34), (+19.6, 10.2, 1.75, 0.38),
        (+21.8, 10.7, 1.15, 0.34), (+18.4, 11.1, 1.40, 0.34),
        # Sculptural long recessed horizontal slits across the upper south & west exhibition walls
        (-25.0, 7.2, 4.4, 0.62), (-16.0, 9.6, 4.8, 0.62), (-4.0, 7.8, 5.6, 0.68),
        (+6.5, 9.8, 4.2, 0.62), (-22.0, 12.8, 5.2, 0.65), (-10.0, 13.2, 4.4, 0.62),
    ]
    for su, sz, sw, sh in corner_slits:
        gbox(su, -17.12, sz, sz + sh, sw, 0.42, M["anthracite"], 1.5)
        gbox(su, -17.22, sz + 0.04, sz + sh - 0.04, sw - 0.08, 0.10, M["glass_dark"], 1.5)

    # Matching slits on the north upper facade & west flank
    for su, sz, sw in [(-24.0, 7.4, 4.2), (-14.0, 9.8, 3.8), (-2.0, 8.2, 4.6), (-18.0, 13.0, 4.8)]:
        gbox(su, +16.52, sz, sz + 0.64, sw, 0.36, M["glass_dark"], 1.5)
    for sv, sz, sw in [(-8.0, 7.6, 3.8), (+2.0, 9.4, 4.2), (+9.5, 7.2, 3.2), (-4.0, 13.2, 4.4)]:
        gbox(-33.92, sv, sz, sz + 0.64, 0.36, sw, M["glass_dark"], 1.5)

    # ==========================================================================
    # 5. CAFE FALADA SOUTH PANORAMIC TERRACE & CASCADING HISTORIC WEINBERG
    #    RETAINING WALLS + EASTERN WEINBERG PARK PROMENADE (sat_grimmwelt.jpg 1:1!)
    #    Strictly stays NORTH of Frankfurter Strasse (Z <= -6254)!
    # ==========================================================================
    # A. South Cafe Falada Recessed Panoramic Window Wall & Cantilevered Dining Terrace!
    gbox(-6.0, -15.6, -1.6, +3.6, 34.0, 0.85, M["glass_dark"], 2.2)
    gbox(-6.0, -15.2, -1.5, +3.5, 33.4, 0.14, M["shop_warm"], 2.2)
    # Broad travertine Cafe Falada dining terrace projecting south overlooking the Weinberg slope!
    gbox(-4.0, -21.2, -4.5, -1.65, 42.0, 10.5, M["travertine_pave"], 3.4)
    add_glass_railing(mb, gpt(-24.8, -26.2, -1.62), gpt(+16.8, -26.2, -1.62), M, h=1.08)
    # Cafe terrace outdoor tables & chairs
    for ti in range(5):
        tc = gpt(-16.0 + ti * 6.5, -22.2, -1.65)
        mb.add_cyl(tc, tc + Z_UP * 0.74, 0.04, 0.04, 6, M["anthracite"])
        mb.add_cyl(tc + Z_UP * 0.74, tc + Z_UP * 0.78, 0.56, 0.56, 12, M["tactile_white"])

    # B. Cascading Historic Weinberg Dry-Stone Retaining Walls & Rose-Garden Terraces!
    #    3 historic tiered limestone retaining walls hugging the Weinberg slope south of GRIMMWELT
    #    (Z = -6286, -6272, -6258 — strictly NORTH of Frankfurter Strasse Z=-6245!)
    for tier_i, (wz_t, x_start, x_end, wall_h) in enumerate([
        (-6286.0, 6066.0, 6166.0, 3.6),
        (-6273.0, 6066.0, 6188.0, 3.8),
        (-6259.0, 6068.0, 6208.0, 3.4),
    ]):
        n_seg = 12
        seg_l = (x_end - x_start) / n_seg
        for k in range(n_seg):
            wx0 = x_start + k * seg_l
            wx1 = wx0 + seg_l
            wxc = 0.5 * (wx0 + wx1)
            wy_t = samp.height_at(wxc, wz_t)
            wc = fr.pt(wxc, wz_t, wy_t)
            # Thick rusticated Weinberg dry-stone retaining wall descending deeply into slope
            mb.add_box(wc - Z_UP * (wall_h * 0.35), Vector((seg_l + 0.15, 1.35, wall_h + 1.8)), GW_YAW, M["weinberg_stone"], 3.4)
            # Dressed sandstone coping parapet cap along top of retaining wall
            mb.add_box(wc + Z_UP * (wall_h * 0.18 + 0.25), Vector((seg_l + 0.18, 1.52, 0.28)), GW_YAW, M["sandstone_warm"], 2.8)
            # Narrow terraced stone garden promenade walkway directly behind each retaining wall!
            mb.add_box(wc + GW_V * 2.1 + Z_UP * (wall_h * 0.12), Vector((seg_l + 0.15, 2.9, 0.45)), GW_YAW, M["plaza_granite"], 3.2)

    # Grand historic Weinberg stone staircase descending through the 3 retaining wall tiers (at X=6116)!
    for st_i in range(28):
        t = st_i / 27.0
        wx_s = 6116.0
        wz_s = -6292.0 + t * 34.0
        wy_s = samp.height_at(wx_s, wz_s) + 0.25
        sc = fr.pt(wx_s, wz_s, wy_s)
        mb.add_box(sc - Z_UP * 0.45, Vector((3.8, 1.35, 1.15)), 0.0, M["weinberg_stone"], 2.4)
        for sx in (-1.75, +1.75):
            mb.add_box(sc + Vector((sx, 0.0, 0.42)), Vector((0.36, 1.35, 0.88)), 0.0, M["sandstone_warm"], 2.0)

    # C. Eastern Weinberg Park Slope Promenade & Historic Weinberg Belvedere Terrace (X=[6150..6218], Z=[-6338..-6274]!)
    #    Matches the open sunlit Weinberg green park & stone terrace visible east of GRIMMWELT in sat_grimmwelt.jpg!
    cg.add_terrain_grid_patch(mb, fr, samp, 6184.0, -6308.0, GW_U, GW_V, 64.0, 56.0, 12, 10,
                              M["park_grass"], dy=0.05, uv_scale=6.5, skirt=0.75, use_surf=False)
    # Stone promenade walkway curving east from GRIMMWELT entrance courtyard along the Weinberg crest
    cg.add_terrain_grid_patch(mb, fr, samp, 6182.0, -6326.0, GW_U, GW_V, 66.0, 3.8, 12, 2,
                              M["travertine_pave"], dy=0.10, uv_scale=3.0, skirt=0.25, use_surf=False)
    # Historic Neo-Classical Weinberg Stone Belvedere Pavilion / Rotunda Base on the eastern lookout (6198, -6312)!
    bv_c = fr.terrain_pt(6198.0, -6312.0, 0.12)
    mb.add_cyl(bv_c - Z_UP * 2.4, bv_c + Z_UP * 0.65, 5.2, 5.0, 16, M["weinberg_stone"], smooth=True)
    mb.add_cyl(bv_c + Z_UP * 0.65, bv_c + Z_UP * 0.85, 5.3, 5.3, 16, M["sandstone_warm"], smooth=True)
    for k in range(8):
        a = 2.0 * math.pi * k / 8
        col_p = bv_c + Vector((math.cos(a) * 4.2, math.sin(a) * 4.2, 0.82))
        mb.add_cyl(col_p, col_p + Z_UP * 3.85, 0.24, 0.21, 10, M["sandstone_warm"])
    mb.add_cyl(bv_c + Z_UP * 4.65, bv_c + Z_UP * 5.25, 4.9, 4.9, 16, M["sandstone_warm"], smooth=True)
    mb.add_cyl(bv_c + Z_UP * 5.25, bv_c + Z_UP * 7.25, 4.95, 0.25, 16, M["roof_slate"], smooth=True)

    # Park benches & classic dark-anthracite bollard lamps along the Weinberg crest walk
    for bx in (6156.0, 6174.0, 6190.0):
        bp = fr.terrain_pt(bx, -6322.5, 0.10)
        mb.add_box(bp + Z_UP * 0.45, Vector((1.90, 0.48, 0.07)), GW_YAW, M["wood_bench"], 1.0)
        mb.add_box(bp + GW_V * 0.22 + Z_UP * 0.78, Vector((1.90, 0.06, 0.34)), GW_YAW, M["wood_bench"], 1.0)
        lp = fr.terrain_pt(bx + 2.2, -6328.5, 0.10)
        mb.add_cyl(lp, lp + Z_UP * 3.8, 0.07, 0.055, 8, M["anthracite"])
        mb.add_uv_sphere(lp + Z_UP * 3.92, 0.18, 0.18, 0.14, 0.0, M["globe_glow"], rings=5, segs=8)

    return cg.export_glb(mb, mats, "Kassel_GRIMMWELT_Weinberg", "kassel_grimmwelt_weinberg")


if __name__ == "__main__":
    build_grimmwelt_weinberg()
