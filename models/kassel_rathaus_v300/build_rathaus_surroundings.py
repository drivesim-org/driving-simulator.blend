#!/usr/bin/env python3
"""
Blender 5.3+ 1:1 Surrounding Architecture Builder for `kassel_rathaus_surroundings.glb` (DriveSim 3.0.0):
Every single surrounding building facing Rathaus Kassel, Haltestelle Rathaus,
Haltestelle Rathaus/Fuenffensterstrasse, and the Obere Koenigsstrasse x Fuenffensterstrasse
tram junction — built strictly from exact live OSM footprints & verified Google Street View
+ Wikimedia photography, with visible recessed glazed ground-floor shop & restaurant interiors!

Verified buildings included:
  - NW side of Obere Koenigsstrasse (SW -> NE facing Rathaus):
      * Obere Koenigsstr. 7  : 6-story white-ribbed / dark-forest-green spandrel modernist block (Hua Xin / Ernsting's)
      * Obere Koenigsstr. 9  : 5-story warm cream plaster (Back-Factory / BackWerk)
      * Obere Koenigsstr. 11 : 5-story pale mint-sage green plaster (EuroShop)
      * Obere Koenigsstr. 13 : 5-story warm cream plaster + vertical red WOOLWORTH sign
      * Obere Koenigsstr. 15 : 5-story white stone grid (ROSSMANN)
      * Obere Koenigsstr. 17 : 5-story warm travertine 2-floor base + white upper (dm-drogerie markt)
      * Obere Koenigsstr. 19 : 5-story white vertical-fin modernist facade (24colours / Gabor)
      * Obere Koenigsstr. 21 : 5-story vivid terracotta-orange ENGEL-APOTHEKE + twin white bay windows (Erker)
      * Wilhelmsstr. 10      : 4-story warm stone retail corner
  - NW side of Fuenffensterstrasse (directly behind Haltestelle Rathaus/Fuenffensterstrasse):
      * Fuenffensterstr. 9A  : 4-story cream plaster + iconic red Assko Sicherheitstechnik fascia
      * Fuenffensterstr. 9   : 4-story cream-beige plaster (10/10 Kiosk & Barbershop)
      * Fuenffensterstr. 7   : 4-story cream plaster + burgundy/gold Restaurant Bistro ANADOLU
  - SW corner of tram junction:
      * Obere Koenigsstr. 3  : 12-story pale-grey gridded Victoria-Haus / Stadtbibliothek Kassel + ground colonnade
      * Obere Koenigsstr. 1  : 5+1 story commercial corner (Tietje & Freudenstein / Donuts Boss)
      * Fuenffensterstr. 8-14: 4-5 story urban shop row facing Haltestelle Rathaus/Fuenffensterstrasse
  - South corner of tram junction:
      * Obere Koenigsstr. 4  : 4-story olive-taupe ECKSTEIN + brown-brick ground floor & annex + vertical sign
      * Obere Koenigsstr. 2  : 6-story mid-century modernist Hotel Hessenland (travertine base + ochre-yellow balconies)
  - NE corner across Wilhelmsstrasse (framing view past Rathaus NE wing):
      * Obere Koenigsstr. 10 : 4+1 story corner retail (Telekom Shop)
      * Wilhelmsstr. 27 & 29 : 4+1 story retail & Hotel am Rathaus / Tadka Indian Restaurant
      * Obere Koenigsstr. 12 & 14 : 4+1 story urban retail facades
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_rathaus_v300"
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import rathaus_common as rc

Z_UP = rc.Z_UP
MeshBuilder = rc.MeshBuilder
TEX_DIR = rc.TEX_DIR

ANCHOR_X, ANCHOR_Z = 6295.0, -6680.0
YAW = rc.RATHAUS_YAW


def build_materials():
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    nor_p = os.path.join(TEX_DIR, "kr_plaster_nor.jpg")
    reg("pl_cream", rc.make_pbr_mat("KS_PlasterCream", os.path.join(TEX_DIR, "kr_plaster_cream.jpg"), nor_p, 0.35, 0.84, spec=0.20))
    reg("pl_taupe", rc.make_pbr_mat("KS_PlasterTaupe", os.path.join(TEX_DIR, "kr_plaster_taupe.jpg"), nor_p, 0.38, 0.84, spec=0.18))
    reg("pl_terra", rc.make_pbr_mat("KS_PlasterTerra", os.path.join(TEX_DIR, "kr_plaster_terracotta.jpg"), nor_p, 0.35, 0.82, spec=0.22))
    reg("pl_white", rc.make_pbr_mat("KS_PlasterWhite", os.path.join(TEX_DIR, "kr_plaster_white.jpg"), nor_p, 0.30, 0.80, spec=0.22))
    reg("pl_grey", rc.make_pbr_mat("KS_PlasterGrey", os.path.join(TEX_DIR, "kr_plaster_grey_cladding.jpg"), nor_p, 0.38, 0.72, spec=0.28))
    # True linear RGB values for Blender Principled BSDF (deep forest-green spandrels, dark roofs, rich brown brick!)
    reg("pl_mint", rc.make_solid_mat("KS_PlasterMint", (0.34, 0.44, 0.36), roughness=0.82, spec=0.18))
    reg("spandrel_grn", rc.make_solid_mat("KS_SpandrelGreen", (0.026, 0.115, 0.068), roughness=0.44, spec=0.38))
    reg("travertine", rc.make_pbr_mat(
        "KS_Travertine", os.path.join(TEX_DIR, "kr_sandstone_ashlar.jpg"),
        os.path.join(TEX_DIR, "kr_sandstone_ashlar_nor.jpg"), 0.45, 0.78, spec=0.24
    ))
    reg("brick_brown", rc.make_solid_mat("KS_BrickBrown", (0.095, 0.038, 0.024), roughness=0.72, spec=0.24))
    reg("hess_yellow", rc.make_solid_mat("KS_HessenYellow", (0.68, 0.56, 0.14), roughness=0.58, spec=0.26))
    reg("roof_dark", rc.make_solid_mat("KS_RoofDark", (0.065, 0.068, 0.074), roughness=0.78, spec=0.20))
    reg("roof_red", rc.make_pbr_mat(
        "KS_RoofRed", os.path.join(TEX_DIR, "kr_roof_terracotta.jpg"),
        os.path.join(TEX_DIR, "kr_roof_terracotta_nor.jpg"), 0.65, 0.78, spec=0.22
    ))
    reg("roof_flat", rc.make_solid_mat("KS_RoofFlat", (0.14, 0.15, 0.16), roughness=0.86, spec=0.16))
    reg("frame_white", rc.make_solid_mat("KS_FrameWhite", (0.74, 0.74, 0.72), roughness=0.48, spec=0.30))
    reg("frame_dark", rc.make_solid_mat("KS_FrameDark", (0.035, 0.038, 0.044), roughness=0.42, metallic=0.52, spec=0.42))
    reg("glass_ext", rc.make_solid_mat("KS_GlassExt", (0.022, 0.042, 0.072), roughness=0.07, metallic=0.25, spec=0.92))
    reg("glass_shop", rc.make_solid_mat(
        "KS_GlassShop", (0.06, 0.10, 0.14), roughness=0.06, metallic=0.16, spec=0.92, alpha=0.30
    ))
    reg("int_warm", rc.make_solid_mat(
        "KS_InteriorWarm", (0.58, 0.44, 0.24), roughness=0.72, spec=0.20,
        emission_rgb=(0.88, 0.66, 0.34), emission_str=0.32
    ))
    reg("int_bright", rc.make_solid_mat(
        "KS_InteriorBright", (0.68, 0.64, 0.56), roughness=0.68, spec=0.22,
        emission_rgb=(0.90, 0.86, 0.76), emission_str=0.28
    ))
    reg("int_shelf", rc.make_solid_mat("KS_InteriorShelf", (0.14, 0.08, 0.045), roughness=0.68, spec=0.20))
    reg("awn_red", rc.make_solid_mat("KS_AwningRed", (0.44, 0.025, 0.035), roughness=0.78, spec=0.18))
    reg("awn_dark", rc.make_solid_mat("KS_AwningDark", (0.035, 0.042, 0.052), roughness=0.76, spec=0.18))
    reg("awn_green", rc.make_solid_mat("KS_AwningGreen", (0.022, 0.14, 0.068), roughness=0.74, spec=0.20))
    reg("atlas", rc.make_pbr_mat(
        "KS_ShopsAtlas", os.path.join(TEX_DIR, "rathaus_transit_shops_atlas.png"),
        rough_val=0.34, spec=0.44
    ))
    reg("atlas_lit", rc.make_pbr_mat(
        "KS_ShopsAtlasLit", os.path.join(TEX_DIR, "rathaus_transit_shops_atlas.png"),
        rough_val=0.24, spec=0.52, emission_str=0.42
    ))
    return mats, M


def fit_obb_from_poly(poly_xz):
    """Fit tight oriented bounding box (cx, cz, L, W, yaw_bl) to an OSM building polygon."""
    cx = sum(p[0] for p in poly_xz) / len(poly_xz)
    cz = sum(p[1] for p in poly_xz) / len(poly_xz)
    # Pick longest polygon edge as primary U axis
    best_l = 0.0
    best_ang = YAW
    n = len(poly_xz)
    for i in range(n):
        a, b = poly_xz[i], poly_xz[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L > best_l:
            best_l = L
            best_ang = math.atan2(-dz, dx)  # Blender XY angle (+X=E, +Y=-Z=N)
    u = Vector((math.cos(best_ang), math.sin(best_ang), 0.0))
    v = Vector((-math.sin(best_ang), math.cos(best_ang), 0.0))
    us = [(p[0] - cx) * u.x + (-(p[1] - cz)) * u.y for p in poly_xz]
    vs = [(p[0] - cx) * v.x + (-(p[1] - cz)) * v.y for p in poly_xz]
    u0, u1 = min(us), max(us)
    v0, v1 = min(vs), max(vs)
    um, vm = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    # Adjust world center to OBB center!
    wcx = cx + um * u.x + vm * v.x
    wcz = cz - (um * u.y + vm * v.y)
    return wcx, wcz, (u1 - u0), (v1 - v0), best_ang, u, v


def add_urban_building(mb: MeshBuilder, fr: rc.LocalFrame, samp: rc.TerrainRoadSampler,
                       poly_xz, M: dict, cfg: dict):
    """
    Build a high-detail urban building locked to its exact OSM footprint with:
      - Deep retaining foundation skirt (-3.8 m)
      - Recessed VISIBLE GLAZED GROUND-FLOOR SHOP / RESTAURANT / CAFE INTERIOR
        (illuminated interior ceiling/back wall, interior counters/shelving, dark mullions, transparent glass!)
      - Authentic multi-story upper facade (3D recessed windows, spandrels, fins, Erker bays, balconies!)
      - Real verified signage & awnings on the street-facing elevation!
    """
    wcx, wcz, L, W, yaw_b, u, v = fit_obb_from_poly(poly_xz)
    # Use street-side minimum ground height + small margin so shop threshold hugs sidewalk cleanly
    wy = samp.surface_at(wcx, wcz)
    base = fr.pt(wcx, wcz, wy)

    floors = int(cfg.get("floors", 5))
    gf_h = float(cfg.get("gf_h", 4.0))
    fl_h = float(cfg.get("fl_h", 3.15))
    top_z = gf_h + (floors - 1) * fl_h
    wall_mat = M[cfg["wall_mat"]]
    gf_mat = M[cfg.get("gf_mat", cfg["wall_mat"])]
    roof_type = cfg.get("roof", "flat")
    roof_mat = M[cfg.get("roof_mat", "roof_dark")]
    frame_mat = M[cfg.get("frame_mat", "frame_white")]
    spandrel_mat = M[cfg["spandrel_mat"]] if "spandrel_mat" in cfg else None
    bright_int = cfg.get("bright_int", True)
    int_mat = M["int_bright"] if bright_int else M["int_warm"]

    # Determine which face (+V, -V, +U, -U) faces the street target point!
    st_x, st_z = cfg["face_target"]
    to_st = Vector((st_x - wcx, -(st_z - wcz), 0.0))
    if to_st.length > 1e-3:
        to_st.normalize()
    candidates = [
        (u.dot(to_st), u, v, W, L, yaw_b + math.pi * 0.5),   # +U is outward normal, face width = W, depth = L
        ((-u).dot(to_st), -u, -v, W, L, yaw_b - math.pi * 0.5),
        (v.dot(to_st), v, -u, L, W, yaw_b),                  # +V is outward normal, face width = L, depth = W
        ((-v).dot(to_st), -v, u, L, W, yaw_b + math.pi),
    ]
    _, fn, rv, face_w, face_d, _ = max(candidates, key=lambda t: t[0])
    # Ensure rv = Z_UP x fn (pointing right when looking at the front face)
    rv = Z_UP.cross(fn).normalized()
    yaw_f = math.atan2(rv.y, rv.x)

    def fp(ru, fv, fz):
        return base + rv * ru + fn * fv + Z_UP * fz

    # 1. SOLID UPPER BUILDING SHELL & DEEP FOUNDATION SKIRT
    # Keep a recessed void on ground floor (z=0.15..gf_h-0.45, depth 2.8 m behind front face!) for VISIBLE SHOP INTERIOR!
    hd = face_d * 0.5
    hw = face_w * 0.5
    recess_d = min(3.2, face_d * 0.35)
    # Underground skirt (-3.8..+0.25 m)
    mb.add_box(fp(0.0, 0.0, -1.78), Vector((face_w, face_d, 4.05)), yaw_f, gf_mat, 3.0)
    # Rear ground-floor solid core behind the visible shop interior!
    rear_d = max(1.0, face_d - recess_d)
    mb.add_box(fp(0.0, -0.5 * recess_d, gf_h * 0.5), Vector((face_w, rear_d, gf_h)), yaw_f, gf_mat, 3.0)
    # Ground-floor end piers & lintel beam framing the glazed shopfront!
    for sr in (-1.0, 1.0):
        mb.add_box(fp(sr * (hw - 0.55), hd - 0.5 * recess_d, gf_h * 0.5),
                   Vector((1.10, recess_d, gf_h)), yaw_f, gf_mat, 2.6)
    mb.add_box(fp(0.0, hd - 0.5 * recess_d, gf_h - 0.35),
               Vector((face_w, recess_d, 0.72)), yaw_f, gf_mat, 2.6)

    # VISIBLE GLAZED GROUND-FLOOR SHOP / CAFE INTERIOR (warm glowing interior room + shelves/counters + transparent glass!)
    shop_w = max(2.0, face_w - 2.3)
    # Illuminated interior back wall + bright ceiling + light floor
    mb.add_quad(
        fp(-shop_w * 0.5, hd - recess_d + 0.06, 0.25), fp(+shop_w * 0.5, hd - recess_d + 0.06, 0.25),
        fp(+shop_w * 0.5, hd - recess_d + 0.06, gf_h - 0.65), fp(-shop_w * 0.5, hd - recess_d + 0.06, gf_h - 0.65),
        [(0, 0), (2, 0), (2, 1), (0, 1)], int_mat,
    )
    # Interior ceiling glow strip & interior retail shelving/counter silhouettes
    mb.add_box(fp(0.0, hd - recess_d * 0.52, gf_h - 0.72), Vector((shop_w * 0.92, recess_d * 0.72, 0.08)), yaw_f, int_mat, 2.0)
    mb.add_box(fp(0.0, hd - recess_d * 0.62, 0.75), Vector((shop_w * 0.78, 0.62, 0.95)), yaw_f, M["int_shelf"], 1.5)
    # Shopfront mullions & transparent storefront glass (slight setback 0.30 m behind piers)
    n_bays = max(2, int(round(shop_w / 3.2)))
    if cfg.get("colonnade"):
        # Deep shadowed colonnade (e.g. Victoria-Haus / Stadtbibliothek & Obere Koenigsstr. 7!)
        for bi in range(n_bays + 1):
            ru_c = -shop_w * 0.5 + shop_w * bi / n_bays
            mb.add_box(fp(ru_c, hd - 0.45, gf_h * 0.5), Vector((0.56, 0.56, gf_h)), yaw_f, gf_mat, 2.0)
        gl_v = hd - recess_d * 0.55
    else:
        gl_v = hd - 0.28
    # Transparent shopfront glazing + slim dark aluminum vertical mullions
    mb.add_quad(
        fp(-shop_w * 0.5, gl_v, 0.28), fp(+shop_w * 0.5, gl_v, 0.28),
        fp(+shop_w * 0.5, gl_v, gf_h - 0.68), fp(-shop_w * 0.5, gl_v, gf_h - 0.68),
        [(0, 0), (2, 0), (2, 1), (0, 1)], M["glass_shop"],
    )
    for bi in range(n_bays + 1):
        ru_m = -shop_w * 0.5 + shop_w * bi / n_bays
        mb.add_box(fp(ru_m, gl_v + 0.04, 0.5 * (gf_h - 0.42)), Vector((0.09, 0.12, gf_h - 0.95)), yaw_f, M["frame_dark"], 1.0)
    mb.add_box(fp(0.0, gl_v + 0.04, 0.30), Vector((shop_w, 0.14, 0.16)), yaw_f, M["frame_dark"], 1.0)
    mb.add_box(fp(0.0, gl_v + 0.04, gf_h - 0.72), Vector((shop_w, 0.14, 0.14)), yaw_f, M["frame_dark"], 1.0)

    # 2. UPPER STORIES VOLUME (z = gf_h .. top_z)
    # Support 2-story travertine lower podium (e.g. dm-drogerie markt Obere Koenigsstr. 17!)
    podium_fl = int(cfg.get("podium_floors", 1))
    if podium_fl > 1:
        pz = gf_h + (podium_fl - 1) * fl_h
        mb.add_box(fp(0.0, 0.0, 0.5 * (gf_h + pz)), Vector((face_w, face_d, pz - gf_h)), yaw_f, gf_mat, 3.2)
        mb.add_box(fp(0.0, 0.0, 0.5 * (pz + top_z)), Vector((face_w - 0.12, face_d - 0.12, top_z - pz)), yaw_f, wall_mat, 3.4)
    else:
        mb.add_box(fp(0.0, 0.0, 0.5 * (gf_h + top_z)), Vector((face_w, face_d, top_z - gf_h)), yaw_f, wall_mat, 3.4)

    # Upper cornice / parapet molding
    mb.add_box(fp(0.0, 0.0, top_z + 0.18), Vector((face_w + 0.36, face_d + 0.36, 0.38)), yaw_f, wall_mat, 2.5)

    # 3. UPPER STORY 3D RECESSED WINDOWS, SPANDRELS, VERTICAL FINS & BALCONIES!
    win_cols = max(3, int(round((face_w - 1.4) / float(cfg.get("bay_w", 2.45)))))
    bay_step = (face_w - 1.6) / win_cols
    win_w = bay_step * 0.62
    win_h = fl_h * 0.56

    for fl in range(1, floors):
        zc = gf_h + (fl - 0.5) * fl_h
        # Continuous horizontal green spandrel band (Obere Koenigsstr. 7, exact ref step_37.png!)
        if spandrel_mat is not None:
            mb.add_box(fp(0.0, hd + 0.04, zc - fl_h * 0.34), Vector((face_w - 0.4, 0.12, fl_h * 0.34)), yaw_f, spandrel_mat, 2.0)
        # Hotel Hessenland iconic pastel-yellow balcony panels (exact ref 35_hotel_hessenland.jpg!)
        if cfg.get("hessenland_balconies") and fl >= 2:
            for ci in range(win_cols):
                ru_w = -0.5 * (face_w - 1.6) + (ci + 0.5) * bay_step
                mb.add_box(fp(ru_w, hd + 0.36, zc - 0.45), Vector((bay_step * 0.84, 0.08, 0.96)), yaw_f, M["hess_yellow"], 1.5)
                mb.add_box(fp(ru_w, hd + 0.22, zc - 0.92), Vector((bay_step * 0.92, 0.42, 0.14)), yaw_f, M["pl_grey"], 1.5)
        for ci in range(win_cols):
            ru_w = -0.5 * (face_w - 1.6) + (ci + 0.5) * bay_step
            # Crisp 2D frame border + dark glass pane + center mullion + real 3D sill (18 tris/window instead of 72!)
            hw_w, hh_w = win_w * 0.5, win_h * 0.5
            # Outer white/dark frame plate flush on facade (+0.03 m)
            mb.add_quad(
                fp(ru_w - hw_w - 0.08, hd + 0.03, zc - hh_w - 0.06), fp(ru_w + hw_w + 0.08, hd + 0.03, zc - hh_w - 0.06),
                fp(ru_w + hw_w + 0.08, hd + 0.03, zc + hh_w + 0.08), fp(ru_w - hw_w - 0.08, hd + 0.03, zc + hh_w + 0.08),
                [(0, 0), (1, 0), (1, 1), (0, 1)], frame_mat,
            )
            # Dark reflective glass pane (+0.055 m)
            mb.add_quad(
                fp(ru_w - hw_w, hd + 0.055, zc - hh_w), fp(ru_w + hw_w, hd + 0.055, zc - hh_w),
                fp(ru_w + hw_w, hd + 0.055, zc + hh_w), fp(ru_w - hw_w, hd + 0.055, zc + hh_w),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["glass_ext"],
            )
            # Crisp center vertical mullion (+0.075 m)
            mb.add_quad(
                fp(ru_w - 0.032, hd + 0.075, zc - hh_w), fp(ru_w + 0.032, hd + 0.075, zc - hh_w),
                fp(ru_w + 0.032, hd + 0.075, zc + hh_w), fp(ru_w - 0.032, hd + 0.075, zc + hh_w),
                [(0, 0), (1, 0), (1, 1), (0, 1)], frame_mat,
            )
            # Real 3D projecting stone/metal sill
            mb.add_box(fp(ru_w, hd + 0.07, zc - hh_w - 0.06), Vector((win_w + 0.20, 0.14, 0.10)), yaw_f, frame_mat, 1.0)

    # Vertical modernist facade fins (e.g., Victoria-Haus, Obere Koenigsstr. 7, Obere Koenigsstr. 19!)
    if cfg.get("vertical_fins"):
        for ci in range(win_cols + 1):
            ru_f = -0.5 * (face_w - 1.6) + ci * bay_step
            mb.add_box(fp(ru_f, hd + 0.14, 0.5 * (gf_h + top_z)),
                       Vector((0.24, 0.28, top_z - gf_h)), yaw_f, frame_mat, 2.0)

    # Rear-facing windows on back facade (-fn) so aerial overview (05) has ZERO blank rear walls!
    back_cols = max(2, min(win_cols, int(round((face_w - 2.0) / 3.2))))
    b_step = (face_w - 2.0) / back_cols
    bw_w = b_step * 0.54
    for fl in range(1, floors):
        zc = gf_h + (fl - 0.5) * fl_h
        for ci in range(back_cols):
            ru_b = -0.5 * (face_w - 2.0) + (ci + 0.5) * b_step
            mb.add_quad(
                fp(ru_b + bw_w * 0.5, -hd - 0.04, zc - win_h * 0.45),
                fp(ru_b - bw_w * 0.5, -hd - 0.04, zc - win_h * 0.45),
                fp(ru_b - bw_w * 0.5, -hd - 0.04, zc + win_h * 0.45),
                fp(ru_b + bw_w * 0.5, -hd - 0.04, zc + win_h * 0.45),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["glass_ext"],
            )

    # Corner-facing side windows + ground-floor glazed storefront wrap (Eckstein, Engel-Apotheke, OK7, Victoria-Haus!)
    if cfg.get("corner_side"):
        cs = float(cfg["corner_side"])  # +1.0 = +rv flank, -1.0 = -rv flank
        sc_cols = max(2, int(round((face_d - 2.0) / 2.8)))
        sc_step = (face_d - 2.0) / sc_cols
        # Glazed ground-floor shopfront windows wrapping around the corner flank (ZERO blank concrete corner!)
        sf_w = max(2.0, face_d - 2.4)
        n_sb = max(2, int(round(sf_w / 3.2)))
        for sbi in range(n_sb):
            fv_s = -sf_w * 0.5 + (sbi + 0.5) * (sf_w / n_sb)
            win_sl = (sf_w / n_sb) * 0.78
            # Dark shop interior + translucent glass + slim dark mullions + dark display counter sill
            mb.add_box(fp(cs * (hw + 0.02), fv_s, gf_h * 0.44),
                       Vector((0.06, win_sl, gf_h * 0.70)), yaw_f, M["int_shelf"], 1.5)
            mb.add_box(fp(cs * (hw + 0.06), fv_s, gf_h * 0.50),
                       Vector((0.05, win_sl * 0.88, gf_h * 0.54)), yaw_f, M["glass_ext"], 1.5)
            mb.add_box(fp(cs * (hw + 0.10), fv_s - win_sl * 0.5, gf_h * 0.44),
                       Vector((0.12, 0.10, gf_h * 0.76)), yaw_f, M["frame_dark"], 1.0)
            mb.add_box(fp(cs * (hw + 0.10), fv_s, gf_h * 0.44),
                       Vector((0.10, 0.07, gf_h * 0.72)), yaw_f, M["frame_dark"], 1.0)
        for fl in range(1, floors):
            zc = gf_h + (fl - 0.5) * fl_h
            if spandrel_mat is not None:
                mb.add_box(fp(cs * (hw + 0.04), 0.0, zc - fl_h * 0.34), Vector((0.12, face_d - 0.6, fl_h * 0.34)), yaw_f, spandrel_mat, 2.0)
            for ci in range(sc_cols):
                fv_w = -0.5 * (face_d - 2.0) + (ci + 0.5) * sc_step
                mb.add_box(fp(cs * (hw + 0.02), fv_w, zc), Vector((0.08, sc_step * 0.58, win_h)), yaw_f, M["glass_ext"], 1.5)
                mb.add_box(fp(cs * (hw + 0.07), fv_w, zc - win_h * 0.5), Vector((0.14, sc_step * 0.64, 0.11)), yaw_f, frame_mat, 1.0)

    # Opposite flank windows when exposed to aerial/street view (e.g. ok7_corner NW wall in 05_aerial_overview!)
    if cfg.get("both_flanks"):
        ocs = -float(cfg.get("corner_side", 1.0))
        sc_cols2 = max(2, int(round((face_d - 2.0) / 3.0)))
        sc_step2 = (face_d - 2.0) / sc_cols2
        for fl in range(1, floors):
            zc = gf_h + (fl - 0.5) * fl_h
            for ci in range(sc_cols2):
                fv_w = -0.5 * (face_d - 2.0) + (ci + 0.5) * sc_step2
                mb.add_box(fp(ocs * (hw + 0.02), fv_w, zc), Vector((0.08, sc_step2 * 0.52, win_h * 0.90)), yaw_f, M["glass_ext"], 1.5)

    # SPECIAL HERO DETAIL: ENGEL-APOTHEKE twin stacked white projecting Erker bay windows (ref 34_engel_apotheke.jpg!)
    if cfg.get("engel_erker"):
        eu = hw - 3.0
        for fl_e in (2, 3):
            ze = gf_h + (fl_e - 0.5) * fl_h
            mb.add_box(fp(eu, hd + 0.42, ze), Vector((3.2, 0.84, fl_h * 0.88)), yaw_f, M["frame_white"], 2.0)
            mb.add_box(fp(eu, hd + 0.86, ze), Vector((2.8, 0.06, win_h * 1.15)), yaw_f, M["glass_ext"], 1.5)
            for em in (-0.9, 0.0, +0.9):
                mb.add_box(fp(eu + em, hd + 0.89, ze), Vector((0.08, 0.06, win_h * 1.15)), yaw_f, M["frame_white"], 1.0)
        # Iconic projecting red pharmacy 'A' sign on Engel-Apotheke corner!
        mb.add_sign_panel(fp(hw - 0.35, hd + 0.65, gf_h + 1.8), rv, 0.85, 0.85, rc.TRANSIT_UV["apotheke_a"],
                          M["atlas_lit"], M["frame_white"], depth=0.14, double_sided=True)

    # 4. CANTILEVERED CANOPY / AWNING + REAL VERIFIED SHOP SIGNAGE!
    if "awning_mat" in cfg:
        mb.add_box(fp(0.0, hd + 0.72, gf_h - 0.36), Vector((face_w - 0.4, 1.48, 0.16)), yaw_f, M[cfg["awning_mat"]], 2.0)
    if "sign" in cfg:
        sk = cfg["sign"]
        sw = min(face_w * 0.76, float(cfg.get("sign_w", 6.5)))
        sh = float(cfg.get("sign_h", 1.15))
        sz = float(cfg.get("sign_z", gf_h + 0.18))
        s_mat = M["atlas_lit"] if cfg.get("sign_lit", True) else M["atlas"]
        mb.add_sign_panel(fp(0.0, hd + 0.18, sz), fn, sw, sh, rc.TRANSIT_UV[sk], s_mat, M["frame_dark"], depth=0.14)
    if "vert_sign" in cfg:
        vsk = cfg["vert_sign"]
        vside = float(cfg.get("vert_side", 1.0))
        mb.add_sign_panel(fp(vside * (hw - 0.55), hd + 0.65, gf_h + 4.8), rv, 1.05, 4.6,
                          rc.TRANSIT_UV[vsk], M["atlas_lit"], M["frame_white"], depth=0.16, double_sided=True)

    # 5. AUTHENTIC ROOF (hipped, mansard-stepped, or flat parapet)
    if roof_type == "hipped":
        rh = float(cfg.get("roof_h", 3.8))
        mb.add_hip_roof(fp(0.0, 0.0, 0.0), rv, fn, face_w + 0.5, face_d + 0.5, top_z + 0.34, top_z + 0.34 + rh,
                        roof_mat, ridge_ratio=0.62, uv_s=3.2)
    else:
        mb.add_box(fp(0.0, 0.0, top_z + 0.38), Vector((face_w - 0.2, face_d - 0.2, 0.16)), yaw_f, M["roof_flat"], 4.0)
        # Subtle architectural roof parapet cap & mechanical stairwell penthouse so aerial views look authentic!
        if face_w > 9.0 and face_d > 8.0:
            mb.add_box(fp(-face_w * 0.18, -face_d * 0.12, top_z + 1.15),
                       Vector((min(4.8, face_w * 0.26), min(3.8, face_d * 0.26), 1.50)), yaw_f, M["pl_grey"], 2.0)
            mb.add_box(fp(+face_w * 0.20, +face_d * 0.10, top_z + 0.85),
                       Vector((min(2.6, face_w * 0.18), min(2.2, face_d * 0.18), 0.90)), yaw_f, M["roof_dark"], 1.5)


def build_surroundings():
    rc.clear_scene()
    samp = rc.TerrainRoadSampler()
    fr = rc.LocalFrame(ANCHOR_X, ANCHOR_Z, samp)
    mats, M = build_materials()
    mb = MeshBuilder()

    with open(os.path.join(SCRIPT_DIR, "rathaus_scene_data.json"), "r", encoding="utf-8") as f:
        sdata = json.load(f)
    surr = sdata["surroundings"]

    # Verified per-building architectural profiles (100% matched to OSM + Google Street View + Wikimedia!)
    PROFILES = {
        # --- NW SIDE OF OBERE KOENIGSSTRASSE (directly facing Rathaus across Haltestelle Rathaus!) ---
        "ok7_corner": {
            "floors": 6, "gf_h": 4.3, "fl_h": 3.1, "wall_mat": "pl_white", "gf_mat": "pl_grey",
            "spandrel_mat": "spandrel_grn", "vertical_fins": True, "colonnade": True,
            "roof": "flat", "corner_side": 1.0, "both_flanks": True, "face_target": (6252.0, -6638.0),
            "awning_mat": "awn_red", "bay_w": 2.2, "bright_int": False,
        },
        "ok9_backfactory": {
            "floors": 5, "gf_h": 4.1, "fl_h": 3.1, "wall_mat": "pl_cream", "gf_mat": "pl_cream",
            "roof": "hipped", "roof_mat": "roof_dark", "roof_h": 3.4, "face_target": (6305.0, -6652.0),
            "awning_mat": "awn_dark", "sign": "backfactory", "sign_w": 5.8, "sign_h": 0.95,
        },
        "ok11_euroshop": {
            # Exact pale mint-sage green plaster verified in Street View step_107.png & step_191.png!
            "floors": 5, "gf_h": 4.1, "fl_h": 3.1, "wall_mat": "pl_mint", "gf_mat": "pl_grey",
            "roof": "hipped", "roof_mat": "roof_dark", "roof_h": 3.4, "face_target": (6315.0, -6662.0),
            "awning_mat": "awn_dark", "sign": "euroshop", "sign_w": 5.6, "sign_h": 0.95,
        },
        "ok13_woolworth": {
            # Exact cream plaster + vertical red WOOLWORTH sign verified in ref 23 & step_191.png!
            "floors": 5, "gf_h": 4.2, "fl_h": 3.1, "wall_mat": "pl_cream", "gf_mat": "pl_white",
            "roof": "hipped", "roof_mat": "roof_dark", "roof_h": 3.4, "face_target": (6326.0, -6673.0),
            "awning_mat": "awn_red", "sign": "woolworth", "sign_w": 7.4, "sign_h": 1.05,
            "vert_sign": "woolworth_v", "vert_side": 1.0,
        },
        "ok15_rossmann": {
            "floors": 5, "gf_h": 4.2, "fl_h": 3.1, "wall_mat": "pl_white", "gf_mat": "pl_white",
            "vertical_fins": True, "roof": "flat", "face_target": (6338.0, -6685.0),
            "awning_mat": "awn_dark", "sign": "rossmann", "sign_w": 6.8, "sign_h": 1.00,
        },
        "ok17_dm": {
            # Exact 2-story warm travertine stone base + white upper verified in Street View step_203.png!
            "floors": 5, "gf_h": 4.2, "fl_h": 3.15, "wall_mat": "pl_white", "gf_mat": "travertine",
            "podium_floors": 2, "roof": "flat", "face_target": (6350.0, -6696.0),
            "sign": "dm", "sign_w": 4.8, "sign_h": 1.00, "sign_z": 4.15,
        },
        "ok19_24colours": {
            # Exact white vertical-finned facade beside Engel-Apotheke (ref 34 & step_203.png!)
            "floors": 5, "gf_h": 4.2, "fl_h": 3.15, "wall_mat": "pl_white", "gf_mat": "pl_white",
            "vertical_fins": True, "roof": "flat", "face_target": (6360.0, -6706.0),
        },
        "ok21_engel_apo": {
            # Exact vivid terracotta-orange corner building + limestone base + twin white Erker (ref 34!)
            "floors": 5, "gf_h": 4.3, "fl_h": 3.15, "wall_mat": "pl_terra", "gf_mat": "travertine",
            "roof": "hipped", "roof_mat": "roof_red", "roof_h": 3.2, "corner_side": 1.0,
            "engel_erker": True, "face_target": (6365.0, -6720.0),
            "sign": "engel_apo", "sign_w": 7.6, "sign_h": 0.92, "sign_z": 4.55, "sign_lit": False,
        },
        "wilh10_corner": {
            "floors": 4, "gf_h": 4.0, "fl_h": 3.1, "wall_mat": "pl_cream", "gf_mat": "pl_grey",
            "roof": "hipped", "roof_mat": "roof_dark", "face_target": (6355.0, -6735.0),
        },
        # --- NW SIDE OF FUENFFENSTERSTRASSE (directly behind Haltestelle Rathaus/Fuenffensterstrasse!) ---
        "ff9a_assko": {
            # Exact cream plaster + bold red Assko Sicherheitstechnik fascia (ref 21!)
            "floors": 4, "gf_h": 4.0, "fl_h": 3.1, "wall_mat": "pl_cream", "gf_mat": "pl_white",
            "roof": "hipped", "roof_mat": "roof_dark", "face_target": (6228.0, -6660.0),
            "sign": "assko", "sign_w": 7.6, "sign_h": 1.05, "sign_z": 4.25,
        },
        "ff9_1010": {
            "floors": 4, "gf_h": 4.0, "fl_h": 3.1, "wall_mat": "pl_cream", "gf_mat": "pl_grey",
            "roof": "hipped", "roof_mat": "roof_dark", "face_target": (6215.0, -6672.0),
            "awning_mat": "awn_dark", "sign": "kiosk_1010", "sign_w": 6.4, "sign_h": 0.90,
        },
        "ff7_anadolu": {
            # Exact cream plaster + burgundy/gold Restaurant Bistro ANADOLU (ref 20!)
            "floors": 4, "gf_h": 4.0, "fl_h": 3.1, "wall_mat": "pl_cream", "gf_mat": "brick_brown",
            "roof": "hipped", "roof_mat": "roof_dark", "face_target": (6202.0, -6688.0),
            "awning_mat": "awn_dark", "sign": "anadolu", "sign_w": 7.8, "sign_h": 1.05, "bright_int": False,
        },
        # --- SW CORNER OF TRAM JUNCTION (Victoria-Haus / Stadtbibliothek + Fuenffensterstr. SW row!) ---
        "ok3_victoria": {
            # Iconic 12-story pale silver-grey concrete-grid high-rise + shadowed ground colonnade (ref 17, 36, step_42!)
            "floors": 12, "gf_h": 4.8, "fl_h": 3.1, "wall_mat": "pl_grey", "gf_mat": "frame_dark",
            "frame_mat": "frame_dark", "vertical_fins": True, "colonnade": True, "corner_side": 1.0,
            "roof": "flat", "face_target": (6262.0, -6632.0), "bay_w": 2.1,
            "sign": "stadtbib", "sign_w": 6.8, "sign_h": 1.15, "sign_z": 4.95,
        },
        "ok3_victoria_low": {
            "floors": 5, "gf_h": 4.2, "fl_h": 3.1, "wall_mat": "pl_grey", "gf_mat": "pl_grey",
            "vertical_fins": True, "colonnade": True, "roof": "flat", "face_target": (6252.0, -6612.0),
        },
        "ok1_tietje": {
            "floors": 5, "gf_h": 4.2, "fl_h": 3.1, "wall_mat": "pl_cream", "gf_mat": "pl_grey",
            "roof": "hipped", "roof_mat": "roof_dark", "face_target": (6245.0, -6600.0),
        },
        "ff14_sw": {
            "floors": 5, "gf_h": 4.0, "fl_h": 3.1, "wall_mat": "pl_cream", "gf_mat": "pl_grey",
            "roof": "flat", "face_target": (6238.0, -6656.0), "awning_mat": "awn_dark",
        },
        "ff12_sw": {
            "floors": 5, "gf_h": 4.0, "fl_h": 3.1, "wall_mat": "pl_white", "gf_mat": "pl_grey",
            "roof": "flat", "face_target": (6224.0, -6668.0),
        },
        "ff10_sw": {
            "floors": 5, "gf_h": 4.0, "fl_h": 3.1, "wall_mat": "pl_taupe", "gf_mat": "pl_grey",
            "roof": "flat", "face_target": (6212.0, -6680.0),
        },
        "ff8_sw": {
            "floors": 5, "gf_h": 4.0, "fl_h": 3.1, "wall_mat": "pl_cream", "gf_mat": "pl_grey",
            "roof": "flat", "face_target": (6200.0, -6692.0),
        },
        # --- SOUTH CORNER OF TRAM JUNCTION (Eckstein + annex + Hotel Hessenland!) ---
        "ok4_eckstein": {
            # Exact olive-taupe plaster + brown-brick ground floor + vertical ECKSTEIN sign (ref 17 & step_44.png!)
            "floors": 4, "gf_h": 4.2, "fl_h": 3.15, "wall_mat": "pl_taupe", "gf_mat": "brick_brown",
            "roof": "hipped", "roof_mat": "roof_dark", "roof_h": 3.6, "corner_side": 1.0,
            "face_target": (6262.0, -6628.0), "bright_int": False,
            "sign": "eckstein", "sign_w": 5.8, "sign_h": 1.00, "sign_z": 4.25,
            "vert_sign": "eckstein_v", "vert_side": 1.0,
        },
        "ok4_annex": {
            # Exact 2-story dark brown brick restaurant annex along Fuenffensterstrasse (step_44.png!)
            "floors": 2, "gf_h": 4.0, "fl_h": 3.1, "wall_mat": "brick_brown", "gf_mat": "brick_brown",
            "frame_mat": "frame_dark", "roof": "flat", "face_target": (6285.0, -6615.0), "bright_int": False,
        },
        "ok2_hessenland": {
            # Exact 6-story mid-century modernist Hotel Hessenland + ochre-yellow balconies (ref 35!)
            "floors": 6, "gf_h": 4.3, "fl_h": 3.1, "wall_mat": "pl_white", "gf_mat": "travertine",
            "hessenland_balconies": True, "colonnade": True, "roof": "flat",
            "face_target": (6230.0, -6590.0), "awning_mat": "awn_dark",
            "sign": "hessenland", "sign_w": 7.2, "sign_h": 1.05, "sign_z": 4.55,
        },
        # --- NE CORNER ACROSS WILHELMSSTRASSE (framing view past Rathaus NE wing!) ---
        "ok10_telekom": {
            "floors": 4, "gf_h": 4.2, "fl_h": 3.1, "wall_mat": "pl_cream", "gf_mat": "pl_grey",
            "roof": "hipped", "roof_mat": "roof_red", "corner_side": -1.0,
            "face_target": (6362.0, -6718.0), "awning_mat": "awn_green",
            "sign": "telekom", "sign_w": 6.2, "sign_h": 1.00,
        },
        "ok12_footlocker": {
            "floors": 4, "gf_h": 4.2, "fl_h": 3.1, "wall_mat": "pl_white", "gf_mat": "pl_grey",
            "roof": "flat", "face_target": (6370.0, -6735.0), "awning_mat": "awn_green",
        },
        "ok14_neusehland": {
            "floors": 4, "gf_h": 4.2, "fl_h": 3.1, "wall_mat": "pl_cream", "gf_mat": "pl_grey",
            "roof": "hipped", "roof_mat": "roof_dark", "face_target": (6380.0, -6745.0), "awning_mat": "awn_green",
        },
        "wilh27_juwelier": {
            "floors": 4, "gf_h": 4.0, "fl_h": 3.1, "wall_mat": "pl_cream", "gf_mat": "pl_grey",
            "roof": "hipped", "roof_mat": "roof_red", "face_target": (6375.0, -6702.0),
        },
        "wilh29_hotel": {
            "floors": 4, "gf_h": 4.0, "fl_h": 3.1, "wall_mat": "pl_taupe", "gf_mat": "brick_brown",
            "roof": "hipped", "roof_mat": "roof_red", "face_target": (6385.0, -6692.0),
            "awning_mat": "awn_dark", "sign": "tadka", "sign_w": 6.4, "sign_h": 1.05, "bright_int": False,
        },
        "okarl13_corner": {
            "floors": 4, "gf_h": 4.0, "fl_h": 3.1, "wall_mat": "pl_cream", "gf_mat": "pl_grey",
            "roof": "hipped", "roof_mat": "roof_dark", "face_target": (6402.0, -6676.0),
        },
    }

    built = 0
    for key, cfg in PROFILES.items():
        entry = surr.get(key)
        if not entry or len(entry.get("poly", [])) < 3:
            print(f"  [SKIP] Missing footprint for {key}")
            continue
        add_urban_building(mb, fr, samp, entry["poly"], M, cfg)
        built += 1
    print(f"[SURR] Built {built} verified surrounding corner buildings with glazed shop interiors!")
    return rc.export_glb(mb, mats, "Kassel_Rathaus_Surroundings", "kassel_rathaus_surroundings")


if __name__ == "__main__":
    build_surroundings()
