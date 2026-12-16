#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Builder for `kassel_scheidemannplatz_hub.glb` (DriveSim 3.0.0):
  - Historic Scheidemannplatz connecting Koenigsplatz / Treppenstrasse <-> Kulturbahnhof!
  - ZERO groundMask! Conforms tightly to exact FSB terrain/road surface & rails.json.gz y_rail.
  - Signature black-and-white PolyHaven granite checkerboard plaza paving on the NW, SW, and NE
    pedestrian forecourts (strictly off live roadways!) + circular raised lawn planter rings
    with dark curved granite bench copings (0 baked trees!) + sleek silver-white & anthracite
    cylindrical designer light columns (exact match to scheidemann2 & ref_scheidemann_wide!).
  - Exact 1:1 3D grooved tram rails (Rillenschienen) locked +-0.000 m across the Scheidemannplatz
    junction & Kurfuerstenstrasse approach + high overhead cross-span catenary wires (y_rail+6.34 m).
  - Both real Scheidemannplatz tram platforms (stops.json.gz) with white tactile strips,
    anthracite/glass KVG shelters, photo-verified cantilevered silver-post flag-mounted KVG DFIs
    facing ALONG each platform, tall royal-blue KVG 'HH' monoliths facing ALONG each platform,
    plus the freestanding royal-blue 'HH' monolith on the NW checkerboard plaza!
  - Photo-verified Scheidemannplatz hero architecture:
      * SW corner (Staendeplatz 2): Iconic 'HANDWERKSKAMMER' with dark stone colonnade arcade,
        bold gold lettering, 'SIGNAL IDUNA' fascia & attached 2-story Guild Mosaic Pavilion!
      * NE corner (strictly Z <= -7130, 0 overlap with kassel_treppenstrasse!):
        6-story cream-travertine 'VOLKSBANK KASSEL' courtyard modernist block +
        iconic 9-story grey concrete vertical-fin Scheidemannplatz Hochhaus!
      * NW corner (Kurfuerstenstrasse 1-5): Sweeping curved 5-story modernist commercial ensemble!
  - Strictly clear of kassel_treppenstrasse, kassel_kulturbahnhof_treppenstrasse & Staendehaus!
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
import kvg_dfi_helper as kdfi

Z_UP = cg.Z_UP
TEX_DIR = cg.TEX_DIR

ANCHOR_X, ANCHOR_Z = 6312.0, -7118.0


def build_materials():
    mats, M, reg = cg.build_base_materials("SCH", "atlas_scheidemannplatz.png")
    reg("plaza_granite", cg.make_pbr_mat(
        "SCH_PlazaGranite",
        os.path.join(TEX_DIR, "cg_plaza_granite.jpg"),
        os.path.join(TEX_DIR, "cg_plaza_granite_nor.jpg"),
        normal_str=0.55, rough_val=0.80, spec=0.24,
    ))
    reg("checker_plaza", cg.make_pbr_mat(
        "SCH_CheckerPlaza",
        os.path.join(TEX_DIR, "cg_checker_plaza.jpg"),
        os.path.join(TEX_DIR, "cg_checker_plaza_nor.jpg"),
        normal_str=0.45, rough_val=0.72, spec=0.28,
    ))
    reg("cobble_basalt", cg.make_pbr_mat(
        "SCH_CobbleBasalt",
        os.path.join(TEX_DIR, "cg_cobble_basalt.jpg"),
        os.path.join(TEX_DIR, "cg_cobble_basalt_nor.jpg"),
        normal_str=0.76, rough_val=0.76, spec=0.28,
    ))
    reg("asphalt", cg.make_pbr_mat(
        "SCH_Asphalt",
        os.path.join(TEX_DIR, "cg_asphalt.jpg"),
        os.path.join(TEX_DIR, "cg_asphalt_nor.jpg"),
        normal_str=0.42, rough_val=0.85, spec=0.20,
    ))
    reg("park_grass", cg.make_pbr_mat(
        "SCH_ParkGrass",
        os.path.join(TEX_DIR, "cg_park_grass.jpg"),
        os.path.join(TEX_DIR, "cg_park_grass_nor.jpg"),
        normal_str=0.58, rough_val=0.88, spec=0.14,
    ))
    reg("concrete_mod", cg.make_pbr_mat(
        "SCH_ConcreteMod",
        os.path.join(TEX_DIR, "cg_concrete_mod.jpg"),
        os.path.join(TEX_DIR, "cg_concrete_mod_nor.jpg"),
        normal_str=0.55, rough_val=0.78, spec=0.22,
    ))
    reg("sandstone_buff", cg.make_pbr_mat(
        "SCH_SandstoneBuff",
        os.path.join(TEX_DIR, "cg_sandstone_buff.jpg"),
        os.path.join(TEX_DIR, "cg_sandstone_warm_nor.jpg"),
        normal_str=0.52, rough_val=0.80, spec=0.20,
    ))
    reg("plaster_white", cg.make_pbr_mat(
        "SCH_PlasterWhite",
        os.path.join(TEX_DIR, "cg_plaster_white.jpg"),
        os.path.join(TEX_DIR, "cg_plaster_nor.jpg"),
        normal_str=0.35, rough_val=0.82, spec=0.18,
    ))
    reg("plaster_cream", cg.make_pbr_mat(
        "SCH_PlasterCream",
        os.path.join(TEX_DIR, "cg_plaster_cream.jpg"),
        os.path.join(TEX_DIR, "cg_plaster_nor.jpg"),
        normal_str=0.36, rough_val=0.82, spec=0.18,
    ))
    reg("plaster_grey", cg.make_pbr_mat(
        "SCH_PlasterGrey",
        os.path.join(TEX_DIR, "cg_plaster_grey.jpg"),
        os.path.join(TEX_DIR, "cg_plaster_nor.jpg"),
        normal_str=0.38, rough_val=0.80, spec=0.20,
    ))
    reg("roof_slate", cg.make_pbr_mat(
        "SCH_RoofSlate",
        os.path.join(TEX_DIR, "cg_roof_slate.jpg"),
        os.path.join(TEX_DIR, "cg_roof_slate_nor.jpg"),
        normal_str=0.65, rough_val=0.72, spec=0.26,
    ))
    return mats, M


def add_circular_lawn_planter(mb: cg.MeshBuilder, fr: cg.LocalFrame, samp, wx: float, wz: float,
                              radius: float, M: dict):
    """
    Signature Scheidemannplatz circular raised green lawn planter with dark curved concrete
    bench coping (exact match to scheidemann2__Scheidemannplatz_Kassel.JPG & ref_scheidemann_wide.jpg!).
    ZERO baked geometric trees!
    """
    y_max = samp.surface_at(wx, wz)
    for k in range(12):
        a = 2.0 * math.pi * k / 12
        y_max = max(y_max, samp.surface_at(wx + math.cos(a) * radius, wz - math.sin(a) * radius))
    c = fr.pt(wx, wz, y_max + 0.04)
    # Recessed lower dark plinth skirt (-0.45 .. +0.34 m) + overhanging curved dark granite bench rim (+0.34 .. +0.46 m)
    mb.add_cyl(c - Z_UP * 0.45, c + Z_UP * 0.34, radius - 0.14, radius - 0.14, 24, M["anthracite"], smooth=True)
    mb.add_cyl(c + Z_UP * 0.34, c + Z_UP * 0.46, radius + 0.06, radius + 0.04, 24, M["curb_granite"], smooth=True)
    # Inner lush green PolyHaven park lawn slightly mounded in the center
    mb.add_cyl(c + Z_UP * 0.34, c + Z_UP * 0.47, radius - 0.38, radius - 0.42, 24, M["park_grass"], smooth=True)


def add_scheidemann_light_column(mb: cg.MeshBuilder, base: Vector, M: dict, h: float = 6.6):
    """Sleek modern Scheidemannplatz cylindrical anthracite-and-white designer light column (ref_scheidemann_wide.jpg!)."""
    mb.add_cyl(base - Z_UP * 0.25, base + Z_UP * 2.40, 0.12, 0.12, 10, M["anthracite"])
    mb.add_cyl(base + Z_UP * 2.40, base + Z_UP * (h - 0.45), 0.12, 0.12, 10, M["globe_glow"])
    mb.add_cyl(base + Z_UP * (h - 0.45), base + Z_UP * h, 0.13, 0.10, 10, M["anthracite"])


def add_handwerkskammer(mb: cg.MeshBuilder, fr: cg.LocalFrame, samp, M: dict):
    """
    Iconic 'HANDWERKSKAMMER' building at Staendeplatz 2 (SW corner of Scheidemannplatz,
    exact 1:1 match to scheidemann2__Scheidemannplatz_Kassel.JPG & ref_scheidemann_wide.jpg!):
      - Deep dark-stone ground-floor colonnade arcade with 8 bold anthracite square pillars
      - Recessed full-height glazed lobby & revolving glass entrance behind the colonnade
      - Pale off-white/cream 3-story upper facade with crisp dark-framed square windows
      - Bold metallic gold 'HANDWERKSKAMMER' fascia + crisp blue 'SIGNAL IDUNA' sign
      - Setback rooftop terrace penthouse
      - Attached 2-story Craft Guild Mosaic Pavilion ('Zunftbilder') on its NW flank!
    """
    wx, wz = 6265.0, -7097.5
    yaw = math.radians(45.0)  # +U = NE along Staendeplatz, +V = NW facing Akazienweg; -V = SE facing Staendeplatz!
    u = Vector((math.cos(yaw), math.sin(yaw), 0.0))
    v = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
    wy = samp.height_at(wx, wz)
    base = fr.pt(wx, wz, wy)
    L, W = 38.0, 21.0
    hl, hw = L * 0.5, W * 0.5
    col_h = 4.6
    eave_h = 16.4

    # Deep -4.2 m plinth skirt
    mb.add_box(base - Z_UP * 1.95, Vector((L + 0.2, W + 0.2, 4.3)), yaw, M["curb_granite"], 3.0)
    # Recessed ground-floor glazed storefront & warm lit lobby behind the SE (-V) and NE (+U) colonnade!
    mb.add_box(base + v * 1.15 - u * 1.0 + Z_UP * (col_h * 0.5), Vector((L - 3.6, W - 3.4, col_h)), yaw, M["glass_dark"], 2.8)
    mb.add_box(base - v * (hw - 2.35) + Z_UP * (col_h * 0.45), Vector((L - 4.8, 0.14, col_h - 0.5)), yaw, M["shop_warm"], 2.4)
    # Bold dark anthracite square stone colonnade pillars along SE (-V) front & NE (+U) Scheidemannplatz facade!
    for i in range(8):
        lu = -hl + 1.2 + i * ((L - 2.4) / 7.0)
        mb.add_box(base + u * lu - v * (hw - 0.45) + Z_UP * (col_h * 0.5), Vector((0.68, 0.68, col_h)), yaw, M["anthracite"], 1.5)
    for j in range(1, 5):
        lv = -hw + 1.2 + j * ((W - 2.4) / 4.0)
        mb.add_box(base + u * (hl - 0.45) + v * lv + Z_UP * (col_h * 0.5), Vector((0.68, 0.68, col_h)), yaw, M["anthracite"], 1.5)

    # Upper 3 pale cream-white stories (z = 4.6 .. 16.4 m) projecting cleanly over the colonnade!
    mb.add_box(base + Z_UP * (0.5 * (col_h + eave_h)), Vector((L - 0.46, W - 0.46, eave_h - col_h - 0.1)), yaw, M["glass_dark"], 3.0)
    # Horizontal floor bands & piers across all 4 upper facades
    for sv in (-1.0, 1.0):
        for i in range(11):
            lu = -hl + i * (L / 10.0)
            pw = 1.05 if (i == 0 or i == 10) else 0.92
            mb.add_box(base + u * lu + v * (sv * (hw - 0.14)) + Z_UP * (0.5 * (col_h + eave_h)),
                       Vector((pw, 0.30, eave_h - col_h)), yaw, M["plaster_cream"], 3.2)
    for su in (-1.0, 1.0):
        for j in range(7):
            lv = -hw + j * (W / 6.0)
            pw = 1.05 if (j == 0 or j == 6) else 0.92
            mb.add_box(base + u * (su * (hl - 0.14)) + v * lv + Z_UP * (0.5 * (col_h + eave_h)),
                       Vector((0.30, pw, eave_h - col_h)), yaw, M["plaster_cream"], 3.2)
    for fz, bh in [(col_h + 0.72, 1.48), (col_h + 4.05, 1.32), (col_h + 7.55, 1.32), (eave_h - 0.55, 1.15)]:
        for sv in (-1.0, 1.0):
            mb.add_box(base + v * (sv * (hw - 0.14)) + Z_UP * fz, Vector((L + 0.04, 0.32, bh)), yaw, M["plaster_cream"], 3.2)
        for su in (-1.0, 1.0):
            mb.add_box(base + u * (su * (hl - 0.14)) + Z_UP * fz, Vector((0.32, W + 0.04, bh)), yaw, M["plaster_cream"], 3.2)

    # BOLD GOLD 'HANDWERKSKAMMER' FASCIA ON BOTH SE & NE COLONNADE FRIEZES + 'SIGNAL IDUNA' UPPER SIGN!
    mb.add_sign_panel(base - v * (hw + 0.16) + Z_UP * (col_h + 0.78), -v, 18.5, 1.25, cg.SCHEIDEMANN_UV["hwk"],
                      M["atlas"], M["plaster_cream"], depth=0.08)
    mb.add_sign_panel(base + u * (hl + 0.16) + Z_UP * (col_h + 0.78), u, 16.0, 1.25, cg.SCHEIDEMANN_UV["hwk"],
                      M["atlas"], M["plaster_cream"], depth=0.08)
    mb.add_sign_panel(base - v * (hw + 0.16) + u * 8.5 + Z_UP * (col_h + 7.65), -v, 6.8, 1.10, cg.SCHEIDEMANN_UV["signal_iduna"],
                      M["atlas"], M["plaster_cream"], depth=0.08)

    # Roof cornice & recessed 5th-story penthouse
    mb.add_box(base + Z_UP * (eave_h + 0.15), Vector((L + 0.45, W + 0.45, 0.34)), yaw, M["tactile_white"], 2.8)
    mb.add_box(base + Z_UP * (eave_h + 1.65), Vector((L * 0.72, W * 0.62, 2.7)), yaw, M["glass_dark"], 2.8)
    mb.add_box(base + Z_UP * (eave_h + 3.08), Vector((L * 0.78, W * 0.68, 0.28)), yaw, M["anthracite"], 2.8)

    # ATTACHED 2-STORY CRAFT GUILD MOSAIC PAVILION ('Zunftbilder', background of scheidemann2!)
    mp_c = fr.terrain_pt(6253.5, -7114.5)
    myaw = math.radians(-10.0)
    mu = Vector((math.cos(myaw), math.sin(myaw), 0.0))
    mv = Vector((-math.sin(myaw), math.cos(myaw), 0.0))
    mb.add_box(mp_c - Z_UP * 1.5, Vector((20.0, 10.5, 3.4)), myaw, M["curb_granite"], 2.5)
    mb.add_box(mp_c + Z_UP * 3.8, Vector((19.8, 10.2, 7.6)), myaw, M["plaster_cream"], 3.0)
    mb.add_box(mp_c + mv * 5.15 + Z_UP * 1.8, Vector((17.5, 0.18, 3.2)), myaw, M["glass_dark"], 2.0)
    # Colorful guild craft mosaic panels lining the upper story!
    mb.add_sign_panel(mp_c + mv * 5.22 + Z_UP * 5.55, mv, 16.5, 2.65, cg.SCHEIDEMANN_UV["mosaics"],
                      M["atlas"], M["plaster_cream"], depth=0.08)
    mb.add_hip_roof(mp_c, mu, mv, 20.6, 11.0, 7.6, 10.4, M["roof_slate"], ridge_ratio=0.76, uv_s=3.2)


def add_ne_volksbank_and_hochhaus(mb: cg.MeshBuilder, fr: cg.LocalFrame, samp, M: dict):
    """
    Iconic NE Scheidemannplatz 1950s Modernist Pair (strictly Z <= -7130, 0 overlap with Treppenstrasse!):
      1. 6-story cream-travertine 'VOLKSBANK KASSEL' courtyard modernist block (ref_volksbank_sp.jpg!)
      2. Iconic 9-story grey concrete vertical-fin Scheidemannplatz Hochhaus (ref_scheidemann_wide.jpg!)
    """
    # 1. VOLKSBANK KASSEL (6-story cream-travertine modernist block @ 6347, -7152, strictly Z <= -7132!)
    vx, vz = 6347.0, -7152.0
    vyaw = math.radians(45.0)
    vu = Vector((math.cos(vyaw), math.sin(vyaw), 0.0))
    vv = Vector((-math.sin(vyaw), math.cos(vyaw), 0.0))
    vb = fr.terrain_pt(vx, vz)
    VL, VW, VH = 24.5, 20.5, 21.4
    hl, hw = VL * 0.5, VW * 0.5

    mb.add_box(vb - Z_UP * 1.85, Vector((VL + 0.2, VW + 0.2, 4.2)), vyaw, M["curb_granite"], 3.0)
    mb.add_box(vb + Z_UP * (0.5 * VH), Vector((VL - 0.5, VW - 0.5, VH - 0.15)), vyaw, M["glass_dark"], 3.0)
    # Recessed ground-floor bank vitrine
    mb.add_box(vb - vv * (hw - 0.28) + Z_UP * 2.0, Vector((VL - 1.6, 0.14, 3.6)), vyaw, M["shop_warm"], 2.4)
    # Crisp 9-bay rhythmic cream-travertine vertical piers & spandrels (ref_volksbank_sp.jpg!)
    for sv in (-1.0, 1.0):
        for i in range(10):
            lu = -hl + i * (VL / 9.0)
            pw = 1.05 if (i == 0 or i == 9) else 0.66
            mb.add_box(vb + vu * lu + vv * (sv * (hw - 0.14)) + Z_UP * (0.5 * VH),
                       Vector((pw, 0.34, VH)), vyaw, M["sandstone_buff"], 3.2)
    for su in (-1.0, 1.0):
        for j in range(8):
            lv = -hw + j * (VW / 7.0)
            pw = 1.05 if (j == 0 or j == 7) else 0.66
            mb.add_box(vb + vu * (su * (hl - 0.14)) + vv * lv + Z_UP * (0.5 * VH),
                       Vector((0.34, pw, VH)), vyaw, M["sandstone_buff"], 3.2)
    for fl in range(6):
        fz = 4.2 + fl * 3.35
        if fz < VH + 0.2:
            for sv in (-1.0, 1.0):
                mb.add_box(vb + vv * (sv * (hw - 0.14)) + Z_UP * fz, Vector((VL + 0.08, 0.36, 0.96)), vyaw, M["sandstone_buff"], 3.2)
            for su in (-1.0, 1.0):
                mb.add_box(vb + vu * (su * (hl - 0.14)) + Z_UP * fz, Vector((0.36, VW + 0.08, 0.96)), vyaw, M["sandstone_buff"], 3.2)
    # Iconic glazed setback penthouse attic with thin floating cantilevered roof slab!
    mb.add_box(vb + Z_UP * (VH + 0.15), Vector((VL + 0.65, VW + 0.65, 0.34)), vyaw, M["tactile_white"], 2.8)
    mb.add_box(vb + Z_UP * (VH + 1.55), Vector((VL - 2.6, VW - 2.6, 2.55)), vyaw, M["glass_dark"], 2.4)
    mb.add_box(vb + Z_UP * (VH + 2.95), Vector((VL - 1.2, VW - 1.2, 0.26)), vyaw, M["anthracite"], 2.8)
    # 'VOLKSBANK KASSEL' fascia facing Scheidemannplatz (-vv & -vu!)
    mb.add_sign_panel(vb - vv * (hw + 0.20) + Z_UP * 4.25, -vv, 9.6, 1.15, cg.SCHEIDEMANN_UV["volksbank"],
                      M["atlas"], M["kvg_blue"], depth=0.10)
    mb.add_sign_panel(vb - vu * (hl + 0.20) + Z_UP * 4.25, -vu, 8.6, 1.15, cg.SCHEIDEMANN_UV["volksbank"],
                      M["atlas"], M["kvg_blue"], depth=0.10)

    # 2. ICONIC 9-STORY GREY CONCRETE VERTICAL-FIN SCHEIDEMANNPLATZ HOCHHAUS (strictly Z <= -7155!)
    hx, hz = 6366.0, -7177.5
    hb = fr.terrain_pt(hx, hz)
    HL, HW, HH = 20.5, 14.5, 31.6
    hhl, hhw = HL * 0.5, HW * 0.5
    mb.add_box(hb - Z_UP * 1.9, Vector((HL + 0.2, HW + 0.2, 4.2)), vyaw, M["curb_granite"], 3.0)
    mb.add_box(hb + Z_UP * (0.5 * HH), Vector((HL - 0.55, HW - 0.55, HH - 0.15)), vyaw, M["glass_dark"], 3.0)
    mb.add_box(hb - vv * (hhw - 0.30) + Z_UP * 2.1, Vector((HL - 1.8, 0.14, 3.8)), vyaw, M["shop_warm"], 2.4)
    # Bold projecting concrete vertical grid fins (exact ref_scheidemann_wide.jpg!)
    for sv in (-1.0, 1.0):
        for i in range(9):
            lu = -hhl + i * (HL / 8.0)
            pw = 0.85 if (i == 0 or i == 8) else 0.42
            mb.add_box(hb + vu * lu + vv * (sv * (hhw - 0.10)) + Z_UP * (0.5 * HH),
                       Vector((pw, 0.48, HH)), vyaw, M["concrete_mod"], 3.2)
    for su in (-1.0, 1.0):
        for j in range(7):
            lv = -hhw + j * (HW / 6.0)
            pw = 0.85 if (j == 0 or j == 6) else 0.42
            mb.add_box(hb + vu * (su * (hhl - 0.10)) + vv * lv + Z_UP * (0.5 * HH),
                       Vector((0.48, pw, HH)), vyaw, M["concrete_mod"], 3.2)
    for fl in range(10):
        fz = 4.4 + fl * 3.02
        if fz <= HH + 0.2:
            for sv in (-1.0, 1.0):
                mb.add_box(hb + vv * (sv * (hhw - 0.14)) + Z_UP * fz, Vector((HL + 0.08, 0.38, 0.72)), vyaw, M["concrete_mod"], 3.2)
            for su in (-1.0, 1.0):
                mb.add_box(hb + vu * (su * (hhl - 0.14)) + Z_UP * fz, Vector((0.38, HW + 0.08, 0.72)), vyaw, M["concrete_mod"], 3.2)
    # Signature floating cantilevered flat roof slab + mechanical penthouse
    mb.add_box(hb + Z_UP * (HH + 0.24), Vector((HL + 1.4, HW + 1.4, 0.44)), vyaw, M["tactile_white"], 2.8)
    mb.add_box(hb + Z_UP * (HH + 1.75), Vector((HL * 0.56, HW * 0.54, 2.75)), vyaw, M["concrete_mod"], 2.8)


def build_scheidemannplatz():
    cg.clear_scene()
    samp = cg.TerrainRoadSampler(os.path.join(SCRIPT_DIR, "grid_scheidemannplatz.json"))
    fr = cg.LocalFrame(ANCHOR_X, ANCHOR_Z, samp)
    mats, M = build_materials()
    mb = cg.MeshBuilder()

    with open(os.path.join(SCRIPT_DIR, "center_gaps_scene_data.json"), "r", encoding="utf-8") as f:
        sdata = json.load(f)["scheidemannplatz"]

    # ==========================================================================
    # 1. EXACT 1:1 3D GROOVED TRAM RAILS LOCKED +-0.000 m TO rails.json.gz
    #    Clipped strictly WEST of X=6341.0 so ZERO overlap with kassel_treppenstrasse!
    # ==========================================================================
    all_rail_pts = []
    for r_entry in sdata["rails_3d"]:
        pts = [p for p in r_entry["pts"] if 6225.0 <= p[0] <= 6341.0 and -7205.0 <= p[2] <= -7020.0]
        if len(pts) < 2:
            continue
        all_rail_pts.extend(pts)
        mx = sum(p[0] for p in pts) / len(pts)
        mz = sum(p[2] for p in pts) / len(pts)
        in_jct = math.hypot(mx - 6330.0, mz - (-7112.0)) < 25.0
        bed_m = M["asphalt"] if in_jct else M["cobble_basalt"]
        cg.add_grooved_tram_track(mb, fr, pts, M, bed_m, bed_half_w=1.22, add_bed=(r_entry["len"] >= 3.0))

    def nearest_rail_y(wx: float, wz: float) -> float:
        best_d2, best_y = 1e18, samp.surface_at(wx, wz)
        for rx, ry, rz in all_rail_pts:
            d2 = (rx - wx) ** 2 + (rz - wz) ** 2
            if d2 < best_d2:
                best_d2 = d2
                best_y = ry
        return best_y

    # High overhead catenary cross-span poles (y_rail + 6.34 m, ZERO baked contact wire!)
    for (x0, z0), (x1, z1) in [
        ((6270.0, -7074.0), (6288.0, -7056.0)),
        ((6296.0, -7100.0), (6314.0, -7082.0)),
        ((6282.0, -7172.0), (6302.0, -7152.0)),
        ((6254.0, -7198.0), (6274.0, -7178.0)),
        ((6314.0, -7130.0), (6338.0, -7106.0)),
    ]:
        y0, y1 = samp.surface_at(x0, z0), samp.surface_at(x1, z1)
        ym = nearest_rail_y(0.5 * (x0 + x1), 0.5 * (z0 + z1))
        h_w = ym + 6.34
        p0_b, p1_b = fr.pt(x0, z0, y0), fr.pt(x1, z1, y1)
        p0_t, p1_t = fr.pt(x0, z0, h_w + 0.55), fr.pt(x1, z1, h_w + 0.55)
        mb.add_cyl(p0_b - Z_UP * 0.25, p0_t, 0.13, 0.085, 8, M["galv_pole"])
        mb.add_cyl(p1_b - Z_UP * 0.25, p1_t, 0.13, 0.085, 8, M["galv_pole"])
        w0, w1 = fr.pt(x0, z0, h_w), fr.pt(x1, z1, h_w)
        mb.add_cyl(w0, w1, 0.016, 0.016, 5, M["wire_dark"])
        lm = w0.lerp(w1, 0.5) - Z_UP * 0.28
        mb.add_cyl(lm + Z_UP * 0.28, lm, 0.014, 0.014, 4, M["wire_dark"])
        mb.add_cyl(lm, lm - Z_UP * 0.14, 0.28, 0.22, 10, M["galv_pole"])
        mb.add_uv_sphere(lm - Z_UP * 0.16, 0.20, 0.20, 0.08, 0.0, M["globe_glow"], rings=4, segs=8)
        for td in (0.38, 0.62):
            dt = w0.lerp(w1, td)
            mb.add_cyl(dt, Vector((dt.x, dt.y, (ym + 5.62) - fr.ay)), 0.012, 0.012, 4, M["wire_dark"])

    # ==========================================================================
    # 2. SIGNATURE BLACK-AND-WHITE CHECKERBOARD PLAZAS, CIRCULAR LAWN PLANTERS
    #    & MODERN DESIGNER LIGHT COLUMNS (strictly off live roadways, 0 groundMask!)
    # ==========================================================================
    y45 = math.radians(45.0)
    u45 = Vector((math.cos(y45), math.sin(y45), 0.0))
    v45 = Vector((-math.sin(y45), math.cos(y45), 0.0))

    # A. NW Scheidemannplatz Checkerboard Plaza (between Kurfuerstenstr. & Staendeplatz 2!)
    cg.add_terrain_grid_patch(mb, fr, samp, 6294.5, -7117.5, u45, v45, 22.0, 15.0, 12, 8,
                              M["checker_plaza"], dy=0.060, uv_scale=2.2, skirt=0.45, use_surf=True)
    add_circular_lawn_planter(mb, fr, samp, 6293.0, -7116.0, 4.3, M)

    # B. SW Handwerkskammer Checkerboard Forecourt (in front of Staendeplatz 2 colonnade!)
    cg.add_terrain_grid_patch(mb, fr, samp, 6278.5, -7082.5, u45, v45, 34.0, 11.0, 14, 6,
                              M["checker_plaza"], dy=0.060, uv_scale=2.2, skirt=0.45, use_surf=True)
    add_circular_lawn_planter(mb, fr, samp, 6283.0, -7087.0, 3.4, M)

    # C. NE Volksbank Checkerboard Forecourt (strictly Z <= -7130!)
    cg.add_terrain_grid_patch(mb, fr, samp, 6335.5, -7140.5, u45, v45, 22.0, 11.0, 12, 6,
                              M["checker_plaza"], dy=0.060, uv_scale=2.2, skirt=0.45, use_surf=True)

    # Tall sleek silver-white & anthracite Scheidemannplatz designer light columns (ref_scheidemann_wide!)
    for lx, lz in [
        (6301.5, -7112.0), (6289.0, -7123.5), (6285.5, -7108.0),
        (6286.5, -7082.0), (6271.5, -7074.5), (6329.5, -7135.5), (6341.0, -7144.5),
    ]:
        add_scheidemann_light_column(mb, fr.surf_pt(lx, lz, 0.04), M, h=6.6)

    # Freestanding royal-blue KVG 'HH' monolith totem on NW Scheidemannplatz plaza (ref_scheidemann_wide left!)
    pl_tot = fr.surf_pt(6304.0, -7113.5, 0.05)
    kdfi.add_kvg_hh_monolith(
        mb, pl_tot, u45,
        lambda c, fd, w, h, th: mb.add_sign_panel(c, fd, w, h, cg.SCHEIDEMANN_UV["totem"], M["atlas"], M["kvg_blue"], th, double_sided=True),
        mat_blue=M["kvg_blue"], mat_dark=M["anthracite"],
        mat_yellow=M["kvg_yellow"], mat_white=M["tactile_white"], mat_green=M["kvg_green"],
    )
    # Classic dark-blue 'Scheidemannplatz' street sign post
    sp_st = fr.surf_pt(6299.5, -7107.0, 0.04)
    mb.add_cyl(sp_st, sp_st + Z_UP * 2.60, 0.036, 0.036, 6, M["galv_pole"])
    mb.add_sign_panel(sp_st + Z_UP * 2.40, v45, 1.05, 0.24, cg.SCHEIDEMANN_UV["street_sp"],
                      M["atlas"], M["kvg_blue"], depth=0.04, double_sided=True)

    # ==========================================================================
    # 3. BOTH REAL SCHEIDEMANNPLATZ TRAM PLATFORMS (stops.json.gz)
    #    Exact cantilevered silver-post KVG DFIs + royal-blue 'HH' monoliths facing ALONG platform!
    # ==========================================================================
    for pi, pl in enumerate(sdata["platforms"]):
        ctr, along, perp, pl_L, pl_W = cg.add_kvg_platform_from_poly(mb, fr, samp, pl["poly"], M, h_above=0.20, max_w=3.6, min_w=2.4)
        if ctr is None:
            continue
        # Point toward_track toward the tram centerline between the twin platforms
        mid_trk = fr.pt(6278.7, -7060.0, samp.surface_at(6278.7, -7060.0))
        to_trk = perp if Vector((mid_trk.x - ctr.x, mid_trk.y - ctr.y, 0.0)).dot(perp) >= 0 else -perp
        if along.dot(u45) < 0:
            along = -along
        cg.add_kvg_stop_furniture(
            mb, ctr, along, to_trk, M,
            uv_dfi=cg.SCHEIDEMANN_UV["dfi"],
            uv_totem=cg.SCHEIDEMANN_UV["totem"],
            uv_hdr=cg.SCHEIDEMANN_UV["hdr_stop"],
            uv_ticket=cg.SCHEIDEMANN_UV["ticket"],
            add_shelter=True, add_dfi=True, add_totem=True,
            add_ticket=(pi == 0), add_guardrail=True,
            sh_len=5.4, dfi_off=min(6.4, pl_L * 0.24), totem_off=-min(6.4, pl_L * 0.24),
        )

    # ==========================================================================
    # 4. PHOTO-VERIFIED SCHEIDEMANNPLATZ ARCHITECTURE
    # ==========================================================================
    # A. SW Hero: Iconic HANDWERKSKAMMER + Craft Guild Mosaic Pavilion (Staendeplatz 2!)
    add_handwerkskammer(mb, fr, samp, M)

    # B. NE Hero Pair: Volksbank Kassel 6-story Courtyard Block + 9-story Scheidemannplatz Hochhaus!
    add_ne_volksbank_and_hochhaus(mb, fr, samp, M)

    # C. NW Sweeping Modernist Commercial Ensemble (Kurfuerstenstrasse 1-5, clear of Kulturbahnhof!)
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6250.0, -7155.0), 34.0, 15.5, math.radians(-42.0), 5,
        M["plaster_white"], M["roof_slate"], M, pitched_roof=False, front_side=+1.0,
        sign_uv=cg.SCHEIDEMANN_UV["kurfuersten"], sign_w=8.2, sign_h=1.25, penthouse=True,
    )
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6221.0, -7182.0), 34.0, 15.5, math.radians(-30.0), 5,
        M["plaster_grey"], M["roof_slate"], M, pitched_roof=False, front_side=+1.0,
        penthouse=True, has_balconies=True,
    )
    # West framing apartment block on Koelnische Strasse 25 (B5 @ 6204.9, -7123.4)
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6205.0, -7123.5), 22.0, 11.5, math.radians(10.5), 5,
        M["plaster_cream"], M["roof_slate"], M, pitched_roof=True, front_side=+1.0,
    )

    return cg.export_glb(mb, mats, "Kassel_Scheidemannplatz_Hub", "kassel_scheidemannplatz_hub")


if __name__ == "__main__":
    build_scheidemannplatz()
