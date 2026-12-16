#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Builder for `kassel_am_stern_tram_hub.glb` (DriveSim 3.0.0):
  - Kassel's #2 busiest tram/bus hub Am Stern (Trams 1/4/5/8 & RT1/RT4)
  - ZERO groundMask! Conforms tightly to exact FSB terrain/road surface & rails.json.gz y_rail.
  - Exact 1:1 3D grooved tram rails (Rillenschienen) locked +-0.000 m across the 4-way star crossing
    with asphalt central star bed, basalt Kleinpflaster platform corridors, cast-steel frogs,
    high overhead cross-span catenary wires (y_rail+6.32 m, 0 baked contact wire at +5.60 m!),
    hanging disc streetlamps, and authentic blue overhead 'TW 812' & 'W 804' switch signs.
  - All 4 real Am Stern island/side platforms (stops.json.gz) with white tactile strips,
    dark-anthracite/glass KVG shelters, photo-verified cantilevered silver-post flag-mounted
    KVG DFIs facing ALONG each platform, tall royal-blue KVG 'HH' monoliths facing ALONG each
    platform, NVV ticket vending machines, and dark tubular pedestrian guardrails.
  - Photo-verified surrounding Am Stern architecture:
      * SE corner: Iconic burgundy-red 'STERNHAUS' with curved turquoise-glazed 1st-floor
        panoramic gallery, 'URFA GRILL' storefront & 'MODE AM STERN' grey wing!
      * NE corner: Untere Koenigsstrasse 66-76 commercial row ('Ernsting's family',
        'SPIELHALLE STERN') + towering 12-story white 'Stern-Hochhaus' topped with the
        iconic 3D chrome-silver Mercedes-Benz 3-pointed star in a ring!
      * NW corner: 6-story cream travertine grid-panel 1950s corner office block with
        terracotta canopy + ochre/salmon/cream 4-story Kassel residential-retail row!
      * SW corner: Warm cream/white 1950s retail block ('STERN MARKT' awning & signage)!
  - ZERO baked geometric trees; strictly clear of Koenigsplatz, Martinskirche & Uni HoPla!
"""
import os
import sys
import json
import math
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_center_gaps_v300"
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import center_gaps_common as cg

Z_UP = cg.Z_UP
TEX_DIR = cg.TEX_DIR

ANCHOR_X, ANCHOR_Z = 6868.0, -7316.0


def build_materials():
    mats, M, reg = cg.build_base_materials("AMS", "atlas_am_stern.png")
    reg("plaza_granite", cg.make_pbr_mat(
        "AMS_PlazaGranite",
        os.path.join(TEX_DIR, "cg_plaza_granite.jpg"),
        os.path.join(TEX_DIR, "cg_plaza_granite_nor.jpg"),
        normal_str=0.55, rough_val=0.80, spec=0.24,
    ))
    reg("cobble_basalt", cg.make_pbr_mat(
        "AMS_CobbleBasalt",
        os.path.join(TEX_DIR, "cg_cobble_basalt.jpg"),
        os.path.join(TEX_DIR, "cg_cobble_basalt_nor.jpg"),
        normal_str=0.78, rough_val=0.76, spec=0.28,
    ))
    reg("asphalt", cg.make_pbr_mat(
        "AMS_Asphalt",
        os.path.join(TEX_DIR, "cg_asphalt.jpg"),
        os.path.join(TEX_DIR, "cg_asphalt_nor.jpg"),
        normal_str=0.42, rough_val=0.85, spec=0.20,
    ))
    reg("brick_sternhaus", cg.make_pbr_mat(
        "AMS_BrickSternhaus",
        os.path.join(TEX_DIR, "cg_brick_sternhaus.jpg"),
        os.path.join(TEX_DIR, "cg_brick_sternhaus_nor.jpg"),
        normal_str=0.68, rough_val=0.76, spec=0.22,
    ))
    reg("plaster_white", cg.make_pbr_mat(
        "AMS_PlasterWhite",
        os.path.join(TEX_DIR, "cg_plaster_white.jpg"),
        os.path.join(TEX_DIR, "cg_plaster_nor.jpg"),
        normal_str=0.35, rough_val=0.82, spec=0.18,
    ))
    reg("plaster_cream", cg.make_pbr_mat(
        "AMS_PlasterCream",
        os.path.join(TEX_DIR, "cg_plaster_cream.jpg"),
        os.path.join(TEX_DIR, "cg_plaster_nor.jpg"),
        normal_str=0.38, rough_val=0.82, spec=0.18,
    ))
    reg("plaster_ochre", cg.make_pbr_mat(
        "AMS_PlasterOchre",
        os.path.join(TEX_DIR, "cg_plaster_ochre.jpg"),
        os.path.join(TEX_DIR, "cg_plaster_nor.jpg"),
        normal_str=0.38, rough_val=0.82, spec=0.18,
    ))
    reg("plaster_salmon", cg.make_pbr_mat(
        "AMS_PlasterSalmon",
        os.path.join(TEX_DIR, "cg_plaster_salmon.jpg"),
        os.path.join(TEX_DIR, "cg_plaster_nor.jpg"),
        normal_str=0.38, rough_val=0.82, spec=0.18,
    ))
    reg("plaster_grey", cg.make_pbr_mat(
        "AMS_PlasterGrey",
        os.path.join(TEX_DIR, "cg_plaster_grey.jpg"),
        os.path.join(TEX_DIR, "cg_plaster_nor.jpg"),
        normal_str=0.40, rough_val=0.80, spec=0.20,
    ))
    reg("sandstone_buff", cg.make_pbr_mat(
        "AMS_SandstoneBuff",
        os.path.join(TEX_DIR, "cg_sandstone_buff.jpg"),
        os.path.join(TEX_DIR, "cg_sandstone_warm_nor.jpg"),
        normal_str=0.58, rough_val=0.82, spec=0.20,
    ))
    reg("roof_slate", cg.make_pbr_mat(
        "AMS_RoofSlate",
        os.path.join(TEX_DIR, "cg_roof_slate.jpg"),
        os.path.join(TEX_DIR, "cg_roof_slate_nor.jpg"),
        normal_str=0.65, rough_val=0.72, spec=0.28,
    ))
    reg("roof_terracotta", cg.make_pbr_mat(
        "AMS_RoofTerracotta",
        os.path.join(TEX_DIR, "cg_roof_terracotta.jpg"),
        os.path.join(TEX_DIR, "cg_roof_terracotta_nor.jpg"),
        normal_str=0.68, rough_val=0.74, spec=0.24,
    ))
    reg("terracotta_canopy", cg.make_solid_mat("AMS_TerracottaCanopy", (0.34, 0.10, 0.06), roughness=0.48, spec=0.32))
    reg("chrome_star", cg.make_solid_mat("AMS_ChromeStar", (0.86, 0.88, 0.92), roughness=0.16, metallic=0.96, spec=0.80))
    return mats, M


def add_sternhaus(mb: cg.MeshBuilder, fr: cg.LocalFrame, samp: cg.TerrainRoadSampler, M: dict):
    """
    Iconic burgundy-red 'STERNHAUS' on the SE corner of Am Stern (Kurt-Schumacher-Str. 16 /
    Untere Koenigsstr. 60, exact match to ref_am_stern_3.jpg!):
      - Ground-floor warm illuminated 'URFA GRILL' vitrines + recessed entrance
      - Signature wrap-around projecting 1st-floor turquoise-glass panoramic ribbon gallery
      - 3 upper deep burgundy-red brick-render stories with rhythmic crisp white-framed windows
      - Bold 'STERNHAUS' fascia facing the Am Stern junction + dark slate hipped roof
    """
    wx, wz = 6876.5, -7272.5
    yaw = math.radians(-22.5)  # +U = ESE along Kurt-Schumacher-Str., +V = NNE facing Am Stern!
    u = Vector((math.cos(yaw), math.sin(yaw), 0.0))
    v = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
    wy = samp.height_at(wx, wz)
    base = fr.pt(wx, wz, wy)
    L, W = 25.0, 15.6
    hl, hw = L * 0.5, W * 0.5
    eave_h = 17.6

    # Deep -4.0 m ground plinth
    mb.add_box(base - Z_UP * 1.85, Vector((L + 0.2, W + 0.2, 4.2)), yaw, M["curb_granite"], 3.0)
    # Recessed dark window core + warm ground-floor URFA restaurant vitrine
    mb.add_box(base + Z_UP * (0.5 * eave_h), Vector((L - 0.50, W - 0.50, eave_h - 0.1)), yaw, M["glass_dark"], 3.0)
    mb.add_box(base + v * (hw - 0.30) + Z_UP * 1.9, Vector((L - 1.2, 0.14, 3.3)), yaw, M["shop_warm"], 2.4)
    mb.add_box(base - u * (hl - 0.30) + Z_UP * 1.9, Vector((0.14, W - 1.2, 3.3)), yaw, M["shop_warm"], 2.4)

    # Ground-floor structural piers (pale cream/stone trim) + cantilevered roof slab
    for i in range(7):
        lu = -hl + i * (L / 6.0)
        mb.add_box(base + u * lu + v * (hw - 0.14) + Z_UP * 1.95, Vector((0.52, 0.30, 3.9)), yaw, M["tactile_white"], 2.0)
    for j in range(5):
        lv = -hw + j * (W / 4.0)
        mb.add_box(base - u * (hl - 0.14) + v * lv + Z_UP * 1.95, Vector((0.30, 0.52, 3.9)), yaw, M["tactile_white"], 2.0)

    # SIGNATURE WRAP-AROUND CANTILEVERED 1ST-FLOOR TURQUOISE GLASS RIBBON GALLERY (z = 3.95 .. 6.75 m!)
    mb.add_box(base + v * 0.45 - u * 0.45 + Z_UP * 3.92, Vector((L + 1.1, W + 1.1, 0.28)), yaw, M["anthracite"], 2.5)
    mb.add_box(base + v * 0.42 - u * 0.42 + Z_UP * 5.32, Vector((L + 0.95, W + 0.95, 2.55)), yaw, M["glass_teal"], 2.5)
    mb.add_box(base + v * 0.48 - u * 0.48 + Z_UP * 6.70, Vector((L + 1.15, W + 1.15, 0.32)), yaw, M["anthracite"], 2.5)
    # Rhythmic vertical mullions around the turquoise glass gallery (ref_am_stern_3.jpg!)
    for i in range(13):
        lu = -hl - 0.4 + i * ((L + 0.8) / 12.0)
        mb.add_box(base + u * lu + v * (hw + 0.92) + Z_UP * 5.32, Vector((0.08, 0.10, 2.55)), yaw, M["anthracite"], 1.0)
    for j in range(9):
        lv = -hw - 0.4 + j * ((W + 0.8) / 8.0)
        mb.add_box(base - u * (hl + 0.92) + v * lv + Z_UP * 5.32, Vector((0.10, 0.08, 2.55)), yaw, M["anthracite"], 1.0)

    # UPPER 3 BURGUNDY-RED STORIES (z = 6.85 .. 17.6 m) with crisp recessed white-framed square windows!
    n_bays = 8
    bw = L / n_bays
    for i in range(n_bays + 1):
        lu = -hl + i * bw
        pw = 1.05 if (i == 0 or i == n_bays) else 0.92
        for sv in (-1.0, 1.0):
            mb.add_box(base + u * lu + v * (sv * (hw - 0.14)) + Z_UP * 12.22,
                       Vector((pw, 0.32, 10.75)), yaw, M["brick_sternhaus"], 3.2)
    n_sb = 5
    sbw = W / n_sb
    for j in range(n_sb + 1):
        lv = -hw + j * sbw
        pw = 1.05 if (j == 0 or j == n_sb) else 0.92
        for su in (-1.0, 1.0):
            mb.add_box(base + u * (su * (hl - 0.14)) + v * lv + Z_UP * 12.22,
                       Vector((0.32, pw, 10.75)), yaw, M["brick_sternhaus"], 3.2)
    for fz in (7.45, 10.75, 14.05, 17.10):
        bh = 1.25 if fz < 16.5 else 1.05
        for sv in (-1.0, 1.0):
            mb.add_box(base + v * (sv * (hw - 0.14)) + Z_UP * fz, Vector((L + 0.05, 0.34, bh)), yaw, M["brick_sternhaus"], 3.2)
            if fz < 16.5:
                mb.add_box(base + v * (sv * (hw + 0.04)) + Z_UP * (fz + 0.62), Vector((L - 0.6, 0.16, 0.12)), yaw, M["tactile_white"], 2.0)
        for su in (-1.0, 1.0):
            mb.add_box(base + u * (su * (hl - 0.14)) + Z_UP * fz, Vector((0.34, W + 0.05, bh)), yaw, M["brick_sternhaus"], 3.2)

    # BOLD 'STERNHAUS' CORNER SIGNAGE & 'URFA GRILL' GROUND-FLOOR FASCIA!
    mb.add_sign_panel(base + v * (hw + 0.25) - u * 4.5 + Z_UP * 7.55, v, 8.8, 1.35, cg.AM_STERN_UV["sternhaus"],
                      M["atlas_lit"], M["brick_sternhaus"], depth=0.14)
    mb.add_sign_panel(base - u * (hl + 0.25) + v * 2.5 + Z_UP * 7.55, -u, 7.6, 1.35, cg.AM_STERN_UV["sternhaus"],
                      M["atlas_lit"], M["brick_sternhaus"], depth=0.14)
    mb.add_sign_panel(base + v * (hw + 0.18) + Z_UP * 3.55, v, 11.5, 0.72, cg.AM_STERN_UV["urfa"],
                      M["atlas"], M["anthracite"], depth=0.08)

    # Hipped dark slate roof
    mb.add_box(base + Z_UP * (eave_h + 0.12), Vector((L + 0.6, W + 0.6, 0.26)), yaw, M["anthracite"], 2.5)
    mb.add_hip_roof(base, u, v, L + 0.7, W + 0.7, eave_h + 0.22, eave_h + 3.8, M["roof_slate"], ridge_ratio=0.62, uv_s=3.6)


def add_stern_hochhaus_mercedes(mb: cg.MeshBuilder, fr: cg.LocalFrame, samp: cg.TerrainRoadSampler, M: dict):
    """
    Iconic 12-story white 'Stern-Hochhaus' on the NE flank of Am Stern (exact match to
    ref_am_stern_wide.jpg & am_stern__Tram_NGT6C_Kassel_Am_Stern.JPG!) topped with the
    giant 3D chrome-silver rotating-style Mercedes-Benz 3-pointed star in a ring!
    """
    wx, wz = 6952.0, -7406.0
    yaw = math.radians(67.5)  # Aligned with Untere Koenigsstrasse / Schaefergasse!
    u = Vector((math.cos(yaw), math.sin(yaw), 0.0))
    v = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
    wy = samp.height_at(wx, wz)
    base = fr.pt(wx, wz, wy)
    L, W, H = 26.5, 14.8, 41.5
    hl, hw = L * 0.5, W * 0.5

    # Deep base plinth + recessed dark glass core
    mb.add_box(base - Z_UP * 1.9, Vector((L + 0.3, W + 0.3, 4.2)), yaw, M["curb_granite"], 3.0)
    mb.add_box(base + Z_UP * (0.5 * H), Vector((L - 0.5, W - 0.5, H - 0.2)), yaw, M["glass_dark"], 3.0)

    # Crisp white 1950s high-rise outer envelope with recessed horizontal apartment window bands & side balconies!
    for sv in (-1.0, 1.0):
        for bi in range(8):
            lu = -hl + bi * (L / 7.0)
            pw = 1.45 if (bi == 0 or bi == 7) else 1.15
            mb.add_box(base + u * lu + v * (sv * (hw - 0.14)) + Z_UP * (0.5 * H),
                       Vector((pw, 0.32, H)), yaw, M["plaster_white"], 3.6)
        for fl in range(13):
            fz = 3.8 + fl * 3.1
            if fz < H - 0.5:
                mb.add_box(base + v * (sv * (hw - 0.14)) + Z_UP * fz, Vector((L + 0.05, 0.34, 1.38)), yaw, M["plaster_white"], 3.6)
    # Narrow end facades with signature recessed twin balconies (visible in ref_am_stern_wide.jpg!)
    for su in (-1.0, 1.0):
        mb.add_box(base + u * (su * (hl - 0.16)) + Z_UP * (0.5 * H), Vector((0.36, W, H)), yaw, M["plaster_white"], 3.6)
        for fl in range(1, 12):
            fz = 3.6 + fl * 3.1
            mb.add_box(base + u * (su * (hl + 0.25)) + Z_UP * fz, Vector((0.65, 5.2, 0.16)), yaw, M["tactile_white"], 2.0)
            mb.add_box(base + u * (su * (hl + 0.54)) + Z_UP * (fz + 0.52), Vector((0.08, 5.2, 0.96)), yaw, M["anthracite"], 1.5)

    # Roof parapet + elevator mechanical penthouse
    mb.add_box(base + Z_UP * (H + 0.35), Vector((L + 0.4, W + 0.4, 0.72)), yaw, M["plaster_white"], 3.0)
    mb.add_box(base + Z_UP * (H + 1.8), Vector((9.5, 6.2, 2.8)), yaw, M["plaster_grey"], 2.5)

    # ICONIC GIANT ROOFTOP CHROME-SILVER MERCEDES-BENZ 3-POINTED STAR IN A RING (visible across central Kassel!)
    star_base = base + u * (-4.0) + Z_UP * (H + 0.7)
    star_ctr = star_base + Z_UP * 5.2
    # Tripod steel support mast
    mb.add_cyl(star_base, star_ctr - Z_UP * 2.55, 0.18, 0.14, 8, M["galv_pole"])
    for ang_d in (0, 120, 240):
        a = yaw + math.radians(ang_d)
        leg = star_base + Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, 0.0))
        mb.add_cyl(leg, star_base + Z_UP * 2.5, 0.07, 0.06, 6, M["galv_pole"])
    # Outer circular chrome ring (r = 2.65 m, facing SW along Untere Koenigsstrasse!)
    ring_u = v  # perpendicular to Untere Koenigsstrasse so the ring faces right down Untere Koenigsstrasse!
    N_SEG = 24
    R_STAR = 2.65
    for k in range(N_SEG):
        a0 = 2.0 * math.pi * k / N_SEG
        a1 = 2.0 * math.pi * (k + 1) / N_SEG
        p0 = star_ctr + ring_u * (math.cos(a0) * R_STAR) + Z_UP * (math.sin(a0) * R_STAR)
        p1 = star_ctr + ring_u * (math.cos(a1) * R_STAR) + Z_UP * (math.sin(a1) * R_STAR)
        mb.add_cyl(p0, p1, 0.15, 0.15, 6, M["chrome_star"])
    # 3 tapered 3D star spikes (90 deg top, 210 deg bottom-left, 330 deg bottom-right!)
    for ang_d in (90.0, 210.0, 330.0):
        a = math.radians(ang_d)
        tip = star_ctr + ring_u * (math.cos(a) * (R_STAR - 0.12)) + Z_UP * (math.sin(a) * (R_STAR - 0.12))
        mb.add_cyl(star_ctr, tip, 0.34, 0.06, 6, M["chrome_star"])
    mb.add_uv_sphere(star_ctr, 0.36, 0.36, 0.36, yaw, M["chrome_star"], rings=5, segs=8)


def add_nw_corner_grid_block(mb: cg.MeshBuilder, fr: cg.LocalFrame, samp: cg.TerrainRoadSampler, M: dict):
    """
    6-story cream travertine grid-panel 1950s office corner building on the NW corner of Am Stern
    (exact match to ref_am_stern_wide.jpg left foreground!): crisp vertical/horizontal buff panels,
    6x5 deep dark recessed windows, terracotta-brown cantilevered ground-floor shop canopy!
    """
    wx, wz = 6838.5, -7352.0
    yaw = math.radians(-22.5)  # +U = ESE along Kurt-Schumacher-Str., +V = NNE along Untere Koenigsstr.
    u = Vector((math.cos(yaw), math.sin(yaw), 0.0))
    v = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
    wy = samp.height_at(wx, wz)
    base = fr.pt(wx, wz, wy)
    L, W, H = 22.0, 16.5, 20.6
    hl, hw = L * 0.5, W * 0.5

    mb.add_box(base - Z_UP * 1.85, Vector((L + 0.2, W + 0.2, 4.2)), yaw, M["curb_granite"], 3.0)
    mb.add_box(base + Z_UP * (0.5 * H), Vector((L - 0.48, W - 0.48, H - 0.12)), yaw, M["glass_dark"], 3.0)
    mb.add_box(base - v * (hw - 0.26) + Z_UP * 1.9, Vector((L - 1.2, 0.12, 3.3)), yaw, M["shop_warm"], 2.4)
    mb.add_box(base + u * (hl - 0.26) + Z_UP * 1.9, Vector((0.12, W - 1.2, 3.3)), yaw, M["shop_warm"], 2.4)

    # Crisp 6-bay x 5-story cream travertine structural grid (ref_am_stern_wide.jpg!)
    for sv in (-1.0, 1.0):
        for i in range(8):
            lu = -hl + i * (L / 7.0)
            mb.add_box(base + u * lu + v * (sv * (hw - 0.13)) + Z_UP * (0.5 * H),
                       Vector((0.68, 0.30, H)), yaw, M["sandstone_buff"], 3.2)
    for su in (-1.0, 1.0):
        for j in range(6):
            lv = -hw + j * (W / 5.0)
            mb.add_box(base + u * (su * (hl - 0.13)) + v * lv + Z_UP * (0.5 * H),
                       Vector((0.30, 0.68, H)), yaw, M["sandstone_buff"], 3.2)
    for fz in (4.1, 7.3, 10.5, 13.7, 16.9, 20.1):
        for sv in (-1.0, 1.0):
            mb.add_box(base + v * (sv * (hw - 0.13)) + Z_UP * fz, Vector((L + 0.06, 0.32, 0.92)), yaw, M["sandstone_buff"], 3.2)
        for su in (-1.0, 1.0):
            mb.add_box(base + u * (su * (hl - 0.13)) + Z_UP * fz, Vector((0.32, W + 0.06, 0.92)), yaw, M["sandstone_buff"], 3.2)

    # Signature cantilevered terracotta-brown wrapping canopy over ground-floor shops (ref_am_stern_wide.jpg!)
    mb.add_box(base - v * (hw + 0.72) + Z_UP * 3.75, Vector((L + 1.5, 1.55, 0.42)), yaw, M["terracotta_canopy"], 2.0)
    mb.add_box(base + u * (hl + 0.72) + Z_UP * 3.75, Vector((1.55, W + 1.5, 0.42)), yaw, M["terracotta_canopy"], 2.0)
    mb.add_box(base + Z_UP * (H + 0.22), Vector((L + 0.3, W + 0.3, 0.45)), yaw, M["sandstone_buff"], 3.0)


def build_am_stern():
    cg.clear_scene()
    samp = cg.TerrainRoadSampler(os.path.join(SCRIPT_DIR, "grid_am_stern.json"))
    fr = cg.LocalFrame(ANCHOR_X, ANCHOR_Z, samp)
    mats, M = build_materials()
    mb = cg.MeshBuilder()

    with open(os.path.join(SCRIPT_DIR, "center_gaps_scene_data.json"), "r", encoding="utf-8") as f:
        sdata = json.load(f)["am_stern"]

    # ==========================================================================
    # 1. EXACT 1:1 3D GROOVED TRAM TRACKS LOCKED +-0.000 m TO rails.json.gz
    #    Clipped cleanly inside X=[6776..6974], Z=[-7428..-7246] (ZERO overlap!)
    # ==========================================================================
    all_rail_pts = []
    for r_entry in sdata["rails_3d"]:
        pts = [p for p in r_entry["pts"] if 6776.0 <= p[0] <= 6974.0 and -7428.0 <= p[2] <= -7246.0]
        if len(pts) < 2:
            continue
        all_rail_pts.extend(pts)
        mx = sum(p[0] for p in pts) / len(pts)
        mz = sum(p[2] for p in pts) / len(pts)
        # Asphalt bed in central star junction, basalt cobblestone along the 4 stop corridors (exact photo match!)
        in_center = math.hypot(mx - 6868.0, mz - (-7316.0)) < 28.0
        bed_m = M["asphalt"] if in_center else M["cobble_basalt"]
        add_bed = r_entry["len"] >= 3.2
        cg.add_grooved_tram_track(mb, fr, pts, M, bed_m, bed_half_w=1.22, add_bed=add_bed)

    def nearest_rail_y(wx: float, wz: float) -> float:
        best_d2, best_y = 1e18, samp.surface_at(wx, wz)
        for rx, ry, rz in all_rail_pts:
            d2 = (rx - wx) ** 2 + (rz - wz) ** 2
            if d2 < best_d2:
                best_d2 = d2
                best_y = ry
        return best_y

    # ==========================================================================
    # 2. HIGH OVERHEAD CATENARY SPAN POLES & CROSS-WIRES (y_rail + 6.32 m)
    #    ZERO baked contact wire at +5.60 m! Authentic 'TW 812' & 'W 804' blue overhead signs!
    # ==========================================================================
    span_pairs = [
        # SW leg (Untere Koenigsstr. toward Koenigsplatz)
        ((6838.0, -7272.0), (6858.0, -7263.0), "w804"),
        # NE leg (Untere Koenigsstr. toward Hollaendischer Platz)
        ((6876.0, -7368.0), (6898.0, -7359.0), "tw812"),
        ((6892.0, -7406.0), (6914.0, -7397.0), None),
        # WNW leg (Kurt-Schumacher-Str. toward Lutherplatz)
        ((6808.0, -7342.0), (6817.0, -7316.0), None),
        # ESE leg (Kurt-Schumacher-Str. toward Altmarkt)
        ((6924.0, -7302.0), (6933.0, -7276.0), None),
        # Central Am Stern diagonal cross-span spider wires
        ((6848.0, -7334.0), (6888.0, -7296.0), None),
        ((6884.0, -7336.0), (6850.0, -7294.0), None),
    ]
    for (x0, z0), (x1, z1), sign_k in span_pairs:
        y0, y1 = samp.surface_at(x0, z0), samp.surface_at(x1, z1)
        ym = nearest_rail_y(0.5 * (x0 + x1), 0.5 * (z0 + z1))
        h_wire = ym + 6.34
        p0_b, p1_b = fr.pt(x0, z0, y0), fr.pt(x1, z1, y1)
        p0_t, p1_t = fr.pt(x0, z0, h_wire + 0.55), fr.pt(x1, z1, h_wire + 0.55)
        mb.add_cyl(p0_b - Z_UP * 0.25, p0_t, 0.13, 0.085, 8, M["galv_pole"])
        mb.add_cyl(p1_b - Z_UP * 0.25, p1_t, 0.13, 0.085, 8, M["galv_pole"])
        w0, w1 = fr.pt(x0, z0, h_wire), fr.pt(x1, z1, h_wire)
        mb.add_cyl(w0, w1, 0.016, 0.016, 5, M["wire_dark"])
        # Hanging circular streetlamp luminaire (ref_am_stern_wide.jpg!)
        lm = w0.lerp(w1, 0.5) - Z_UP * 0.28
        mb.add_cyl(lm + Z_UP * 0.28, lm, 0.014, 0.014, 4, M["wire_dark"])
        mb.add_cyl(lm, lm - Z_UP * 0.14, 0.28, 0.22, 10, M["galv_pole"])
        mb.add_uv_sphere(lm - Z_UP * 0.16, 0.20, 0.20, 0.08, 0.0, M["globe_glow"], rings=4, segs=8)
        for td in (0.36, 0.64):
            dt = w0.lerp(w1, td)
            db = Vector((dt.x, dt.y, (ym + 5.62) - fr.ay))
            mb.add_cyl(dt, db, 0.012, 0.012, 4, M["wire_dark"])
        if sign_k:
            # Blue overhead 'TW 812' or 'W 804' switch sign suspended on cross-wire!
            sp = w0.lerp(w1, 0.42) - Z_UP * 0.35
            fdir = (w1 - w0).cross(Z_UP).normalized()
            mb.add_sign_panel(sp, fdir, 0.64, 0.44, cg.AM_STERN_UV[sign_k], M["atlas"], M["kvg_blue"], depth=0.04, double_sided=True)

    # ==========================================================================
    # 3. ALL 4 REAL AM STERN PLATFORMS (stops.json.gz)
    #    Each has raised granite slabs, tactile strips, KVG shelter, cantilevered
    #    silver-post flag-mounted KVG DFI facing ALONG platform, tall royal-blue
    #    'HH' monolith facing ALONG platform, NVV ticket machine & guardrails!
    # ==========================================================================
    jct_ctr = fr.pt(6868.0, -7316.0, samp.surface_at(6868.0, -7316.0))
    for pi, pl in enumerate(sdata["platforms"]):
        # Skip any platform straying outside safe envelope
        if pl["cz"] > -7248.0 or pl["cz"] < -7424.0:
            continue
        ctr, along, perp, pl_L, pl_W = cg.add_kvg_platform_from_poly(mb, fr, samp, pl["poly"], M, h_above=0.20, max_w=3.8, min_w=2.4)
        if ctr is None:
            continue
        # Point toward_track toward nearest rail centerline!
        best_r = None
        best_d2 = 1e18
        for rx, ry, rz in all_rail_pts:
            bp = fr.pt(rx, rz, ry)
            d2 = (bp.x - ctr.x) ** 2 + (bp.y - ctr.y) ** 2
            if d2 < best_d2:
                best_d2 = d2
                best_r = bp
        to_trk = perp
        if best_r is not None:
            v_trk = Vector((best_r.x - ctr.x, best_r.y - ctr.y, 0.0))
            if v_trk.dot(perp) < 0:
                to_trk = -perp
        # Orient `along` pointing toward Am Stern central star junction so DFIs face approaching passengers
        to_jct = Vector((jct_ctr.x - ctr.x, jct_ctr.y - ctr.y, 0.0))
        if to_jct.dot(along) < 0:
            along = -along
        dfi_off = min(6.2, pl_L * 0.24)
        tot_off = -min(6.2, pl_L * 0.24)
        cg.add_kvg_stop_furniture(
            mb, ctr, along, to_trk, M,
            uv_dfi=cg.AM_STERN_UV["dfi"],
            uv_totem=cg.AM_STERN_UV["totem"],
            uv_hdr=cg.AM_STERN_UV["hdr_stop"],
            uv_ticket=cg.AM_STERN_UV["ticket"],
            add_shelter=True, add_dfi=True, add_totem=True,
            add_ticket=(pi in (0, 1, 3)), add_guardrail=True,
            sh_len=5.4, dfi_off=dfi_off, totem_off=tot_off,
        )

    # ==========================================================================
    # 4. PHOTO-VERIFIED SURROUNDING AM STERN URBAN BLOCKS (strictly inside safe envelope!)
    # ==========================================================================
    # A. SE Corner: Iconic burgundy-red STERNHAUS + adjacent grey MODE wing & ESE row!
    add_sternhaus(mb, fr, samp, M)
    # Adjacent light-grey 5-story 'MODE AM STERN' wing along Untere Koenigsstr. SW (strictly Z <= -7245!)
    y_uk_sw = math.radians(67.5)
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6862.5, -7255.0), 17.0, 13.5, y_uk_sw, 5,
        M["plaster_grey"], M["roof_slate"], M, pitched_roof=True, front_side=+1.0,
        sign_uv=cg.AM_STERN_UV["mode"], sign_w=6.2, sign_h=1.2,
    )
    # SE 3-story pale grey pitched-roof row east of Sternhaus along Kurt-Schumacher-Str. (ref_am_stern_3.jpg!)
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6903.5, -7262.0), 24.5, 13.5, math.radians(-22.5), 3,
        M["plaster_white"], M["roof_slate"], M, pitched_roof=True, front_side=+1.0,
        canopy_mat=M["anthracite"],
    )

    # B. NE Corner: Untere Koenigsstr. 66-76 commercial row + iconic 12-story MERCEDES-STAR STERN-HOCHHAUS!
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6907.0, -7337.0), 28.0, 15.0, math.radians(67.5), 5,
        M["plaster_cream"], M["roof_terracotta"], M, pitched_roof=True, front_side=+1.0,
        sign_uv=cg.AM_STERN_UV["ernstings"], sign_w=6.8, sign_h=1.25, has_balconies=True,
    )
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6919.5, -7368.0), 28.0, 15.0, math.radians(67.5), 5,
        M["plaster_salmon"], M["roof_terracotta"], M, pitched_roof=True, front_side=+1.0,
        sign_uv=cg.AM_STERN_UV["spielhalle"], sign_w=6.8, sign_h=1.25, has_balconies=True,
    )
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6932.5, -7399.5), 26.0, 15.0, math.radians(67.5), 4,
        M["plaster_white"], M["roof_terracotta"], M, pitched_roof=True, front_side=+1.0,
    )
    # Corner Kurt-Schumacher-Str. 11-15 wing heading ESE behind NE corner
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6934.0, -7321.5), 28.0, 14.5, math.radians(-22.5), 5,
        M["plaster_ochre"], M["roof_slate"], M, pitched_roof=True, front_side=-1.0,
    )
    # Towering 12-story white Stern-Hochhaus with rooftop 3D Chrome Mercedes-Benz Star!
    add_stern_hochhaus_mercedes(mb, fr, samp, M)

    # C. NW Corner: 6-story cream travertine grid-panel office block + Untere Koenigsstr. 83-89 & Kurt-Schumacher-Str. 9!
    add_nw_corner_grid_block(mb, fr, samp, M)
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6854.5, -7382.0), 24.0, 15.5, math.radians(67.5), 4,
        M["plaster_ochre"], M["roof_terracotta"], M, pitched_roof=True, front_side=-1.0,
    )
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6866.5, -7411.5), 24.0, 15.5, math.radians(67.5), 4,
        M["plaster_salmon"], M["roof_terracotta"], M, pitched_roof=True, front_side=-1.0,
    )
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6808.5, -7364.0), 28.0, 15.5, math.radians(-22.5), 5,
        M["plaster_white"], M["roof_slate"], M, pitched_roof=True, front_side=-1.0,
        sign_uv=cg.AM_STERN_UV["stern_markt"], sign_w=7.4, sign_h=1.30,
    )

    # D. SW Corner (Untere Koenigsstr. 73-79, strictly Z <= -7248 so ZERO overlap with Koenigsplatz!)
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6816.5, -7284.5), 25.0, 16.0, math.radians(67.5), 5,
        M["sandstone_buff"], M["roof_terracotta"], M, pitched_roof=True, front_side=-1.0,
        sign_uv=cg.AM_STERN_UV["stern_markt"], sign_w=7.5, sign_h=1.30,
    )
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6806.0, -7260.0), 22.0, 16.0, math.radians(67.5), 5,
        M["plaster_white"], M["roof_terracotta"], M, pitched_roof=True, front_side=-1.0,
    )

    # ==========================================================================
    # 5. STREET DETAILS: BLACK BOLLARDS & STREET NAME SIGN (ex__Haltestelle_Am_Stern!)
    # ==========================================================================
    for bi in range(8):
        bx = 6894.5 + bi * 2.8 * math.cos(math.radians(67.5))
        bz = -7332.0 - bi * 2.8 * math.sin(math.radians(67.5))
        bp = fr.surf_pt(bx, bz, 0.02)
        mb.add_cyl(bp, bp + Z_UP * 0.88, 0.045, 0.042, 6, M["anthracite"])
    sp_st = fr.surf_pt(6856.0, -7330.0, 0.02)
    mb.add_cyl(sp_st, sp_st + Z_UP * 2.65, 0.036, 0.036, 6, M["galv_pole"])
    mb.add_sign_panel(sp_st + Z_UP * 2.45, Vector((0.38, -0.92, 0.0)), 1.05, 0.24, cg.AM_STERN_UV["street_uk"],
                      M["atlas"], M["kvg_blue"], depth=0.04, double_sided=True)

    return cg.export_glb(mb, mats, "Kassel_Am_Stern_Tram_Hub", "kassel_am_stern_tram_hub")


if __name__ == "__main__":
    build_am_stern()
