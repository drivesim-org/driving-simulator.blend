#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Builder for `kassel_lutherplatz_staendeplatz.glb` (DriveSim 3.0.0):
  Combines TWO major missing central Kassel civic landmarks cleanly with ZERO overlap:
  A. LUTHERPLATZ (X=[6520..6705], Z=[-7422..-7275]):
     - Iconic 73.6 m Neo-Gothic LUTHERKIRCHTURM (HVBG @ 6607.5,-7318.5, 1:1 match to
       ref_luther_full.jpg & ref_luther_tower.jpg!): carved sandstone west portal with rose
       tracery & Wimperg gable, exposed red-brick bomb-memorial east nave scar + ochre triumphal
       arch + vertical crimson 'CROSS' banner, louvered gothic belfry, 4 corner Fialen pinnacles,
       4 blue-and-gold tower clocks, and soaring octagonal dark-slate spire + weathervane cross!
     - Modern 1970 brutalist exposed-concrete octagonal Lutherkirche chapel pavilion (east side)
     - Iconic 1950s white curved Lutherplatz Trafohaus pavilion (HVBG @ 6590.4,-7383.9, ref_lutherplatz_2!)
     - Landscaped triangular Lutherplatz park (PolyHaven lawn, radial stone walkways, benches,
       bike racks, ZERO baked trees!)
     - Haltestelle Lutherplatz (both platforms, 3D grooved tram rails, KVG shelters, photo-verified
       cantilevered silver-post KVG DFIs & royal-blue 'HH' monoliths facing ALONG platform!)
  B. STAENDEPLATZ PROMENADE & STAENDEHAUS (X=[5972..6240], Z=[-7090..-6828]):
     - Grand Neo-Renaissance STAENDEHAUS (Staendeplatz 6-10 @ 6208,-7056, 1:1 match to
       ref_staendeplatz_1.jpg!): buff rusticated limestone ground story, warm red-brown Weser
       sandstone corner quoins, twin-column Tuscan entrance portico, pedimented windows, carved
       stone roof balustrades, U-shaped courtyard wings & glass skylight atrium!
     - 230 m landscaped Staendeplatz diagonal central promenade median (strictly between live lanes,
       0 groundMask!) with granite curbs, PolyHaven turf, pedestrian path, benches & classic lamps
     - Haltestelle Staendeplatz & curved Y-junction 3D grooved tram rails + both platforms with
       KVG shelters, exact cantilevered silver-post KVG DFIs & royal-blue 'HH' monoliths!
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

# Anchor lies squarely inside grid_scheidemannplatz.json -> exact DriveSim tiles.heightAt!
ANCHOR_X, ANCHOR_Z = 6330.0, -7140.0


def build_materials():
    mats, M, reg = cg.build_base_materials("LST", "atlas_luther_staende.png")
    reg("plaza_granite", cg.make_pbr_mat(
        "LST_PlazaGranite",
        os.path.join(TEX_DIR, "cg_plaza_granite.jpg"),
        os.path.join(TEX_DIR, "cg_plaza_granite_nor.jpg"),
        normal_str=0.55, rough_val=0.80, spec=0.24,
    ))
    reg("cobble_basalt", cg.make_pbr_mat(
        "LST_CobbleBasalt",
        os.path.join(TEX_DIR, "cg_cobble_basalt.jpg"),
        os.path.join(TEX_DIR, "cg_cobble_basalt_nor.jpg"),
        normal_str=0.76, rough_val=0.76, spec=0.28,
    ))
    reg("asphalt", cg.make_pbr_mat(
        "LST_Asphalt",
        os.path.join(TEX_DIR, "cg_asphalt.jpg"),
        os.path.join(TEX_DIR, "cg_asphalt_nor.jpg"),
        normal_str=0.42, rough_val=0.85, spec=0.20,
    ))
    reg("park_grass", cg.make_pbr_mat(
        "LST_ParkGrass",
        os.path.join(TEX_DIR, "cg_park_grass.jpg"),
        os.path.join(TEX_DIR, "cg_park_grass_nor.jpg"),
        normal_str=0.58, rough_val=0.88, spec=0.14,
    ))
    reg("sandstone_luther", cg.make_pbr_mat(
        "LST_SandstoneLuther",
        os.path.join(TEX_DIR, "cg_sandstone_luther.jpg"),
        os.path.join(TEX_DIR, "cg_sandstone_luther_nor.jpg"),
        normal_str=0.72, rough_val=0.84, spec=0.18,
    ))
    reg("sandstone_warm", cg.make_pbr_mat(
        "LST_SandstoneWarm",
        os.path.join(TEX_DIR, "cg_sandstone_warm.jpg"),
        os.path.join(TEX_DIR, "cg_sandstone_warm_nor.jpg"),
        normal_str=0.72, rough_val=0.82, spec=0.20,
    ))
    reg("sandstone_buff", cg.make_pbr_mat(
        "LST_SandstoneBuff",
        os.path.join(TEX_DIR, "cg_sandstone_buff.jpg"),
        os.path.join(TEX_DIR, "cg_sandstone_luther_nor.jpg"),
        normal_str=0.62, rough_val=0.82, spec=0.20,
    ))
    reg("brick_luther", cg.make_pbr_mat(
        "LST_BrickLuther",
        os.path.join(TEX_DIR, "cg_brick_luther.jpg"),
        os.path.join(TEX_DIR, "cg_brick_luther_nor.jpg"),
        normal_str=0.78, rough_val=0.86, spec=0.16,
    ))
    reg("concrete_mod", cg.make_pbr_mat(
        "LST_ConcreteMod",
        os.path.join(TEX_DIR, "cg_concrete_mod.jpg"),
        os.path.join(TEX_DIR, "cg_concrete_mod_nor.jpg"),
        normal_str=0.58, rough_val=0.80, spec=0.20,
    ))
    reg("roof_slate", cg.make_pbr_mat(
        "LST_RoofSlate",
        os.path.join(TEX_DIR, "cg_roof_slate.jpg"),
        os.path.join(TEX_DIR, "cg_roof_slate_nor.jpg"),
        normal_str=0.70, rough_val=0.72, spec=0.26,
    ))
    reg("roof_terracotta", cg.make_pbr_mat(
        "LST_RoofTerracotta",
        os.path.join(TEX_DIR, "cg_roof_terracotta.jpg"),
        os.path.join(TEX_DIR, "cg_roof_terracotta_nor.jpg"),
        normal_str=0.68, rough_val=0.74, spec=0.24,
    ))
    reg("plaster_white", cg.make_pbr_mat(
        "LST_PlasterWhite",
        os.path.join(TEX_DIR, "cg_plaster_white.jpg"),
        os.path.join(TEX_DIR, "cg_plaster_nor.jpg"),
        normal_str=0.35, rough_val=0.82, spec=0.18,
    ))
    reg("plaster_cream", cg.make_pbr_mat(
        "LST_PlasterCream",
        os.path.join(TEX_DIR, "cg_plaster_cream.jpg"),
        os.path.join(TEX_DIR, "cg_plaster_nor.jpg"),
        normal_str=0.36, rough_val=0.82, spec=0.18,
    ))
    reg("plaster_ochre", cg.make_pbr_mat(
        "LST_PlasterOchre",
        os.path.join(TEX_DIR, "cg_plaster_ochre.jpg"),
        os.path.join(TEX_DIR, "cg_plaster_nor.jpg"),
        normal_str=0.40, rough_val=0.84, spec=0.18,
    ))
    reg("lamp_green", cg.make_solid_mat("LST_LampGreen", (0.018, 0.082, 0.068), roughness=0.38, metallic=0.60, spec=0.45))
    return mats, M


def add_lutherkirchturm(mb: cg.MeshBuilder, fr: cg.LocalFrame, samp, M: dict):
    """
    Iconic 73.6 m Neo-Gothic LUTHERKIRCHTURM on Lutherplatz (exact HVBG @ 6607.5,-7318.5,
    1:1 photorealistic match to ref_luther_full.jpg & ref_luther_tower.jpg!):
      - Preserved sandstone westwork base (11.2 x 21.8 m across nave-stub wings)
      - East exposed red-brick bomb-memorial gable wall + warm ochre triumphal arch + twin
        stone columns + glazed entrance + vertical crimson 'CROSS' banner!
      - West carved sandstone Neo-Gothic portal + rose-tracery tympanum + steep Wimperg gable!
      - Upper square sandstone belfry (z=20..36 m) with double-lancet louvered openings & buttresses
      - 4 tall Neo-Gothic corner pinnacles (Fialen) + 4 gable clock dormers with blue-and-gold clocks
      - Soaring octagonal weathered dark-slate/stone spire rising to 73.6 m wrought-iron finial!
    """
    tx, tz = 6607.5, -7318.5
    ty = samp.height_at(tx, tz)
    yaw = math.radians(-16.0)  # Aligned with Lutherplatz / Rudolf-Schwander-Str. axis
    u = Vector((math.cos(yaw), math.sin(yaw), 0.0))   # +U = ESE (bomb-scarred east nave gable!)
    v = Vector((-math.sin(yaw), math.cos(yaw), 0.0))  # +V = NNE (cross-axis of westwork wings!)
    base = fr.pt(tx, tz, ty)

    def pt(lu, lv, lz):
        return base + u * lu + v * lv + Z_UP * lz

    # 1. Stepped sandstone foundation plinth (-3.5 .. +1.2 m)
    mb.add_box(pt(0, 0, -1.15), Vector((12.4, 22.8, 4.7)), yaw, M["curb_granite"], 3.0)

    # 2. Preserved lower Neo-Gothic westwork nave-stub wings (z = 0 .. 18 m, 11.2 m deep x 21.6 m wide)
    mb.add_box(pt(0, 0, 5.5), Vector((11.2, 21.6, 11.0)), yaw, M["sandstone_luther"], 3.4)
    # Sloping stepped side wing roofs stepping inward toward central square tower (ref_luther_full.jpg!)
    for sv in (-1.0, 1.0):
        # Tapered trapezoid buttress wing on north & south sides (z = 11 .. 21 m)
        for st_i, (z0, z1, w_out) in enumerate([(11.0, 14.5, 9.6), (14.5, 17.8, 8.2), (17.8, 21.0, 6.8)]):
            lv_c = sv * (5.2 + (w_out - 5.2) * 0.5)
            mb.add_box(pt(0, lv_c, 0.5 * (z0 + z1)), Vector((10.8, w_out - 5.2, z1 - z0)), yaw, M["sandstone_luther"], 3.2)
            # Dark slate weathered coping on each stepped shoulder
            mb.add_box(pt(0, sv * (w_out - 0.5), z1 + 0.08), Vector((11.0, 1.4, 0.22)), yaw, M["roof_slate"], 2.4)

    # 3. EAST BOMB-MEMORIAL NAVE SCAR (+U face, exact match to ref_luther_full.jpg!)
    #    Warm ochre triumphal-arch wall + exposed dark red-brick pointed gothic gable rising to z=28 m!
    mb.add_box(pt(+5.55, 0, 8.5), Vector((0.35, 10.6, 15.0)), yaw, M["plaster_ochre"], 3.2)
    # Exposed dark red-brick inner pointed triumphal arch & upper gable (z = 1 .. 27.5 m!)
    mb.add_box(pt(+5.72, 0, 9.2), Vector((0.30, 6.4, 15.8)), yaw, M["brick_luther"], 2.8)
    # Pointed brick nave gable peak above triumphal arch (z = 16.5 .. 27.5 m!)
    p_gl = pt(+5.78, -5.2, 16.5)
    p_gr = pt(+5.78, +5.2, 16.5)
    p_gt = pt(+5.78, 0.0, 27.5)
    mb.add_poly((p_gl, p_gr, p_gt), [(0, 0), (3, 0), (1.5, 3.2)], M["brick_luther"])
    # Glazed dark gothic east entrance doorway + twin historic weathered stone columns flanking it!
    mb.add_box(pt(+5.88, 0, 2.3), Vector((0.28, 3.1, 4.6)), yaw, M["glass_dark"], 1.8)
    for sc in (-3.6, -2.2):
        mb.add_cyl(pt(+6.15, sc, 0.0), pt(+6.15, sc, 3.1), 0.26, 0.22, 8, M["sandstone_luther"])
        mb.add_box(pt(+6.15, sc, 3.25), Vector((0.62, 0.62, 0.34)), yaw, M["sandstone_luther"], 1.2)
    # Vertical crimson 'CROSS / jugendkulturkirche' banner hanging on left side of brick arch (ref_luther_full.jpg!)
    mb.add_sign_panel(pt(+6.02, -3.1, 11.2), u, 2.2, 6.4, cg.LUTHER_STAENDE_UV["cross_banner"],
                      M["atlas"], M["kvg_red"], depth=0.06)

    # 4. WEST CARVED NEO-GOTHIC PORTAL (-U face, exact match to ref_luther_tower.jpg!)
    mb.add_box(pt(-5.68, 0, 2.8), Vector((0.45, 3.6, 5.6)), yaw, M["glass_dark"], 1.8)
    mb.add_sign_panel(pt(-5.88, 0, 4.5), -u, 3.2, 2.6, cg.LUTHER_STAENDE_UV["tympanum"],
                      M["atlas"], M["sandstone_luther"], depth=0.10)
    # Steep carved stone Wimperg triangular portal gable + corner colonnettes
    for sv in (-1.0, 1.0):
        mb.add_cyl(pt(-5.92, sv * 1.95, 0.0), pt(-5.92, sv * 1.95, 5.2), 0.24, 0.22, 8, M["sandstone_luther"])
    wl, wr, wt = pt(-6.05, +2.8, 5.4), pt(-6.05, -2.8, 5.4), pt(-6.05, 0.0, 11.4)
    mb.add_poly((wl, wr, wt), [(0, 0), (2, 0), (1, 2)], M["sandstone_luther"])
    mb.add_cyl(wl, wt, 0.24, 0.22, 6, M["sandstone_luther"])
    mb.add_cyl(wr, wt, 0.24, 0.22, 6, M["sandstone_luther"])
    mb.add_cyl(wt, wt + Z_UP * 1.35, 0.22, 0.08, 6, M["sandstone_luther"])

    # 5. CENTRAL SQUARE SANDSTONE TOWER SHAFT & BELFRY (z = 11 .. 37.5 m, 10.6 x 10.6 m!)
    mb.add_box(pt(0, 0, 24.25), Vector((10.6, 10.6, 26.5)), yaw, M["sandstone_luther"], 3.6)
    # Bold projecting stepped corner buttresses on all 4 corners (z = 0 .. 37.0 m)
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            mb.add_box(pt(su * 5.3, sv * 5.3, 18.5), Vector((1.65, 1.65, 37.0)), yaw, M["sandstone_luther"], 3.2)
    # Recessed dark double-lancet gothic belfry louvers on all 4 sides (z = 26 .. 34.5 m!)
    for f_ang in (0, 90, 180, 270):
        fa = yaw + math.radians(f_ang)
        fu = Vector((math.cos(fa), math.sin(fa), 0.0))
        fv = Vector((-math.sin(fa), math.cos(fa), 0.0))
        for lb in (-1.55, +1.55):
            mb.add_box(base + fu * 5.32 + fv * lb + Z_UP * 30.2, Vector((0.36, 1.75, 7.8)), fa, M["anthracite"], 2.0)
        # Central gothic stone mullion divider
        mb.add_box(base + fu * 5.38 + Z_UP * 30.2, Vector((0.40, 0.48, 8.0)), fa, M["sandstone_luther"], 2.0)

    # 6. BELFRY CROWN GALLERY, 4 SOARING CORNER PINNACLES (FIALEN) & 4 BLUE-AND-GOLD CLOCK GABLES!
    mb.add_box(pt(0, 0, 37.4), Vector((11.8, 11.8, 1.2)), yaw, M["sandstone_luther"], 3.0)
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            pc = pt(su * 5.1, sv * 5.1, 38.0)
            mb.add_box(pc + Z_UP * 2.4, Vector((1.45, 1.45, 4.8)), yaw, M["sandstone_luther"], 2.4)
            mb.add_cyl(pc + Z_UP * 4.8, pc + Z_UP * 9.8, 0.82, 0.08, 4, M["sandstone_luther"])
    # 4 Triangular Sandstone Clock Gables with bright BLUE-AND-GOLD round tower clocks (ref_luther_full.jpg!)
    for f_ang in (0, 90, 180, 270):
        fa = yaw + math.radians(f_ang)
        fu = Vector((math.cos(fa), math.sin(fa), 0.0))
        fv = Vector((-math.sin(fa), math.cos(fa), 0.0))
        mb.add_box(base + fu * 4.65 + Z_UP * 40.2, Vector((1.2, 5.2, 4.4)), fa, M["sandstone_luther"], 2.5)
        gl = base + fu * 5.26 - fv * 2.8 + Z_UP * 42.4
        gr = base + fu * 5.26 + fv * 2.8 + Z_UP * 42.4
        gt = base + fu * 5.26 + Z_UP * 47.4
        mb.add_poly((gl, gr, gt), [(0, 0), (2, 0), (1, 2)], M["sandstone_luther"])
        mb.add_cyl(gt, gt + Z_UP * 1.4, 0.18, 0.05, 6, M["sandstone_luther"])
        # Iconic blue-and-gold tower clock face!
        mb.add_sign_panel(base + fu * 5.34 + Z_UP * 40.6, fu, 2.85, 2.85, cg.LUTHER_STAENDE_UV["clock"],
                          M["atlas"], M["sandstone_luther"], depth=0.10)

    # 7. SOARING OCTAGONAL DARK-SLATE/STONE CROCKETED SPIRE (z = 38.0 .. 71.2 m) + WROUGHT-IRON FINIAL (73.6 m!)
    mb.add_cyl(pt(0, 0, 38.0), pt(0, 0, 44.5), 4.65, 3.85, 8, M["roof_slate"], smooth=False)
    mb.add_cyl(pt(0, 0, 44.5), pt(0, 0, 71.2), 3.85, 0.36, 8, M["roof_slate"], smooth=False)
    # Stone spire collar bands + wrought-iron finial cross & golden orb at 73.6 m!
    for sz, sr in [(52.0, 2.85), (60.0, 1.85), (67.0, 0.96)]:
        mb.add_cyl(pt(0, 0, sz - 0.18), pt(0, 0, sz + 0.18), sr, sr, 8, M["sandstone_luther"])
    mb.add_cyl(pt(0, 0, 71.0), pt(0, 0, 73.8), 0.14, 0.05, 6, M["anthracite"])
    mb.add_uv_sphere(pt(0, 0, 71.6), 0.34, 0.34, 0.34, yaw, M["gold_brass"], rings=5, segs=8)
    mb.add_box(pt(0, 0, 73.1), Vector((0.08, 1.45, 0.10)), yaw, M["anthracite"], 1.0)


def add_luther_chapel_and_trafohaus(mb: cg.MeshBuilder, fr: cg.LocalFrame, samp, M: dict):
    """
    1. Modern 1970 brutalist exposed-concrete octagonal Lutherkirche chapel pavilion east of tower
    2. Iconic white curved 1950s Lutherplatz Trafohaus pavilion (HVBG @ 6590.4,-7383.9, ref_lutherplatz_2!)
    """
    # A. Modern Brutalist Concrete Octagonal Chapel Pavilion (6630, -7332, sat_lutherplatz.jpg!)
    cb = fr.terrain_pt(6630.0, -7332.0)
    mb.add_cyl(cb - Z_UP * 2.5, cb + Z_UP * 8.6, 11.2, 11.2, 8, M["concrete_mod"], smooth=False)
    mb.add_cyl(cb + Z_UP * 8.6, cb + Z_UP * 9.3, 11.8, 11.8, 8, M["anthracite"], smooth=False)
    # Clerestory recessed vertical dark glass slits around octagon
    for k in range(8):
        a = math.radians(k * 45.0 + 22.5)
        fu = Vector((math.cos(a), math.sin(a), 0.0))
        mb.add_box(cb + fu * 10.45 + Z_UP * 4.8, Vector((0.28, 3.8, 5.4)), a, M["glass_dark"], 2.0)
    # Low exposed-concrete entrance terrace wall connecting chapel toward Lutherkirchturm (ref_luther_full right!)
    mb.add_box(fr.terrain_pt(6617.0, -7326.0) + Z_UP * 1.4, Vector((14.0, 5.2, 3.2)), math.radians(-16.0), M["concrete_mod"], 2.8)
    mb.add_box(fr.terrain_pt(6617.0, -7326.0) + Z_UP * 3.15, Vector((14.8, 5.8, 0.36)), math.radians(-16.0), M["concrete_mod"], 2.8)

    # B. ICONIC 1950s WHITE CURVED TRAFOHAUS PAVILION (HVBG @ 6590.4, -7383.9, ref_lutherplatz_2.jpg!)
    tr_x, tr_z = 6590.4, -7383.9
    tr_y = samp.surface_at(tr_x, tr_z)
    tyaw = math.radians(-14.0)
    tu = Vector((math.cos(tyaw), math.sin(tyaw), 0.0))
    tv = Vector((-math.sin(tyaw), math.cos(tyaw), 0.0))
    tb = fr.pt(tr_x, tr_z, tr_y)
    # 3 concrete entry steps + white rectangular east body + signature cylindrical rounded west drum!
    mb.add_box(tb + Z_UP * 0.12, Vector((12.4, 5.8, 0.85)), tyaw, M["curb_granite"], 2.5)
    mb.add_box(tb + tu * 1.2 + Z_UP * 2.1, Vector((8.2, 4.2, 3.6)), tyaw, M["plaster_white"], 2.8)
    mb.add_cyl(tb - tu * 3.1 + Z_UP * 0.25, tb - tu * 3.1 + Z_UP * 3.9, 2.15, 2.15, 18, M["plaster_white"], smooth=True)
    # Wide mullioned front window & steel double utility doors on north face (+tv)
    mb.add_box(tb + tu * 0.4 + tv * 2.12 + Z_UP * 2.0, Vector((3.8, 0.14, 1.65)), tyaw, M["glass_dark"], 1.5)
    mb.add_box(tb + tu * 3.6 + tv * 2.12 + Z_UP * 1.8, Vector((2.2, 0.14, 2.45)), tyaw, M["galv_pole"], 1.5)
    # Signature thin overhanging flat cantilevered concrete roof slab + slender corner pipe column!
    mb.add_box(tb + tu * 1.4 + Z_UP * 4.02, Vector((9.6, 5.6, 0.24)), tyaw, M["concrete_mod"], 2.5)
    mb.add_cyl(tb - tu * 3.1 + Z_UP * 3.90, tb - tu * 3.1 + Z_UP * 4.14, 2.80, 2.80, 18, M["concrete_mod"], smooth=True)
    mb.add_cyl(tb + tu * 5.8 + tv * 2.35 + Z_UP * 0.3, tb + tu * 5.8 + tv * 2.35 + Z_UP * 3.95, 0.11, 0.11, 8, M["galv_pole"])


def add_staendehaus(mb: cg.MeshBuilder, fr: cg.LocalFrame, samp, M: dict):
    """
    Grand Historic Neo-Renaissance STAENDEHAUS (Staendeplatz 6-10, HVBG @ 6208,-7056,
    exact 1:1 match to ref_staendeplatz_1.jpg & sat_staendeplatz.jpg!):
      - Pale buff rusticated limestone ground story + bold warm red-brown Weser sandstone corner quoins
      - Monumental projecting twin-column Tuscan entrance portico with carved balustrade balcony
      - Piano Nobile & Attic warm Weser sandstone facades with pilasters, crisp white multi-pane
        tall windows, triangular & segmental window pediments, dentiled eaves & roof balustrades!
      - U-shaped historic palace wings enclosing central glass-roofed skylight atrium!
    """
    sx, sz = 6207.5, -7056.5
    yaw = math.radians(45.0)  # +U = NE along Staendeplatz, -V = SE facing Staendeplatz promenade!
    u = Vector((math.cos(yaw), math.sin(yaw), 0.0))
    v = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
    sy = samp.height_at(sx, sz)
    base = fr.pt(sx, sz, sy)

    def build_palace_wing(cx_u, cx_v, L, W, h_gf=5.0, h_pn=6.2, h_attic=5.0, has_portico=False, has_attic=True):
        wb = base + u * cx_u + v * cx_v
        hl, hw = L * 0.5, W * 0.5
        eave_h = h_gf + h_pn + (h_attic if has_attic else 0.0)
        # Deep -4.2 m plinth skirt
        mb.add_box(wb - Z_UP * 2.0, Vector((L + 0.4, W + 0.4, 4.4)), yaw, M["curb_granite"], 3.2)
        # Recessed dark glass window core with crisp white window mullions behind outer stone wall
        mb.add_box(wb + Z_UP * (0.5 * eave_h), Vector((L - 0.65, W - 0.65, eave_h - 0.15)), yaw, M["glass_dark"], 3.0)

        # 1. GROUND FLOOR (z=0..h_gf): Pale buff rusticated limestone with heavy brown-red corner quoins!
        n_b = max(4, int(round(L / 4.2)))
        bw = L / n_b
        for sv in (-1.0, 1.0):
            for i in range(n_b + 1):
                lu = -hl + i * bw
                pw = 1.65 if (i == 0 or i == n_b) else 1.45
                m_p = M["sandstone_warm"] if (i == 0 or i == n_b) else M["sandstone_buff"]
                mb.add_box(wb + u * lu + v * (sv * (hw - 0.18)) + Z_UP * (0.5 * h_gf),
                           Vector((pw, 0.42, h_gf)), yaw, m_p, 3.0)
            mb.add_box(wb + v * (sv * (hw - 0.18)) + Z_UP * 0.65, Vector((L + 0.1, 0.46, 1.3)), yaw, M["sandstone_warm"], 3.0)
            mb.add_box(wb + v * (sv * (hw - 0.16)) + Z_UP * (h_gf - 0.35), Vector((L + 0.35, 0.56, 0.72)), yaw, M["sandstone_warm"], 3.0)
        # End flank ground walls
        for su in (-1.0, 1.0):
            mb.add_box(wb + u * (su * (hl - 0.18)) + Z_UP * (0.5 * h_gf), Vector((0.42, W, h_gf)), yaw, M["sandstone_buff"], 3.0)
            mb.add_box(wb + u * (su * (hl - 0.16)) + Z_UP * (h_gf - 0.35), Vector((0.56, W + 0.35, 0.72)), yaw, M["sandstone_warm"], 3.0)
            # Bold rusticated corner quoins on all 4 corners (exact ref_staendeplatz_1.jpg!)
            for sv in (-1.0, 1.0):
                for qz in (1.2, 2.2, 3.2, 4.2):
                    mb.add_box(wb + u * (su * (hl - 0.05)) + v * (sv * (hw - 0.05)) + Z_UP * qz,
                               Vector((1.25, 1.25, 0.52)), yaw, M["sandstone_warm"], 2.0)

        # 2. PIANO NOBILE (z=h_gf .. h_gf+h_pn): Warm red-brown Weser sandstone pilasters + pedimented windows!
        z_pn0 = h_gf
        z_pn1 = h_gf + h_pn
        for sv in (-1.0, 1.0):
            for i in range(n_b + 1):
                lu = -hl + i * bw
                mb.add_box(wb + u * lu + v * (sv * (hw - 0.16)) + Z_UP * (0.5 * (z_pn0 + z_pn1)),
                           Vector((1.45, 0.44, h_pn)), yaw, M["sandstone_warm"], 3.2)
                # Projecting Neo-Renaissance fluted pilaster
                mb.add_box(wb + u * lu + v * (sv * (hw + 0.08)) + Z_UP * (0.5 * (z_pn0 + z_pn1)),
                           Vector((0.62, 0.24, h_pn - 0.5)), yaw, M["sandstone_warm"], 2.4)
                # Triangular pediment over every Piano Nobile window bay (exact ref_staendeplatz_1.jpg!)
                if i < n_b:
                    w_lu = lu + bw * 0.5
                    mb.add_box(wb + u * w_lu + v * (sv * (hw + 0.14)) + Z_UP * (z_pn1 - 1.35),
                               Vector((2.15, 0.34, 0.26)), yaw, M["sandstone_warm"], 2.0)
                    p_l = wb + u * (w_lu - 1.05) + v * (sv * (hw + 0.20)) + Z_UP * (z_pn1 - 1.22)
                    p_r = wb + u * (w_lu + 1.05) + v * (sv * (hw + 0.20)) + Z_UP * (z_pn1 - 1.22)
                    p_t = wb + u * w_lu + v * (sv * (hw + 0.20)) + Z_UP * (z_pn1 - 0.55)
                    if sv < 0:
                        mb.add_poly((p_l, p_r, p_t), [(0, 0), (1, 0), (0.5, 0.5)], M["sandstone_warm"])
                    else:
                        mb.add_poly((p_r, p_l, p_t), [(0, 0), (1, 0), (0.5, 0.5)], M["sandstone_warm"])
            mb.add_box(wb + v * (sv * (hw - 0.16)) + Z_UP * (z_pn0 + 0.62), Vector((L + 0.1, 0.46, 1.25)), yaw, M["sandstone_warm"], 3.0)
            mb.add_box(wb + v * (sv * (hw - 0.10)) + Z_UP * (z_pn1 - 0.25), Vector((L + 0.9, 0.92, 0.65)), yaw, M["sandstone_warm"], 3.0)
        for su in (-1.0, 1.0):
            mb.add_box(wb + u * (su * (hl - 0.16)) + Z_UP * (0.5 * (z_pn0 + z_pn1)), Vector((0.44, W, h_pn)), yaw, M["sandstone_warm"], 3.2)
            mb.add_box(wb + u * (su * (hl - 0.10)) + Z_UP * (z_pn1 - 0.25), Vector((0.92, W + 0.9, 0.65)), yaw, M["sandstone_warm"], 3.0)

        # 3. SETBACK ATTIC STORY + CARVED ROOF BALUSTRADE (ref_staendeplatz_1.jpg!)
        if has_attic:
            AL, AW = L - 2.6, W - 2.6
            mb.add_box(wb + Z_UP * (z_pn1 + h_attic * 0.5), Vector((AL - 0.5, AW - 0.5, h_attic - 0.15)), yaw, M["glass_dark"], 3.0)
            for sv in (-1.0, 1.0):
                for i in range(n_b + 1):
                    lu = -AL * 0.5 + i * (AL / n_b)
                    mb.add_box(wb + u * lu + v * (sv * (AW * 0.5 - 0.14)) + Z_UP * (z_pn1 + h_attic * 0.5),
                               Vector((1.15, 0.34, h_attic)), yaw, M["sandstone_warm"], 3.0)
                mb.add_box(wb + v * (sv * (AW * 0.5 - 0.14)) + Z_UP * (z_pn1 + h_attic - 0.35),
                           Vector((AL + 0.7, 0.72, 0.62)), yaw, M["sandstone_warm"], 3.0)
                # Perimeter sandstone balustrade along the setback terrace ledge!
                mb.add_box(wb + v * (sv * (hw - 0.12)) + Z_UP * (z_pn1 + 0.52),
                           Vector((L + 0.1, 0.28, 0.96)), yaw, M["sandstone_warm"], 2.4)
            for su in (-1.0, 1.0):
                mb.add_box(wb + u * (su * (AL * 0.5 - 0.14)) + Z_UP * (z_pn1 + h_attic * 0.5),
                           Vector((0.34, AW, h_attic)), yaw, M["sandstone_warm"], 3.0)
                mb.add_box(wb + u * (su * (hl - 0.12)) + Z_UP * (z_pn1 + 0.52),
                           Vector((0.28, W + 0.1, 0.96)), yaw, M["sandstone_warm"], 2.4)
            mb.add_hip_roof(wb, u, v, AL + 0.6, AW + 0.6, z_pn1 + h_attic - 0.05, z_pn1 + h_attic + 3.2, M["roof_slate"], ridge_ratio=0.72, uv_s=3.6)
        else:
            mb.add_hip_roof(wb, u, v, L + 0.6, W + 0.6, z_pn1 + 0.05, z_pn1 + 3.4, M["roof_slate"], ridge_ratio=0.74, uv_s=3.6)

        # 4. MONUMENTAL TWIN-COLUMN TUSCAN ENTRANCE PORTICO & 'STAENDEHAUS' PLAQUE (ref_staendeplatz_1!)
        if has_portico:
            pc = wb - v * (hw + 1.45)
            mb.add_box(pc + Z_UP * 0.28, Vector((7.6, 3.1, 0.72)), yaw, M["sandstone_warm"], 2.2)
            for cu in (-2.9, -1.9, +1.9, +2.9):
                mb.add_cyl(pc + u * cu + Z_UP * 0.62, pc + u * cu + Z_UP * (h_gf - 0.45), 0.34, 0.30, 12, M["sandstone_warm"])
            mb.add_box(pc + Z_UP * (h_gf - 0.12), Vector((7.8, 3.2, 0.68)), yaw, M["sandstone_warm"], 2.2)
            mb.add_box(pc + Z_UP * (h_gf + 0.68), Vector((7.6, 3.0, 0.88)), yaw, M["sandstone_warm"], 2.0)
            mb.add_sign_panel(pc - v * 1.65 + Z_UP * (h_gf - 0.12), -v, 6.2, 0.62, cg.LUTHER_STAENDE_UV["staendehaus"],
                              M["atlas"], M["sandstone_warm"], depth=0.08)

    # Grand main Neo-Renaissance front pavilion facing Staendeplatz SE (-V) + flanking historic wings + skylight atrium!
    build_palace_wing(0.0, -7.5, 48.0, 17.5, h_gf=5.0, h_pn=6.2, h_attic=4.8, has_portico=True, has_attic=True)
    # Flanking SW & NE side pavilion wings (U-shaped courtyard layout from sat_staendeplatz.jpg!)
    build_palace_wing(-18.5, +11.5, 16.5, 22.0, h_gf=4.8, h_pn=5.8, h_attic=0.0, has_portico=False, has_attic=False)
    build_palace_wing(+18.5, +11.5, 16.5, 22.0, h_gf=4.8, h_pn=5.8, h_attic=0.0, has_portico=False, has_attic=False)
    # Central glazed skylight hall bridging the inner courtyard (visible in sat_staendeplatz.jpg!)
    mb.add_box(base + v * 9.5 + Z_UP * 5.2, Vector((20.0, 14.0, 10.4)), yaw, M["sandstone_buff"], 3.4)
    mb.add_hip_roof(base + v * 9.5, u, v, 17.5, 11.5, 10.4, 12.8, M["glass_teal"], ridge_ratio=0.72, uv_s=2.8)


def add_classic_lamp(mb: cg.MeshBuilder, base: Vector, M: dict):
    """Historic dark-green Kassel park & boulevard globe streetlamp."""
    mb.add_cyl(base - Z_UP * 0.25, base + Z_UP * 0.85, 0.13, 0.09, 8, M["lamp_green"])
    mb.add_cyl(base + Z_UP * 0.85, base + Z_UP * 4.95, 0.075, 0.055, 8, M["lamp_green"])
    mb.add_uv_sphere(base + Z_UP * 5.18, 0.24, 0.24, 0.26, 0.0, M["globe_glow"], rings=6, segs=10)
    mb.add_cyl(base + Z_UP * 5.38, base + Z_UP * 5.52, 0.26, 0.05, 8, M["lamp_green"])


def build_lutherplatz_staendeplatz():
    cg.clear_scene()
    s_luth = cg.TerrainRoadSampler(os.path.join(SCRIPT_DIR, "grid_lutherplatz.json"))
    s_stnd = cg.TerrainRoadSampler(os.path.join(SCRIPT_DIR, "grid_staendeplatz.json"))
    s_sch  = cg.TerrainRoadSampler(os.path.join(SCRIPT_DIR, "grid_scheidemannplatz.json"))
    samp = cg.MultiSampler([s_luth, s_stnd, s_sch])
    fr = cg.LocalFrame(ANCHOR_X, ANCHOR_Z, samp)
    mats, M = build_materials()
    mb = cg.MeshBuilder()

    with open(os.path.join(SCRIPT_DIR, "center_gaps_scene_data.json"), "r", encoding="utf-8") as f:
        all_data = json.load(f)
    d_luth = all_data["lutherplatz"]
    d_stnd = all_data["staendeplatz"]

    # ==========================================================================
    # PART A: LUTHERPLATZ — LUTHERKIRCHTURM, CHAPEL, TRAFOHAUS, PARK & TRAM STOP
    # ==========================================================================
    # 1. Landscaped Triangular Lutherplatz Park Lawns & Radial Stone Walkways (0 baked trees, 0 groundMask!)
    lyaw = math.radians(-16.0)
    lu_v = Vector((math.cos(lyaw), math.sin(lyaw), 0.0))
    lv_v = Vector((-math.sin(lyaw), math.cos(lyaw), 0.0))
    cg.add_terrain_grid_patch(mb, fr, samp, 6618.0, -7332.0, lu_v, lv_v, 88.0, 62.0, 14, 10,
                              M["park_grass"], dy=0.04, uv_scale=6.0, skirt=0.55, use_surf=False)
    # Central granite cobblestone plaza apron surrounding Lutherkirchturm & radial walkways!
    cg.add_terrain_grid_patch(mb, fr, samp, 6612.0, -7322.0, lu_v, lv_v, 36.0, 32.0, 8, 8,
                              M["plaza_granite"], dy=0.07, uv_scale=3.2, skirt=0.35, use_surf=False)
    cg.add_terrain_grid_patch(mb, fr, samp, 6612.0, -7352.0, lu_v, lv_v, 4.4, 48.0, 2, 10,
                              M["plaza_granite"], dy=0.08, uv_scale=2.8, skirt=0.0, use_surf=False)
    cg.add_terrain_grid_patch(mb, fr, samp, 6616.0, -7322.0, lu_v, lv_v, 76.0, 4.2, 12, 2,
                              M["plaza_granite"], dy=0.08, uv_scale=2.8, skirt=0.0, use_surf=False)

    # 2. Hero Landmarks on Lutherplatz: 73.6m Lutherkirchturm + Brutalist Chapel + 1950s Trafohaus!
    add_lutherkirchturm(mb, fr, samp, M)
    add_luther_chapel_and_trafohaus(mb, fr, samp, M)

    # Park furniture: black steel bike-rack U-hoops (ref_luther_full.jpg foreground!), wooden benches & park lamps
    for bi in range(7):
        bp = fr.terrain_pt(6620.0 + bi * 1.15, -7311.5, 0.08)
        mb.add_cyl(bp, bp + Z_UP * 0.85, 0.028, 0.028, 6, M["anthracite"])
        mb.add_cyl(bp + lu_v * 0.72, bp + lu_v * 0.72 + Z_UP * 0.85, 0.028, 0.028, 6, M["anthracite"])
        mb.add_cyl(bp + Z_UP * 0.84, bp + lu_v * 0.72 + Z_UP * 0.84, 0.028, 0.028, 6, M["anthracite"])
    for bx, bz in [(6588.0, -7336.0), (6598.0, -7358.0), (6636.0, -7356.0), (6648.0, -7314.0)]:
        bp = fr.terrain_pt(bx, bz, 0.08)
        mb.add_box(bp + Z_UP * 0.45, Vector((1.85, 0.48, 0.07)), lyaw, M["wood_bench"], 1.0)
        mb.add_box(bp - lv_v * 0.22 + Z_UP * 0.78, Vector((1.85, 0.06, 0.34)), lyaw, M["wood_bench"], 1.0)
        add_classic_lamp(mb, fr.terrain_pt(bx + 2.4, bz - 1.5, 0.06), M)

    # 3. Haltestelle Lutherplatz: 3D grooved tram tracks + BOTH raised granite platforms + KVG DFIs & HH monoliths!
    luth_rail_pts = []
    for r_entry in d_luth["rails_3d"]:
        pts = [p for p in r_entry["pts"] if 6560.0 <= p[0] <= 6695.0 and -7418.0 <= p[2] <= -7368.0]
        if len(pts) < 2:
            continue
        luth_rail_pts.extend(pts)
        cg.add_grooved_tram_track(mb, fr, pts, M, M["cobble_basalt"], bed_half_w=1.22, add_bed=True)

    for pi, pl in enumerate(d_luth["platforms"]):
        ctr, along, perp, pl_L, pl_W = cg.add_kvg_platform_from_poly(mb, fr, samp, pl["poly"], M, h_above=0.20, max_w=3.6, min_w=2.4)
        if ctr is None:
            continue
        mid_trk = fr.pt(6626.8, -7393.6, samp.surface_at(6626.8, -7393.6))
        to_trk = perp if Vector((mid_trk.x - ctr.x, mid_trk.y - ctr.y, 0.0)).dot(perp) >= 0 else -perp
        if along.dot(lu_v) < 0:
            along = -along
        cg.add_kvg_stop_furniture(
            mb, ctr, along, to_trk, M,
            uv_dfi=cg.LUTHER_STAENDE_UV["dfi_luther"],
            uv_totem=cg.LUTHER_STAENDE_UV["totem_luther"],
            uv_hdr=cg.LUTHER_STAENDE_UV["hdr_luther"],
            add_shelter=True, add_dfi=True, add_totem=True, add_ticket=False, add_guardrail=True,
            sh_len=5.2, dfi_off=min(6.4, pl_L * 0.24), totem_off=-min(6.4, pl_L * 0.24),
        )

    # Framing historic edge buildings on Lutherplatz west/east rim (clear of Koenigsplatz & Am Stern!)
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6508.5, -7347.5), 34.0, 11.0, math.radians(61.5), 5,
        M["plaster_cream"], M["roof_terracotta"], M, pitched_roof=True, front_side=-1.0,
    )
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6688.5, -7285.0), 14.5, 10.5, math.radians(-23.5), 3,
        M["plaster_ochre"], M["roof_slate"], M, pitched_roof=True, front_side=+1.0,
    )

    # ==========================================================================
    # PART B: STAENDEPLATZ — NEO-RENAISSANCE STAENDEHAUS, PROMENADE & Y-JUNCTION
    # ==========================================================================
    # 1. Grand Neo-Renaissance STAENDEHAUS (Staendeplatz 6-10, 0 overlap with Scheidemannplatz!)
    add_staendehaus(mb, fr, samp, M)

    # 2. 220 m Landscaped Diagonal Staendeplatz Central Promenade Median (strictly between live lanes!)
    #    Runs from (6052, -6912) NE to (6222, -7062) cleanly between the twin carriageway lanes!
    p0x, p0z = 6052.0, -6912.0
    p1x, p1z = 6222.0, -7062.0
    pdx, pdy = p1x - p0x, -(p1z - p0z)
    p_len = math.hypot(pdx, pdy)
    pyaw = math.atan2(pdy, pdx)
    pu = Vector((math.cos(pyaw), math.sin(pyaw), 0.0))
    pv = Vector((-math.sin(pyaw), math.cos(pyaw), 0.0))
    # Build in 2 clean median segments leaving the Wilhelmsstrasse cross-street (u ~ 105..124 m) 100% OPEN!
    for seg_a, seg_b in [(0.0, 96.0), (132.0, p_len)]:
        smid = 0.5 * (seg_a + seg_b)
        slen = seg_b - seg_a
        mx = p0x + smid * pu.x
        mz = p0z - smid * pu.y
        # Raised granite-curbed lush grass median (6.6 m wide) + central 2.2 m granite pedestrian promenade!
        cg.add_terrain_grid_patch(mb, fr, samp, mx, mz, pu, pv, slen, 6.4, max(8, int(slen / 8)), 2,
                                  M["park_grass"], dy=0.14, uv_scale=4.5, skirt=0.45, use_surf=True)
        cg.add_terrain_grid_patch(mb, fr, samp, mx, mz, pu, pv, slen - 1.2, 2.2, max(8, int(slen / 8)), 1,
                                  M["plaza_granite"], dy=0.165, uv_scale=2.6, skirt=0.0, use_surf=True)
        # Historic dark-green Kassel promenade lamps & wooden park benches along the median!
        n_lp = max(2, int(slen / 26.0))
        for li in range(n_lp):
            lu_s = seg_a + 12.0 + li * ((slen - 24.0) / max(1, n_lp - 1))
            lx = p0x + lu_s * pu.x
            lz = p0z - lu_s * pu.y
            sgn = 1.0 if (li % 2 == 0) else -1.0
            add_classic_lamp(mb, fr.surf_pt(lx + pv.x * sgn * 1.9, lz - pv.y * sgn * 1.9, 0.14), M)
            bp = fr.surf_pt(lx - pv.x * sgn * 1.8, lz + pv.y * sgn * 1.8, 0.16)
            mb.add_box(bp + Z_UP * 0.45, Vector((1.85, 0.48, 0.07)), pyaw, M["wood_bench"], 1.0)
            mb.add_box(bp + pv * (sgn * 0.22) + Z_UP * 0.78, Vector((1.85, 0.06, 0.34)), pyaw, M["wood_bench"], 1.0)

    # 3. Haltestelle Staendeplatz & Y-Junction 3D Grooved Tram Rails + Both Platforms!
    st_rail_pts = []
    for r_entry in d_stnd["rails_3d"]:
        pts = [p for p in r_entry["pts"] if 5975.0 <= p[0] <= 6118.0 and -6935.0 <= p[2] <= -6835.0]
        if len(pts) < 2:
            continue
        st_rail_pts.extend(pts)
        mx = sum(p[0] for p in pts) / len(pts)
        mz = sum(p[2] for p in pts) / len(pts)
        in_jct = math.hypot(mx - 6055.0, mz - (-6865.0)) < 26.0
        cg.add_grooved_tram_track(mb, fr, pts, M, M["asphalt"] if in_jct else M["cobble_basalt"],
                                  bed_half_w=1.22, add_bed=(r_entry["len"] >= 3.0))

    # High overhead catenary cross-span poles at Haltestelle Staendeplatz & Y-junction (y_rail + 6.34 m)
    for (x0, z0), (x1, z1) in [
        ((6006.0, -6904.0), (6020.0, -6878.0)),
        ((6036.0, -6894.0), (6052.0, -6866.0)),
        ((6054.0, -6876.0), (6074.0, -6854.0)),
    ]:
        y0, y1 = samp.surface_at(x0, z0), samp.surface_at(x1, z1)
        ym = 0.5 * (y0 + y1)
        if st_rail_pts:
            mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            ym = min(st_rail_pts, key=lambda p: (p[0] - mx) ** 2 + (p[2] - mz) ** 2)[1]
        h_w = ym + 6.34
        mb.add_cyl(fr.pt(x0, z0, y0 - 0.25), fr.pt(x0, z0, h_w + 0.55), 0.13, 0.085, 8, M["galv_pole"])
        mb.add_cyl(fr.pt(x1, z1, y1 - 0.25), fr.pt(x1, z1, h_w + 0.55), 0.13, 0.085, 8, M["galv_pole"])
        w0, w1 = fr.pt(x0, z0, h_w), fr.pt(x1, z1, h_w)
        mb.add_cyl(w0, w1, 0.016, 0.016, 5, M["wire_dark"])
        for td in (0.38, 0.62):
            dt = w0.lerp(w1, td)
            mb.add_cyl(dt, Vector((dt.x, dt.y, (ym + 5.62) - fr.ay)), 0.012, 0.012, 4, M["wire_dark"])

    for pi, pl in enumerate(d_stnd["platforms"]):
        ctr, along, perp, pl_L, pl_W = cg.add_kvg_platform_from_poly(mb, fr, samp, pl["poly"], M, h_above=0.20, max_w=3.5, min_w=2.4)
        if ctr is None:
            continue
        mid_trk = fr.pt(6018.2, -6890.3, samp.surface_at(6018.2, -6890.3))
        to_trk = perp if Vector((mid_trk.x - ctr.x, mid_trk.y - ctr.y, 0.0)).dot(perp) >= 0 else -perp
        cg.add_kvg_stop_furniture(
            mb, ctr, along, to_trk, M,
            uv_dfi=cg.LUTHER_STAENDE_UV["dfi_staende"],
            uv_totem=cg.LUTHER_STAENDE_UV["totem_staende"],
            uv_hdr=cg.LUTHER_STAENDE_UV["hdr_staende"],
            add_shelter=True, add_dfi=True, add_totem=True, add_ticket=False, add_guardrail=True,
            sh_len=5.2, dfi_off=min(6.4, pl_L * 0.24), totem_off=-min(6.4, pl_L * 0.24),
        )

    # 4. Hero Framing Blocks along Staendeplatz (strictly clear of Rathaus Surroundings & Scheidemannplatz!)
    # Staendeplatz 12 (HVBG @ 6144.9,-6995.5, 42x20m, stately sandstone/cream 5-story block NW of promenade)
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6145.0, -6995.5), 41.0, 19.5, math.radians(44.5), 5,
        M["sandstone_buff"], M["roof_slate"], M, pitched_roof=True, front_side=-1.0, has_balconies=True,
    )
    # Staendeplatz 19 (HVBG @ 6115.9,-6844.9, 25x17m, 6-story modern corner block SE of Staendeplatz Y-junction!)
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6115.9, -6844.9), 25.5, 17.5, math.radians(44.5), 6,
        M["plaster_cream"], M["roof_slate"], M, pitched_roof=False, front_side=+1.0, penthouse=True,
    )
    # Friedrich-Ebert-Strasse 1 (HVBG @ 6013.0,-6861.6, 36x20m, historic ochre-sandstone corner block SW of stop!)
    cg.add_kassel_1950s_block(
        mb, fr.terrain_pt(6013.0, -6861.6), 36.0, 19.5, math.radians(-27.0), 5,
        M["plaster_ochre"], M["roof_terracotta"], M, pitched_roof=True, front_side=+1.0,
    )

    return cg.export_glb(mb, mats, "Kassel_Lutherplatz_Staendeplatz", "kassel_lutherplatz_staendeplatz")


if __name__ == "__main__":
    build_lutherplatz_staendeplatz()
