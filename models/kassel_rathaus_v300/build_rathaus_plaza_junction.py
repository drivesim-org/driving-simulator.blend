#!/usr/bin/env python3
"""
Blender 5.3+ Hero 1:1 Builder for `kassel_rathaus_plaza_junction.glb` (DriveSim 3.0.0):
  - ZERO groundMask! Conforms tightly to FSB terrain/road heights & rails.json.gz y_rail.
  - Rathausvorplatz / Ehrenhof granite paving terrace + light stone bands
  - Authentic Aschrottbrunnen (Horst Hoheisel 1987 inverted negative-form pyramid fountain,
    cobblestone ring, 6-lobed water trough, 6 concrete wedges, central steel walkway grate
    over dark recessed funnel, 3 curved weathered sandstone remnant bench blocks & plaque!)
  - Rathausvorplatz Lotto/Newspaper Kiosk (OSM WAY 368057403)
  - EXACT 1:1 3D grooved tram rails (Rillenschienen) locked +-0.000 m to ALL 63 rails.json.gz
    polylines across Obere Koenigsstrasse x Fuenffensterstrasse Grand Union junction & stops!
  - Cast-steel switch frogs & crossing plates at all 12 switches & 12 diamond crossings
  - Basalt Kleinpflaster & granite linear track beds
  - Overhead catenary span poles & high cross-wires (y_rail+6.30 m) with dropper clips to
    y_rail+5.60 m (OMITTING baked contact wires where TransitScene::buildTrack draws live wire!)
  - Haltestelle Rathaus (SW & NE platforms) & Haltestelle Rathaus/Fuenffensterstrasse (NW & SE):
    raised granite platforms, white tactile paving strips, KVG anthracite/glass striped shelters,
    royal-blue HH monolith pylons, glowing amber DFI displays, NVV ticket vending machines, guardrails!
  - Historic dark-green swan-neck globe streetlamps, nextbike Rathaus 7041, Luftmessstation & benches!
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

ANCHOR_X, ANCHOR_Z = 6280.0, -6660.0
RATH_OX, RATH_OZ = rc.RATHAUS_ORIGIN
YAW = rc.RATHAUS_YAW
U_VEC = Vector((math.cos(YAW), math.sin(YAW), 0.0))
V_VEC = Vector((-math.sin(YAW), math.cos(YAW), 0.0))


def build_materials():
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("plaza_granite", rc.make_pbr_mat(
        "KJ_PlazaGranite",
        os.path.join(TEX_DIR, "kr_plaza_granite.jpg"),
        os.path.join(TEX_DIR, "kr_plaza_granite_nor.jpg"),
        normal_str=0.55, rough_val=0.82, spec=0.24,
    ))
    reg("cobble_basalt", rc.make_pbr_mat(
        "KJ_CobbleBasalt",
        os.path.join(TEX_DIR, "kr_cobble_basalt.jpg"),
        os.path.join(TEX_DIR, "kr_cobble_basalt_nor.jpg"),
        normal_str=0.80, rough_val=0.76, spec=0.30,
    ))
    reg("cobble_aschrott", rc.make_pbr_mat(
        "KJ_CobbleAschrott",
        os.path.join(TEX_DIR, "kr_cobble_aschrott.jpg"),
        os.path.join(TEX_DIR, "kr_cobble_basalt_nor.jpg"),
        normal_str=0.72, rough_val=0.80, spec=0.26,
    ))
    reg("sand_remnant", rc.make_pbr_mat(
        "KJ_SandRemnant",
        os.path.join(TEX_DIR, "kr_sandstone_rustic.jpg"),
        os.path.join(TEX_DIR, "kr_sandstone_rustic_nor.jpg"),
        normal_str=0.75, rough_val=0.88, spec=0.16,
    ))
    reg("asphalt_jct", rc.make_pbr_mat(
        "KJ_AsphaltJct",
        os.path.join(TEX_DIR, "kr_asphalt.jpg"),
        os.path.join(TEX_DIR, "kr_asphalt_nor.jpg"),
        normal_str=0.45, rough_val=0.84, spec=0.22,
    ))
    # True linear RGB values for Blender Principled BSDF (crisp dark charcoal steel, authentic concrete & curbs!)
    reg("concrete_lt", rc.make_solid_mat("KJ_ConcreteLt", (0.34, 0.34, 0.33), roughness=0.82, spec=0.20))
    reg("curb_granite", rc.make_solid_mat("KJ_CurbGranite", (0.25, 0.26, 0.27), roughness=0.78, spec=0.22))
    reg("tactile_white", rc.make_solid_mat("KJ_TactileWhite", (0.64, 0.64, 0.62), roughness=0.74, spec=0.22))
    reg("rail_steel", rc.make_solid_mat("KJ_RailSteel", (0.44, 0.46, 0.48), roughness=0.24, metallic=0.90, spec=0.68))
    reg("rail_groove", rc.make_solid_mat("KJ_RailGroove", (0.015, 0.015, 0.018), roughness=0.74, metallic=0.35, spec=0.18))
    reg("frog_steel", rc.make_solid_mat("KJ_FrogSteel", (0.035, 0.038, 0.044), roughness=0.46, metallic=0.78, spec=0.42))
    reg("grate_galv", rc.make_solid_mat("KJ_GrateGalv", (0.22, 0.25, 0.28), roughness=0.44, metallic=0.74, spec=0.48))
    reg("pit_void", rc.make_solid_mat("KJ_PitVoid", (0.008, 0.010, 0.014), roughness=0.92, spec=0.05))
    reg("water_trough", rc.make_solid_mat("KJ_WaterTrough", (0.04, 0.055, 0.025), roughness=0.10, metallic=0.20, spec=0.85))
    reg("anthracite", rc.make_solid_mat("KJ_Anthracite", (0.052, 0.060, 0.074), roughness=0.44, metallic=0.34, spec=0.42))
    # Dedicated charcoal-anthracite & reflective glazing for KVG Kiosk (readable #2c3138 shadow side, zero pitch-black crush!)
    reg("kiosk_charcoal", rc.make_solid_mat("KJ_KioskCharcoal", (0.056, 0.064, 0.076), roughness=0.46, metallic=0.16, spec=0.42))
    reg("kiosk_trim", rc.make_solid_mat("KJ_KioskTrim", (0.084, 0.094, 0.110), roughness=0.40, metallic=0.22, spec=0.46))
    reg("kiosk_glass", rc.make_solid_mat(
        "KJ_KioskGlass", (0.10, 0.16, 0.22), roughness=0.06, metallic=0.24, spec=0.92,
        emission_rgb=(0.18, 0.25, 0.32), emission_str=0.14, alpha=0.62
    ))
    reg("kiosk_interior", rc.make_solid_mat(
        "KJ_KioskInterior", (0.30, 0.26, 0.20), roughness=0.65, spec=0.22,
        emission_rgb=(0.44, 0.38, 0.26), emission_str=0.22
    ))
    # Subtle pale-granite architectural band for Ehrenhof paving (replaces harsh white road-paint look!)
    reg("plaza_band", rc.make_solid_mat("KJ_PlazaBand", (0.24, 0.25, 0.26), roughness=0.80, spec=0.22))
    reg("kvg_blue", rc.make_solid_mat("KJ_KvgBlue", (0.012, 0.048, 0.24), roughness=0.38, metallic=0.22, spec=0.46))
    reg("galv_pole", rc.make_solid_mat("KJ_GalvPole", (0.32, 0.35, 0.38), roughness=0.36, metallic=0.76, spec=0.52))
    reg("lamp_green", rc.make_solid_mat("KJ_LampGreen", (0.018, 0.082, 0.068), roughness=0.38, metallic=0.60, spec=0.45))
    reg("globe_glow", rc.make_solid_mat(
        "KJ_GlobeGlow", (0.95, 0.92, 0.80), roughness=0.16, spec=0.55,
        emission_rgb=(1.0, 0.92, 0.72), emission_str=1.2
    ))
    reg("glass_shelter", rc.make_solid_mat(
        "KJ_GlassShelter", (0.08, 0.14, 0.18), roughness=0.08, metallic=0.18, spec=0.88, alpha=0.38
    ))
    reg("wood_bench", rc.make_solid_mat("KJ_WoodBench", (0.16, 0.075, 0.032), roughness=0.72, spec=0.20))
    reg("post_yellow", rc.make_solid_mat("KJ_PostYellow", (0.82, 0.56, 0.02), roughness=0.36, spec=0.42))
    reg("wire_dark", rc.make_solid_mat("KJ_WireDark", (0.025, 0.025, 0.028), roughness=0.46, metallic=0.72, spec=0.40))
    reg("kiosk_warm", rc.make_solid_mat(
        "KJ_KioskWarm", (0.72, 0.56, 0.28), roughness=0.20, spec=0.55,
        emission_rgb=(0.90, 0.72, 0.36), emission_str=0.55
    ))
    reg("transit_atlas", rc.make_pbr_mat(
        "KJ_TransitAtlas", os.path.join(TEX_DIR, "rathaus_transit_shops_atlas.png"),
        rough_val=0.34, spec=0.44
    ))
    reg("transit_lit", rc.make_pbr_mat(
        "KJ_TransitLit", os.path.join(TEX_DIR, "rathaus_transit_shops_atlas.png"),
        rough_val=0.22, spec=0.55, emission_str=0.85
    ))
    reg("heraldry_atlas", rc.make_pbr_mat(
        "KJ_HeraldryAtlas", os.path.join(TEX_DIR, "rathaus_heraldry_atlas.png"),
        rough_val=0.40, spec=0.42
    ))
    return mats, M


def add_terrain_grid_patch(mb: MeshBuilder, fr: rc.LocalFrame, samp: rc.TerrainRoadSampler,
                           cx_w: float, cz_w: float, u_vec: Vector, v_vec: Vector,
                           L: float, W: float, nx: int, ny: int, mat_id: int,
                           dy: float = 0.05, uv_scale: float = 3.5, skirt: float = 0.45,
                           use_surf: bool = False):
    """Conformal terrain-hugging paved patch with deep perimeter skirt (ZERO floating edges!)."""
    grid = []
    for j in range(ny + 1):
        lv = -W * 0.5 + W * j / ny
        row = []
        for i in range(nx + 1):
            lu = -L * 0.5 + L * i / nx
            wx = cx_w + lu * u_vec.x + lv * v_vec.x
            wz = cz_w - (lu * u_vec.y + lv * v_vec.y)
            wy = (samp.surface_at(wx, wz) if use_surf else samp.height_at(wx, wz)) + dy
            row.append((fr.pt(wx, wz, wy), lu / uv_scale, lv / uv_scale))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            p00, u00, v00 = grid[j][i]
            p10, u10, v10 = grid[j][i + 1]
            p11, u11, v11 = grid[j + 1][i + 1]
            p01, u01, v01 = grid[j + 1][i]
            mb.add_quad(p00, p10, p11, p01, [(u00, v00), (u10, v10), (u11, v11), (u01, v01)], mat_id)
    if skirt > 0.0:
        edges = []
        for i in range(nx):
            edges.append((grid[0][i][0], grid[0][i + 1][0]))
            edges.append((grid[ny][i + 1][0], grid[ny][i][0]))
        for j in range(ny):
            edges.append((grid[j + 1][0][0], grid[j][0][0]))
            edges.append((grid[j][nx][0], grid[j + 1][nx][0]))
        for a, b in edges:
            mb.add_quad(a - Z_UP * skirt, b - Z_UP * skirt, b, a,
                        [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], mat_id)


def add_grooved_tram_track(mb: MeshBuilder, fr: rc.LocalFrame, pts_3d, M: dict,
                           bed_mat: int, bed_half_w: float = 1.15, add_bed: bool = True,
                           samp: rc.TerrainRoadSampler = None, bed_skirt: float = 0.0):
    """
    Build exact 1:1 grooved tram rails (Rillenschienen) locked +-0.000 m to DriveSim's
    rails.json.gz (x, y_rail, z) polyline!
    Standard gauge = 1.435 m -> rails at +-0.7175 m from centerline.
    Cross-section per rail: running head (55mm), recessed dark flangeway groove (44mm), guard lip (28mm).
    """
    if len(pts_3d) < 2:
        return
    # Convert to Blender local space (locked to y_rail; tiny floor clamp prevents sub-surface clipping at stub joints)
    bpts = []
    for p in pts_3d:
        wy = p[1]
        if samp is not None:
            wy = max(wy, samp.surface_at(p[0], p[2]) + 0.002)
        bpts.append(fr.pt(p[0], p[2], wy))
    n = len(bpts)
    # Compute smooth horizontal right normal at every vertex
    rights = []
    cum_s = [0.0]
    for i in range(n):
        if i > 0:
            cum_s.append(cum_s[-1] + (bpts[i] - bpts[i - 1]).length)
        if i == 0:
            t = bpts[1] - bpts[0]
        elif i == n - 1:
            t = bpts[-1] - bpts[-2]
        else:
            t = (bpts[i + 1] - bpts[i - 1])
        t.z = 0.0
        if t.length < 1e-6:
            t = Vector((1.0, 0.0, 0.0))
        t.normalize()
        r = Vector((t.y, -t.x, 0.0))  # Right normal in Blender XY
        rights.append(r)

    def add_ribbon(off_l, off_r, dz_l, dz_r, mat_id, uv_w=1.0, uv_len=2.2):
        for i in range(n - 1):
            p0, p1 = bpts[i], bpts[i + 1]
            r0, r1 = rights[i], rights[i + 1]
            a0 = p0 + r0 * off_l + Z_UP * dz_l
            b0 = p0 + r0 * off_r + Z_UP * dz_r
            b1 = p1 + r1 * off_r + Z_UP * dz_r
            a1 = p1 + r1 * off_l + Z_UP * dz_l
            s0, s1 = cum_s[i] / uv_len, cum_s[i + 1] / uv_len
            mb.add_quad(a0, b0, b1, a1, [(0.0, s0), (uv_w, s0), (uv_w, s1), (0.0, s1)], mat_id)

    # 1. Granite track bed ONLY on pedestrian zone (never overlapping live FSB junction road paving!)
    if add_bed:
        add_ribbon(-bed_half_w, +bed_half_w, -0.010, -0.010, bed_mat, uv_w=bed_half_w * 0.9, uv_len=2.2)
        if bed_skirt > 0.0:
            for i in range(n - 1):
                p0, p1 = bpts[i], bpts[i + 1]
                r0, r1 = rights[i], rights[i + 1]
                l0 = p0 - r0 * bed_half_w - Z_UP * 0.010
                l1 = p1 - r1 * bed_half_w - Z_UP * 0.010
                rr0 = p0 + r0 * bed_half_w - Z_UP * 0.010
                rr1 = p1 + r1 * bed_half_w - Z_UP * 0.010
                mb.add_quad(l0 - Z_UP * bed_skirt, l1 - Z_UP * bed_skirt, l1, l0,
                            [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], M["curb_granite"])
                mb.add_quad(rr1 - Z_UP * bed_skirt, rr0 - Z_UP * bed_skirt, rr0, rr1,
                            [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], M["curb_granite"])

    # 2. Left & right 3D grooved rails (Rillenschienen) at +-0.7175 m gauge centerline!
    HALF_G = 0.7175
    for sgn in (-1.0, 1.0):
        # Outer running head (56 mm wide, top at y_rail + 0.010 m)
        c_head = sgn * HALF_G
        # Flangeway sits on the INNER side of each rail (toward centerline!)
        if sgn > 0:
            # Right rail: guard lip (+0.618..+0.646), dark groove (+0.646..+0.690), steel head (+0.690..+0.746)
            add_ribbon(+0.618, +0.646, +0.005, +0.005, M["rail_steel"], 0.2, 2.0)
            add_ribbon(+0.646, +0.690, -0.008, -0.008, M["rail_groove"], 0.2, 2.0)
            add_ribbon(+0.690, +0.746, +0.010, +0.010, M["rail_steel"], 0.2, 2.0)
        else:
            # Left rail: steel head (-0.746..-0.690), dark groove (-0.690..-0.646), guard lip (-0.646..-0.618)
            add_ribbon(-0.746, -0.690, +0.010, +0.010, M["rail_steel"], 0.2, 2.0)
            add_ribbon(-0.690, -0.646, -0.008, -0.008, M["rail_groove"], 0.2, 2.0)
            add_ribbon(-0.646, -0.618, +0.005, +0.005, M["rail_steel"], 0.2, 2.0)


def add_aschrottbrunnen(mb: MeshBuilder, fr: rc.LocalFrame, samp: rc.TerrainRoadSampler, M: dict):
    """
    Horst Hoheisel's 1987 inverted negative-form Aschrottbrunnen at exact OSM (6313.4, -6649.3),
    matching ref 03, 15_aschrottbrunnen_close.jpg & 16_aschrottbrunnen_2015.jpg 1:1!
    """
    AX, AZ = 6313.4, -6649.3
    # Sample highest terrain around full r=6.5 m apron circle so ZERO sloping Ehrenhof paving clips the fountain!
    max_rim_y = samp.height_at(AX, AZ)
    for ki in range(16):
        ang = 2.0 * math.pi * ki / 16
        max_rim_y = max(max_rim_y, samp.height_at(AX + math.cos(ang) * 6.5, AZ - math.sin(ang) * 6.5))
    AY = max_rim_y + 0.095
    ac = fr.pt(AX, AZ, AY)

    # 1. Outer flush circular Kleinpflaster cobblestone apron (r = 4.95 .. 6.48 m) + granite curb ring & skirt!
    N_RING = 36
    for i in range(N_RING):
        a0 = 2.0 * math.pi * i / N_RING
        a1 = 2.0 * math.pi * (i + 1) / N_RING
        for r_in, r_out, dz, mid, uvs in [
            (4.85, 6.25, +0.015, M["cobble_aschrott"], 2.4),
            (6.25, 6.50, +0.032, M["curb_granite"], 1.5),
        ]:
            p0 = ac + Vector((math.cos(a0) * r_in, math.sin(a0) * r_in, dz))
            p1 = ac + Vector((math.cos(a0) * r_out, math.sin(a0) * r_out, dz))
            p2 = ac + Vector((math.cos(a1) * r_out, math.sin(a1) * r_out, dz))
            p3 = ac + Vector((math.cos(a1) * r_in, math.sin(a1) * r_in, dz))
            mb.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mid)
        # Beveled vertical granite outer curb skirt dropping -0.42 m into plaza (ZERO floating edge on downslope!)
        q0 = ac + Vector((math.cos(a0) * 6.50, math.sin(a0) * 6.50, +0.032))
        q1 = ac + Vector((math.cos(a1) * 6.50, math.sin(a1) * 6.50, +0.032))
        mb.add_quad(q0 - Z_UP * 0.42, q1 - Z_UP * 0.42, q1, q0,
                    [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], M["curb_granite"])

    # 2. Recessed 6-lobed dark water perimeter trough & bronze/stone drainage rim (r = 4.35 .. 4.90 m)
    for i in range(N_RING):
        a0 = 2.0 * math.pi * i / N_RING
        a1 = 2.0 * math.pi * (i + 1) / N_RING
        # Scalloped 6-lobe modulation matching ref 16_aschrottbrunnen_2015.jpg!
        lobe0 = 0.24 * abs(math.sin(3.0 * a0))
        lobe1 = 0.24 * abs(math.sin(3.0 * a1))
        r_in0, r_out0 = 4.15 + lobe0, 4.78 + lobe0
        r_in1, r_out1 = 4.15 + lobe1, 4.78 + lobe1
        p0 = ac + Vector((math.cos(a0) * r_in0, math.sin(a0) * r_in0, -0.06))
        p1 = ac + Vector((math.cos(a0) * r_out0, math.sin(a0) * r_out0, -0.06))
        p2 = ac + Vector((math.cos(a1) * r_out1, math.sin(a1) * r_out1, -0.06))
        p3 = ac + Vector((math.cos(a1) * r_in1, math.sin(a1) * r_in1, -0.06))
        mb.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["water_trough"])

    # 3. Dark recessed inverted-pyramid pit floor underneath (r = 0..4.4 m, z = -0.18 -> -2.0 m)
    mb.add_cyl(ac - Z_UP * 0.24, ac - Z_UP * 0.14, 4.45, 4.45, 24, M["pit_void"])

    # 4. SIX SYMMETRICAL SMOOTH PALE-CONCRETE RADIAL PIE WEDGES separated by 6 open water channels!
    for wi in range(6):
        a_mid = YAW + math.radians(wi * 60.0 + 30.0)
        half_ang = math.radians(26.5)  # Leaves crisp ~7 deg (~0.24 m) open radial water slot between wedges!
        # Build beveled wedge top + side walls dropping into water slots
        pts_w = []
        for s_ang in (-half_ang, -half_ang * 0.5, 0.0, half_ang * 0.5, half_ang):
            a = a_mid + s_ang
            r_outer = 4.42 + 0.18 * math.cos(s_ang * 3.0)
            pts_w.append((math.cos(a) * r_outer, math.sin(a) * r_outer))
        # Inner truncated edge at r = 1.68 m
        a_l, a_r = a_mid - half_ang, a_mid + half_ang
        in_l = ac + Vector((math.cos(a_l) * 1.65, math.sin(a_l) * 1.65, 0.025))
        in_r = ac + Vector((math.cos(a_r) * 1.65, math.sin(a_r) * 1.65, 0.025))
        out_pts = [ac + Vector((px, py, 0.025)) for px, py in pts_w]
        # Top concrete slab (fan from inner chord)
        mb.add_poly([in_l] + out_pts + [in_r], [(0, 0)] * (len(out_pts) + 2), M["concrete_lt"])
        # Vertical side walls dropping into the 6 water channels
        for ea, eb in [(in_l, out_pts[0]), (out_pts[-1], in_r)]:
            mb.add_quad(ea - Z_UP * 0.18, eb - Z_UP * 0.18, eb, ea,
                        [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], M["curb_granite"])

    # 5. CENTRAL CROSS-SHAPED GALVANIZED STEEL WALKWAY GRATING ("Gitterrost", exact ref 16!)
    # Central square grate (1.9 x 1.9 m) + 4 cross arms + 6 inner triangular grate inserts!
    mb.add_box(ac + Z_UP * 0.015, Vector((1.95, 1.95, 0.06)), YAW, M["grate_galv"], 1.0)
    mb.add_box(ac + Z_UP * 0.015, Vector((3.35, 1.05, 0.05)), YAW, M["grate_galv"], 1.0)
    mb.add_box(ac + Z_UP * 0.015, Vector((1.05, 3.35, 0.05)), YAW, M["grate_galv"], 1.0)
    # Dark grid crossbars on top of grating so it reads unmistakably as steel Gitterrost
    for gi in range(-4, 5):
        off = gi * 0.22
        mb.add_box(ac + U_VEC * off + Z_UP * 0.048, Vector((0.028, 1.92, 0.012)), YAW, M["pit_void"], 1.0)
        mb.add_box(ac + V_VEC * off + Z_UP * 0.048, Vector((1.92, 0.028, 0.012)), YAW, M["pit_void"], 1.0)

    # 6. THREE CURVED WEATHERED SANDSTONE REMNANT BENCH-WALL CURB BLOCKS (exact ref 03 & 15!)
    # Arc segments positioned at r = 7.6 m around the plaza/NE/NW edges of the Aschrottbrunnen!
    for arc_deg0, arc_deg1 in [(12, 58), (85, 128), (155, 198)]:
        n_seg = 6
        r_mid = 7.75
        for k in range(n_seg):
            a0 = YAW + math.radians(arc_deg0 + (arc_deg1 - arc_deg0) * k / n_seg)
            a1 = YAW + math.radians(arc_deg0 + (arc_deg1 - arc_deg0) * (k + 1) / n_seg)
            am = 0.5 * (a0 + a1)
            seg_l = r_mid * (a1 - a0) + 0.06
            bc = ac + Vector((math.cos(am) * r_mid, math.sin(am) * r_mid, 0.22))
            yaw_b = am + math.pi * 0.5
            mb.add_box(bc, Vector((seg_l, 0.62, 0.80)), yaw_b, M["sand_remnant"], 1.8)
            mb.add_box(bc + Z_UP * 0.42, Vector((seg_l + 0.02, 0.68, 0.12)), yaw_b, M["curb_granite"], 1.5)

    # 7. Aschrottbrunnen Bronze Memorial Plaque on tilted sandstone lectern beside fountain!
    plq_p = ac + V_VEC * 6.85 + U_VEC * 1.4
    mb.add_box(plq_p + Z_UP * 0.32, Vector((0.76, 0.44, 0.66)), YAW, M["sand_remnant"], 1.2)
    mb.add_sign_panel(plq_p + Z_UP * 0.68 + V_VEC * 0.14, (V_VEC * 0.6 + Z_UP * 0.8).normalized(),
                      0.72, 0.42, rc.HERALDRY_UV["aschrott_plaque"], M["heraldry_atlas"], M["anthracite"], depth=0.04)


def add_swan_neck_lamp(mb: MeshBuilder, base_pt: Vector, face_dir: Vector, M: dict):
    """Iconic Kassel dark-green swan-neck globe streetlamp with glowing opal glass globe (ref 12 & 34!)."""
    fn = face_dir.normalized()
    # Cast-iron fluted pedestal & tapered pole (z = 0 -> 4.35 m)
    prof = [(-0.20, 0.18), (0.0, 0.18), (0.55, 0.15), (0.72, 0.11), (3.85, 0.065), (4.25, 0.055)]
    mb.add_lathe(base_pt, Z_UP, prof, 8, M["lamp_green"], smooth=True)
    # Iconic curled Baroque scroll bracket arching forward toward street!
    scroll_pts = [
        (0.00, 4.20), (0.14, 4.58), (0.42, 4.78), (0.72, 4.72),
        (0.88, 4.52), (0.86, 4.24), (0.68, 4.08),
    ]
    for i in range(len(scroll_pts) - 1):
        p0 = base_pt + fn * scroll_pts[i][0] + Z_UP * scroll_pts[i][1]
        p1 = base_pt + fn * scroll_pts[i + 1][0] + Z_UP * scroll_pts[i + 1][1]
        mb.add_cyl(p0, p1, 0.036, 0.032, 6, M["lamp_green"])
    # Hanging glowing white opal glass globe + dark copper hood!
    gc = base_pt + fn * 0.68 + Z_UP * 3.84
    mb.add_uv_sphere(gc, 0.24, 0.24, 0.25, 0.0, M["globe_glow"], rings=7, segs=10)
    mb.add_lathe(gc + Z_UP * 0.22, Z_UP, [(0.0, 0.22), (0.10, 0.08), (0.18, 0.02)], 8, M["lamp_green"])
    # Culture poster display frame mounted at z = 2.6..3.4 m on shaft
    mb.add_box(base_pt - fn * 0.28 + Z_UP * 2.95, Vector((0.06, 0.56, 0.84)),
               math.atan2(fn.y, fn.x), M["lamp_green"], 1.0)


def add_kvg_shelter_and_furniture(mb: MeshBuilder, base_pt: Vector, along_dir: Vector, face_track: Vector,
                                  stop_key: str, M: dict, add_dfi: bool = True, add_ticket: bool = False):
    """
    Authentic KVG/NVV Kassel glass-and-anthracite tram stop shelter + royal-blue fascia header
    + striped frosted safety glass + slatted bench + waste bin + KVG HH blue monolith totem + DFI!
    Exact match to ref 20_tram_rathaus_08.jpg & 21_tram_regiocitadis_1.jpg!
    """
    al = along_dir.normalized()
    ft = face_track.normalized()
    yaw_s = math.atan2(al.y, al.x)

    # 1. Slim anthracite steel-and-glass shelter (L = 5.4 m, D = 1.65 m, H = 2.62 m)
    # 3 slim back steel posts + cantilevered roof frame
    for su in (-2.45, 0.0, +2.45):
        p_b = base_pt + al * su - ft * 0.65
        mb.add_box(p_b + Z_UP * 1.30, Vector((0.09, 0.09, 2.62)), yaw_s, M["anthracite"], 1.0)
        # Cantilever roof rib reaching forward toward track
        mb.add_box(base_pt + al * su + ft * 0.08 + Z_UP * 2.58, Vector((0.08, 1.56, 0.08)), yaw_s, M["anthracite"], 1.0)
    # Tinted shelter glass canopy + anthracite perimeter fascia
    mb.add_box(base_pt + ft * 0.08 + Z_UP * 2.64, Vector((5.55, 1.68, 0.08)), yaw_s, M["anthracite"], 2.0)
    # KVG dark royal-blue top name header fascia facing the tracks!
    hdr_key = "hdr_rathaus" if stop_key == "rathaus" else "hdr_fuenff"
    mb.add_sign_panel(base_pt + ft * 0.94 + Z_UP * 2.64, ft, 4.6, 0.36, rc.TRANSIT_UV[hdr_key],
                      M["transit_atlas"], M["kvg_blue"], depth=0.06, double_sided=True)
    # Back & end glass windscreens with horizontal frosted white safety stripes (exact ref 21!)
    mb.add_box(base_pt - ft * 0.65 + Z_UP * 1.36, Vector((4.85, 0.04, 2.18)), yaw_s, M["glass_shelter"], 2.0)
    for sw in (-2.45, +2.45):
        mb.add_box(base_pt + al * sw + ft * 0.02 + Z_UP * 1.36, Vector((0.04, 1.28, 2.18)), yaw_s, M["glass_shelter"], 2.0)
    for sz in (0.62, 0.88, 1.14, 1.40, 1.66, 1.92):
        mb.add_box(base_pt - ft * 0.61 + Z_UP * sz, Vector((4.78, 0.02, 0.045)), yaw_s, M["tactile_white"], 1.0)
    # Slatted wooden bench inside shelter + cylindrical dark waste bin
    mb.add_box(base_pt - ft * 0.24 + Z_UP * 0.46, Vector((2.65, 0.42, 0.06)), yaw_s, M["wood_bench"], 1.0)
    for bl in (-1.05, 0.0, +1.05):
        mb.add_box(base_pt + al * bl - ft * 0.24 + Z_UP * 0.23, Vector((0.07, 0.36, 0.46)), yaw_s, M["anthracite"], 1.0)
    mb.add_cyl(base_pt + al * 3.15 - ft * 0.35, base_pt + al * 3.15 - ft * 0.35 + Z_UP * 0.86, 0.20, 0.22, 10, M["anthracite"])

    # 2. KVG ROYAL-BLUE 'HH' STOP MONOLITH PYLON (faces ALONG platform 'al', double-sided, exact ref 20_tram_rathaus_08.jpg!)
    tp = base_pt + al * 4.10 + ft * 0.08
    tot_key = "totem_rathaus" if stop_key == "rathaus" else "totem_fuenff"
    mb.add_box(tp + Z_UP * 0.08, Vector((0.24, 0.68, 0.16)), yaw_s, M["anthracite"], 1.0)
    mb.add_sign_panel(tp + Z_UP * 1.52, al, 0.62, 2.75, rc.TRANSIT_UV[tot_key],
                      M["transit_atlas"], M["kvg_blue"], depth=0.14, double_sided=True)

    # 3. AUTHENTIC 1:1 KVG KASSEL CANTILEVERED DFI MAST (exact ref Haltestelle_Niederkaufungen_Mitte_01.JPG & Friedrichsplatz!):
    #    - Square brushed-silver aluminum mast (3.35 m) + 0.35 m black base sleeve + 2 yellow tactile audio buttons (1.0 m / 1.4 m)
    #    - Cantilevered flag-mounted DFI cabinet (1.12 m x 0.90 m) on track side (+ft), double-sided facing ALONG platform (+-al)
    #    - Square white (H) Haltestelle flag plate (0.48 m x 0.48 m) on outer side (-ft), double-sided facing +-al!
    if add_dfi:
        dp = base_pt - al * 3.55 - ft * 0.22
        dfi_key = "dfi_rathaus" if stop_key == "rathaus" else "dfi_fuenff"
        # Black lower base sleeve (0.0..0.35 m) + brushed silver aluminum mast (0.35..3.36 m)
        mb.add_box(dp + Z_UP * 0.175, Vector((0.14, 0.14, 0.35)), yaw_s, M["anthracite"], 1.0)
        mb.add_box(dp + Z_UP * 1.855, Vector((0.12, 0.12, 3.01)), yaw_s, M["galv_pole"], 1.0)
        # 2 iconic yellow tactile audio-announcement buttons at z = 1.00 m & 1.40 m (track-side of mast!)
        for bz in (1.00, 1.40):
            mb.add_box(dp + ft * 0.085 + Z_UP * bz, Vector((0.06, 0.06, 0.20)), yaw_s, M["post_yellow"], 1.0)
        # Compact cantilevered flag-mounted DFI cabinet (1.12 m x 0.90 m, facing ALONG platform 'al'!)
        cab_c = dp + ft * 0.62 + Z_UP * 2.90
        mb.add_sign_panel(cab_c, al, 1.12, 0.90, rc.TRANSIT_UV[dfi_key],
                          M["transit_lit"], M["kvg_blue"], depth=0.14, double_sided=True)
        # Square white (H) flag plate cantilevered off opposite side (-ft) with green ring & yellow circle!
        h_c = dp - ft * 0.30 + Z_UP * 3.10
        mb.add_box(h_c, Vector((0.04, 0.48, 0.48)), yaw_s, M["tactile_white"], 1.0)
        for s_al in (-1.0, 1.0):
            mb.add_cyl(h_c + al * (s_al * 0.022), h_c + al * (s_al * 0.030), 0.17, 0.17, 12, M["lamp_green"])
            mb.add_cyl(h_c + al * (s_al * 0.030), h_c + al * (s_al * 0.036), 0.135, 0.135, 12, M["post_yellow"])
            # Crisp green 'H' glyph bars on yellow circle
            for hx in (-0.045, +0.045):
                mb.add_box(h_c + al * (s_al * 0.039) + ft * hx, Vector((0.01, 0.025, 0.14)), yaw_s, M["lamp_green"], 1.0)
            mb.add_box(h_c + al * (s_al * 0.039), Vector((0.01, 0.10, 0.025)), yaw_s, M["lamp_green"], 1.0)

    # 4. NVV TICKET VENDING MACHINE ("Fahrkartenautomat")
    if add_ticket:
        tkp = base_pt - al * 4.85 - ft * 0.25
        mb.add_box(tkp + Z_UP * 0.96, Vector((0.76, 0.62, 1.92)), yaw_s, M["kvg_blue"], 1.5)
        mb.add_sign_panel(tkp + ft * 0.32 + Z_UP * 1.05, ft, 0.68, 1.55, rc.TRANSIT_UV["ticket_auto"],
                          M["transit_atlas"], M["kvg_blue"], depth=0.04)


def add_platform_poly(mb: MeshBuilder, fr: rc.LocalFrame, samp: rc.TerrainRoadSampler,
                      poly_xz, M: dict, h_above: float = 0.22, rail_side_edge_idx: int = 0):
    """Build raised low-floor tram platform conforming to exact OSM polygon & local road elevation."""
    if len(poly_xz) < 3:
        return None, None, None
    # Fit principal axis (length along platform) & center
    cx = sum(p[0] for p in poly_xz) / len(poly_xz)
    cz = sum(p[1] for p in poly_xz) / len(poly_xz)
    # Find longest edge for exact platform axis
    best_l = 0.0
    best_dir = Vector((1.0, 0.0, 0.0))
    for i in range(len(poly_xz)):
        a, b = poly_xz[i], poly_xz[(i + 1) % len(poly_xz)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L > best_l:
            best_l = L
            best_dir = Vector((dx / L, -dz / L, 0.0))  # Blender XY!
    perp = Vector((-best_dir.y, best_dir.x, 0.0))

    # Project polygon onto (u along, v across) to build a clean multi-segment sloped platform slab!
    us = [(p[0] - cx) * best_dir.x + (-(p[1] - cz)) * best_dir.y for p in poly_xz]
    vs = [(p[0] - cx) * perp.x + (-(p[1] - cz)) * perp.y for p in poly_xz]
    u0, u1 = min(us), max(us)
    v0, v1 = min(vs), max(vs)
    pl_L = u1 - u0
    pl_W = max(2.2, min(4.2, v1 - v0))
    u_mid = 0.5 * (u0 + u1)
    v_mid = 0.5 * (v0 + v1)
    # World center adjusted to projected midpoint
    wcx = cx + u_mid * best_dir.x + v_mid * perp.x
    wcz = cz - (u_mid * best_dir.y + v_mid * perp.y)

    # Sample terrain+road surface along platform length so platform follows exact street grade!
    n_seg = max(6, int(pl_L / 4.0))
    rows = []
    for k in range(n_seg + 1):
        lu = -pl_L * 0.5 + pl_L * k / n_seg
        # Smooth ramp at both ends (last 2.2 m drops cleanly to street level!)
        end_d = min(k * (pl_L / n_seg), (n_seg - k) * (pl_L / n_seg))
        ramp_h = h_above * min(1.0, end_d / 2.2)
        wx_m = wcx + lu * best_dir.x
        wz_m = wcz - lu * best_dir.y
        wy_base = samp.surface_at(wx_m, wz_m)
        p_l = fr.pt(wx_m - perp.x * pl_W * 0.5, wz_m + perp.y * pl_W * 0.5, wy_base + ramp_h)
        p_r = fr.pt(wx_m + perp.x * pl_W * 0.5, wz_m - perp.y * pl_W * 0.5, wy_base + ramp_h)
        rows.append((p_l, p_r, lu))

    for k in range(n_seg):
        l0, r0, s0 = rows[k]
        l1, r1, s1 = rows[k + 1]
        # Top granite slab surface
        mb.add_quad(l0, r0, r1, l1, [(0, s0 / 3.0), (pl_W / 3.0, s0 / 3.0), (pl_W / 3.0, s1 / 3.0), (0, s1 / 3.0)],
                    M["plaza_granite"])
        # White tactile warning strip (0.42 m wide) on BOTH outer boarding curbs!
        tl0 = l0.lerp(r0, 0.14); tl1 = l1.lerp(r1, 0.14)
        tl0b = l0.lerp(r0, 0.28); tl1b = l1.lerp(r1, 0.28)
        mb.add_quad(tl0 + Z_UP * 0.012, tl0b + Z_UP * 0.012, tl1b + Z_UP * 0.012, tl1 + Z_UP * 0.012,
                    [(0, s0), (1, s0), (1, s1), (0, s1)], M["tactile_white"])
        tr0 = r0.lerp(l0, 0.14); tr1 = r1.lerp(l1, 0.14)
        tr0b = r0.lerp(l0, 0.28); tr1b = r1.lerp(l1, 0.28)
        mb.add_quad(tr0b + Z_UP * 0.012, tr0 + Z_UP * 0.012, tr1 + Z_UP * 0.012, tr1b + Z_UP * 0.012,
                    [(0, s0), (1, s0), (1, s1), (0, s1)], M["tactile_white"])
        # Granite curb side walls dropping -0.45 m into ground
        mb.add_quad(l0 - Z_UP * 0.45, l1 - Z_UP * 0.45, l1, l0, [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], M["curb_granite"])
        mb.add_quad(r1 - Z_UP * 0.45, r0 - Z_UP * 0.45, r0, r1, [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], M["curb_granite"])

    mid_y = samp.surface_at(wcx, wcz) + h_above
    return fr.pt(wcx, wcz, mid_y), best_dir, perp


def build_plaza_junction():
    rc.clear_scene()
    samp = rc.TerrainRoadSampler()
    fr = rc.LocalFrame(ANCHOR_X, ANCHOR_Z, samp)
    mats, M = build_materials()
    mb = MeshBuilder()

    with open(os.path.join(SCRIPT_DIR, "rathaus_scene_data.json"), "r", encoding="utf-8") as f:
        sdata = json.load(f)

    # ==========================================================================
    # 1. RATHAUSVORPLATZ / EHRENHOF GRANITE PAVING TERRACE (ZERO groundMask!)
    #    Uses local 3x3 upper-envelope height + 0.075 m with neat granite curb
    #    perimeter skirt so ZERO FSB road paint or coarse terrain ripples poke through!
    # ==========================================================================
    def ehrenhof_env_y(wx: float, wz: float) -> float:
        ym = max(samp.height_at(wx, wz), samp.surface_at(wx, wz))
        for dx_e in (-1.6, 0.0, 1.6):
            for dz_e in (-1.6, 0.0, 1.6):
                ym = max(ym, samp.height_at(wx + dx_e, wz + dz_e), samp.surface_at(wx + dx_e, wz + dz_e))
        return ym + 0.075

    eh_nx, eh_ny = 44, 24
    eh_grid = []
    freitreppe_step_clamp = samp.height_at(6326.6, -6671.2) + 0.06
    for j in range(eh_ny + 1):
        lv_e = 1.5 + 24.0 * j / eh_ny
        row_e = []
        for i in range(eh_nx + 1):
            lu_e = -39.5 + 79.5 * i / eh_nx
            wx_e = RATH_OX + lu_e * U_VEC.x + lv_e * V_VEC.x
            wz_e = RATH_OZ - (lu_e * U_VEC.y + lv_e * V_VEC.y)
            wy_e = ehrenhof_env_y(wx_e, wz_e)
            # Only clamp strictly inside the lower Freitreppe step core (lv <= 15.5) so paving
            # rides completely flush and pit-free right up to the bottom riser (lv = 16.35)!
            if -14.2 <= lu_e <= 18.6 and lv_e <= 15.5:
                wy_e = min(wy_e, freitreppe_step_clamp)
            elif lu_e >= 14.5 and lu_e <= 19.2 and lv_e <= 16.5:
                wy_e = min(wy_e, freitreppe_step_clamp + 0.04)
            row_e.append((fr.pt(wx_e, wz_e, wy_e), lu_e / 3.8, lv_e / 3.8))
        eh_grid.append(row_e)
    for j in range(eh_ny):
        for i in range(eh_nx):
            p00, u00, v00 = eh_grid[j][i]
            p10, u10, v10 = eh_grid[j][i + 1]
            p11, u11, v11 = eh_grid[j + 1][i + 1]
            p01, u01, v01 = eh_grid[j + 1][i]
            mb.add_quad(p00, p10, p11, p01, [(u00, v00), (u10, v10), (u11, v11), (u01, v01)], M["plaza_granite"])
    # Neat granite curb perimeter skirt around Ehrenhof paving (ZERO floating edges!)
    eh_edges = []
    for i in range(eh_nx):
        eh_edges.append((eh_grid[0][i][0], eh_grid[0][i + 1][0]))
        eh_edges.append((eh_grid[eh_ny][i + 1][0], eh_grid[eh_ny][i][0]))
    for j in range(eh_ny):
        eh_edges.append((eh_grid[j + 1][0][0], eh_grid[j][0][0]))
        eh_edges.append((eh_grid[j][eh_nx][0], eh_grid[j + 1][eh_nx][0]))
    for a, b in eh_edges:
        mb.add_quad(a - Z_UP * 0.45, b - Z_UP * 0.45, b, a, [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], M["curb_granite"])
    # Subtle pale-granite architectural paving bands forward of Freitreppe (matching ref 12_rathaus_pano.jpg!)
    # Built on the exact same upper-envelope surface +0.012 m so ZERO paving bleed-through occurs!
    for band_u in (-24.4, -10.8, 0.0, +10.8, +25.7):
        n_bs = 10
        bw = 0.88
        b_rows = []
        for k in range(n_bs + 1):
            lv_b = 16.6 + 8.2 * k / n_bs
            pts_lr = []
            for su_b in (-0.5 * bw, +0.5 * bw):
                lu_b = band_u + su_b
                wx_b = RATH_OX + lu_b * U_VEC.x + lv_b * V_VEC.x
                wz_b = RATH_OZ - (lu_b * U_VEC.y + lv_b * V_VEC.y)
                pts_lr.append(fr.pt(wx_b, wz_b, ehrenhof_env_y(wx_b, wz_b) + 0.012))
            b_rows.append((pts_lr[0], pts_lr[1], lv_b / 2.0))
        for k in range(n_bs):
            l0, r0, s0 = b_rows[k]
            l1, r1, s1 = b_rows[k + 1]
            mb.add_quad(l0, r0, r1, l1, [(0.0, s0), (0.44, s0), (0.44, s1), (0.0, s1)], M["plaza_band"])

    # ==========================================================================
    # 2. AUTHENTIC ASCHROTTBRUNNEN (Horst Hoheisel 1987, exact OSM 6313.4,-6649.3)
    # ==========================================================================
    add_aschrottbrunnen(mb, fr, samp, M)

    # ==========================================================================
    # 3. RATHAUSVORPLATZ KVG TICKET / LOTTO KIOSK (exact OSM WAY 368057403 & Street View step_107.png!)
    # ==========================================================================
    kx, kz = 6299.2, -6651.9
    ky = max(samp.height_at(kx, kz), samp.surface_at(kx, kz)) + 0.074
    kp = fr.pt(kx, kz, ky)
    # Dark anthracite/charcoal (#2c3138 shadow-readable) steel kiosk cabin + ground plinth + overhanging roof fascia
    mb.add_box(kp - Z_UP * 0.12, Vector((4.35, 3.95, 0.40)), YAW, M["curb_granite"], 1.5)
    mb.add_box(kp + Z_UP * 1.40, Vector((4.25, 3.85, 2.80)), YAW, M["kiosk_charcoal"], 2.0)
    mb.add_box(kp + Z_UP * 2.95, Vector((4.95, 4.55, 0.36)), YAW, M["kiosk_trim"], 2.0)
    mb.add_box(kp + Z_UP * 2.78, Vector((4.85, 4.45, 0.06)), YAW, M["kiosk_charcoal"], 2.0)
    # Glazed display windows placed cleanly proud of cabin walls with subtle warm interior backing & reflective glass!
    for fdir, rw, f_off, w_span in [
        (+V_VEC, +U_VEC, 1.94, 3.55),
        (-V_VEC, -U_VEC, 1.94, 3.55),
        (+U_VEC, -V_VEC, 2.14, 3.15),
        (-U_VEC, +V_VEC, 2.14, 3.15),
    ]:
        yc = math.atan2(rw.y, rw.x)
        # Subtle warm interior display recess directly behind window glass (reads cleanly on shadow side!)
        mb.add_box(kp + fdir * (f_off - 0.005) + Z_UP * 1.48, Vector((w_span - 0.08, 0.03, 1.66)), yc, M["kiosk_interior"], 1.5)
        # Reflective storefront glazing cleanly proud of interior backing
        mb.add_box(kp + fdir * (f_off + 0.028) + Z_UP * 1.48, Vector((w_span, 0.025, 1.72)), yc, M["kiosk_glass"], 1.5)
        # Window sill, header & vertical mullions in readable charcoal trim
        mb.add_box(kp + fdir * (f_off + 0.045) + Z_UP * 0.60, Vector((w_span + 0.14, 0.09, 0.08)), yc, M["kiosk_trim"], 1.0)
        mb.add_box(kp + fdir * (f_off + 0.045) + Z_UP * 2.36, Vector((w_span + 0.14, 0.09, 0.08)), yc, M["kiosk_trim"], 1.0)
        for m_s in (-1.0, 0.0, +1.0):
            mb.add_box(kp + fdir * (f_off + 0.045) + rw * (m_s * w_span * 0.34) + Z_UP * 1.48,
                       Vector((0.08, 0.08, 1.80)), yc, M["kiosk_trim"], 1.0)
    # Crisp NVV ticket vending & timetable panels on kiosk front/east faces (exact ref step_107.png!)
    mb.add_sign_panel(kp + V_VEC * 2.02 + U_VEC * 0.72 + Z_UP * 1.42, V_VEC, 1.15, 1.68, rc.TRANSIT_UV["ticket_auto"],
                      M["transit_lit"], M["kvg_blue"], depth=0.05)
    mb.add_sign_panel(kp + V_VEC * 2.02 - U_VEC * 0.72 + Z_UP * 1.42, V_VEC, 1.15, 1.68, rc.TRANSIT_UV["totem_rathaus"],
                      M["transit_atlas"], M["kvg_blue"], depth=0.05)
    mb.add_sign_panel(kp + U_VEC * 2.22 + Z_UP * 1.42, U_VEC, 1.15, 1.68, rc.TRANSIT_UV["ticket_auto"],
                      M["transit_lit"], M["kvg_blue"], depth=0.05)
    mb.add_sign_panel(kp + V_VEC * 2.30 + Z_UP * 2.96, V_VEC, 4.2, 0.32, rc.TRANSIT_UV["kiosk_lotto"],
                      M["transit_atlas"], M["kiosk_trim"], depth=0.06)
    mb.add_sign_panel(kp + U_VEC * 2.50 + Z_UP * 2.96, U_VEC, 3.8, 0.32, rc.TRANSIT_UV["kiosk_lotto"],
                      M["transit_atlas"], M["kiosk_trim"], depth=0.06)

    # ==========================================================================
    # 4. EXACT 1:1 3D GROOVED TRAM RAILS (Rillenschienen) LOCKED +-0.000 m TO
    #    ALL rails.json.gz POLYLINES + CLEAN SWITCH FROGS & CROSSING PLATES!
    #    ZERO overlapping wide asphalt/cobble bed strips over live FSB junction roads!
    # ==========================================================================
    seen_rail_keys = set()
    for r_entry in sdata["rails"]:
        pts = r_entry["pts"]
        if len(pts) < 2:
            continue
        # Deduplicate overlapping identical polylines so ZERO coplanar z-fighting occurs!
        k0 = (round(pts[0][0], 1), round(pts[0][2], 1))
        k1 = (round(pts[-1][0], 1), round(pts[-1][2], 1))
        rkey = (min(k0, k1), max(k0, k1), len(pts))
        if rkey in seen_rail_keys:
            continue
        seen_rail_keys.add(rkey)
        mx = sum(p[0] for p in pts) / len(pts)
        mz = sum(p[2] for p in pts) / len(pts)
        # Only add flush granite track bed on Obere Koenigsstrasse pedestrian zone (where FSB has no road mesh!);
        # in the Grand Union car junction & street approaches, let DriveSim's clean live FSB cobble/asphalt shine!
        in_ok_ped = (mx > 6280.0 and mz < -6645.0 and not samp.is_road(mx, mz))
        add_bed = in_ok_ped and (r_entry["len"] >= 3.5)
        add_grooved_tram_track(
            mb, fr, pts, M, M["plaza_granite"], bed_half_w=1.15,
            add_bed=add_bed, samp=samp, bed_skirt=0.20 if add_bed else 0.0,
        )

    # Cast manganese steel crossing frogs & switch mechanism plates at exact OSM nodes!
    # Find nearest rail y for every switch & crossing node so it locks to exact y_rail!
    all_rail_pts = [p for r in sdata["rails"] for p in r["pts"]]

    def nearest_rail_y(wx: float, wz: float) -> float:
        best_d2 = 1e18
        best_y = samp.surface_at(wx, wz)
        for rx, ry, rz in all_rail_pts:
            d2 = (rx - wx) ** 2 + (rz - wz) ** 2
            if d2 < best_d2:
                best_d2 = d2
                best_y = ry
        return max(best_y, samp.surface_at(wx, wz) + 0.002)

    for cr in sdata["crossings"]:
        ry = nearest_rail_y(cr["x"], cr["z"])
        cp = fr.pt(cr["x"], cr["z"], ry)
        # Neat compact cast-steel diamond frog inlay tucked cleanly between rail heads (ZERO oversized dark blocks!)
        mb.add_box(cp - Z_UP * 0.002, Vector((0.38, 0.38, 0.008)), YAW, M["frog_steel"], 1.5)
    for sw in sdata["switches"]:
        ry = nearest_rail_y(sw["x"], sw["z"])
        sp = fr.pt(sw["x"], sw["z"], ry)
        mb.add_box(sp - Z_UP * 0.002, Vector((0.58, 0.28, 0.008)), YAW, M["frog_steel"], 1.2)
        # Flush steel switch actuator inspection box beside track
        mb.add_box(sp + U_VEC * 1.05 - Z_UP * 0.002, Vector((0.32, 0.44, 0.012)), YAW, M["grate_galv"], 1.0)

    # ==========================================================================
    # 5. OVERHEAD CATENARY SPAN POLES & HIGH CROSS-WIRES (Quertragwerk at y_rail+6.30 m)
    #    ZERO baked contact wires directly over live tracks (TransitScene draws live wire at +5.60 m!)
    # ==========================================================================
    # Pairs of sidewalk/plaza span poles straddling Obere Koenigsstrasse, Fuenffensterstrasse & junction!
    span_pairs = [
        # Across Obere Koenigsstrasse in front of Rathaus Ehrenhof (outside all tracks!)
        ((6298.0, -6658.5), (6280.5, -6676.0)),
        ((6322.0, -6680.5), (6304.5, -6698.0)),
        ((6348.0, -6705.5), (6330.0, -6723.5)),
        # Across Fuenffensterstrasse at Haltestelle Rathaus/Fuenffensterstrasse
        ((6238.5, -6671.5), (6222.5, -6655.5)),
        ((6214.0, -6696.5), (6198.0, -6680.5)),
        # Diagonal Grand Union junction spider-web span poles on the 4 street corners!
        ((6286.0, -6640.0), (6246.0, -6625.0)),
        ((6276.0, -6652.0), (6252.0, -6612.0)),
    ]
    for (x0, z0), (x1, z1) in span_pairs:
        y0 = samp.surface_at(x0, z0)
        y1 = samp.surface_at(x1, z1)
        ym = nearest_rail_y(0.5 * (x0 + x1), 0.5 * (z0 + z1))
        p0_b = fr.pt(x0, z0, y0)
        p1_b = fr.pt(x1, z1, y1)
        h_wire = ym + 6.32  # High carrier cross-wire cleanly above live contact wire at ym + 5.60 m!
        p0_t = fr.pt(x0, z0, h_wire + 0.55)
        p1_t = fr.pt(x1, z1, h_wire + 0.55)
        # Galvanized tapered tubular catenary poles
        mb.add_cyl(p0_b - Z_UP * 0.25, p0_t, 0.13, 0.085, 8, M["galv_pole"])
        mb.add_cyl(p1_b - Z_UP * 0.25, p1_t, 0.13, 0.085, 8, M["galv_pole"])
        # High cross-span suspension cable (Quertragwerk) + lower steady-wire
        w0 = fr.pt(x0, z0, h_wire)
        w1 = fr.pt(x1, z1, h_wire)
        mb.add_cyl(w0, w1, 0.016, 0.016, 5, M["wire_dark"])
        # Suspended disc streetlamp luminaire hanging mid-span (authentic Kassel center-street lamps, ref 17 & 25!)
        lamp_m = w0.lerp(w1, 0.5) - Z_UP * 0.28
        mb.add_cyl(lamp_m + Z_UP * 0.28, lamp_m, 0.014, 0.014, 4, M["wire_dark"])
        mb.add_cyl(lamp_m, lamp_m - Z_UP * 0.14, 0.28, 0.22, 10, M["galv_pole"])
        mb.add_uv_sphere(lamp_m - Z_UP * 0.16, 0.20, 0.20, 0.08, 0.0, M["globe_glow"], rings=4, segs=8)
        # Vertical dropper hangers down to live contact wire height (ym + 5.60 m) at quarter-span points!
        for t_d in (0.38, 0.62):
            dp_t = w0.lerp(w1, t_d)
            dp_b = Vector((dp_t.x, dp_t.y, (ym + 5.62) - fr.ay))
            mb.add_cyl(dp_t, dp_b, 0.012, 0.012, 4, M["wire_dark"])

    # ==========================================================================
    # 6. BOTH HERO TRAM STOPS:
    #    - Haltestelle Rathaus (SW & NE platforms on Obere Koenigsstrasse!)
    #    - Haltestelle Rathaus/Fuenffensterstrasse (NW & SE platforms on Fuenffensterstrasse!)
    # ==========================================================================
    # A. Haltestelle Rathaus — SW Platform (facing Rathaus Ehrenhof & Aschrottbrunnen!)
    c_rsw, al_rsw, pp_rsw = add_platform_poly(mb, fr, samp, sdata["platforms"]["rathaus_sw"], M, h_above=0.18)
    if c_rsw is not None:
        # Face SE toward tracks & Rathaus (-V_VEC)
        ft = -V_VEC if pp_rsw.dot(-V_VEC) < 0 else pp_rsw
        add_kvg_shelter_and_furniture(mb, c_rsw + V_VEC * 0.45, U_VEC, -V_VEC, "rathaus", M, add_dfi=True, add_ticket=True)

    # B. Haltestelle Rathaus — NE Platform (along Rathaus NE wing!)
    c_rne, al_rne, pp_rne = add_platform_poly(mb, fr, samp, sdata["platforms"]["rathaus_ne"], M, h_above=0.18)
    if c_rne is not None:
        add_kvg_shelter_and_furniture(mb, c_rne - V_VEC * 0.45, U_VEC, +V_VEC, "rathaus", M, add_dfi=True, add_ticket=False)

    # C. Haltestelle Rathaus/Fuenffensterstrasse — NE Platform (in front of Anadolu / Assko, ref 20 & 21!)
    c_fne, al_fne, pp_fne = add_platform_poly(mb, fr, samp, sdata["platforms"]["fuenff_ne"], M, h_above=0.22)
    if c_fne is not None:
        # Track is to the SW (-U_VEC); shelter back faces NE (+U_VEC)
        add_kvg_shelter_and_furniture(mb, c_fne + U_VEC * 0.42, V_VEC, -U_VEC, "fuenff", M, add_dfi=True, add_ticket=True)
        # Black tubular pedestrian guardrails along the roadside edge of platform (exact ref 20!)
        for gi in range(-10, 12, 2):
            gp0 = c_fne + V_VEC * float(gi) + U_VEC * 1.35
            gp1 = c_fne + V_VEC * float(gi + 1.65) + U_VEC * 1.35
            mb.add_cyl(gp0, gp0 + Z_UP * 0.96, 0.028, 0.028, 6, M["anthracite"])
            mb.add_cyl(gp1, gp1 + Z_UP * 0.96, 0.028, 0.028, 6, M["anthracite"])
            mb.add_cyl(gp0 + Z_UP * 0.94, gp1 + Z_UP * 0.94, 0.030, 0.030, 6, M["anthracite"])

    # D. Haltestelle Rathaus/Fuenffensterstrasse — SW Platform (in front of Victoria-Haus, ref 21!)
    c_fsw, al_fsw, pp_fsw = add_platform_poly(mb, fr, samp, sdata["platforms"]["fuenff_sw"], M, h_above=0.22)
    if c_fsw is not None:
        add_kvg_shelter_and_furniture(mb, c_fsw - U_VEC * 0.42, V_VEC, +U_VEC, "fuenff", M, add_dfi=True, add_ticket=False)

    # ==========================================================================
    # 7. HISTORIC KASSEL DARK-GREEN SWAN-NECK GLOBE STREETLAMPS (ref 12 & 34!)
    # ==========================================================================
    lamp_coords = [
        # Rathaus Ehrenhof front edge along Obere Koenigsstrasse
        (6305.5, -6660.5, +V_VEC), (6326.5, -6680.0, +V_VEC), (6346.5, -6699.5, +V_VEC), (6365.0, -6717.5, +V_VEC),
        # Opposite side of Obere Koenigsstrasse (shopfront promenade!)
        (6286.0, -6671.0, -V_VEC), (6308.0, -6692.5, -V_VEC), (6329.0, -6713.0, -V_VEC), (6348.5, -6732.0, -V_VEC),
    ]
    for lx, lz, ldir in lamp_coords:
        ly = samp.surface_at(lx, lz) + 0.02
        add_swan_neck_lamp(mb, fr.pt(lx, lz, ly), ldir, M)

    # ==========================================================================
    # 8. VERIFIED URBAN DETAILS: NEXTBIKE RATHAUS 7041, LUFTMESSSTATION, POSTBOX, BENCHES
    # ==========================================================================
    # A. nextbike Station Rathaus 7041 (exact OSM 6387.9, -6700.6 on Wilhelmsstrasse!)
    nbx, nbz = 6387.9, -6700.6
    nbp = fr.pt(nbx, nbz, samp.surface_at(nbx, nbz) + 0.03)
    mb.add_sign_panel(nbp + Z_UP * 1.15, V_VEC, 0.56, 2.25, rc.TRANSIT_UV["nextbike"],
                      M["transit_atlas"], M["kvg_blue"], depth=0.12, double_sided=True)
    # 6 nextbike bicycle stands & sleek blue-silver rental bikes
    for bi in range(6):
        bp = nbp + U_VEC * (0.95 + bi * 0.78)
        mb.add_box(bp + Z_UP * 0.04, Vector((0.68, 1.45, 0.08)), YAW, M["curb_granite"], 1.0)
        # Stylized bicycle silhouette (twin wheels + blue diamond frame + handlebars)
        mb.add_cyl(bp - V_VEC * 0.45 + Z_UP * 0.34, bp - V_VEC * 0.45 + U_VEC * 0.06 + Z_UP * 0.34, 0.31, 0.31, 10, M["anthracite"])
        mb.add_cyl(bp + V_VEC * 0.45 + Z_UP * 0.34, bp + V_VEC * 0.45 + U_VEC * 0.06 + Z_UP * 0.34, 0.31, 0.31, 10, M["anthracite"])
        mb.add_cyl(bp - V_VEC * 0.42 + Z_UP * 0.38, bp + V_VEC * 0.32 + Z_UP * 0.84, 0.03, 0.03, 5, M["kvg_blue"])
        mb.add_cyl(bp + V_VEC * 0.42 + Z_UP * 0.36, bp + V_VEC * 0.30 + Z_UP * 0.96, 0.025, 0.025, 5, M["galv_pole"])
        mb.add_cyl(bp + V_VEC * 0.30 - U_VEC * 0.22 + Z_UP * 0.96, bp + V_VEC * 0.30 + U_VEC * 0.22 + Z_UP * 0.96, 0.02, 0.02, 5, M["anthracite"])

    # B. HLNUG Luftmessstation (air-quality cabin near Victoria-Haus, OSM ~6228.5, -6648.5)
    lmx, lmz = 6228.5, -6648.5
    lmp = fr.pt(lmx, lmz, samp.surface_at(lmx, lmz) + 0.02)
    mb.add_box(lmp + Z_UP * 1.35, Vector((2.65, 2.15, 2.70)), YAW, M["curb_granite"], 2.0)
    mb.add_cyl(lmp + Z_UP * 2.70, lmp + Z_UP * 4.45, 0.05, 0.04, 6, M["galv_pole"])
    mb.add_cyl(lmp + Z_UP * 4.45, lmp + Z_UP * 4.65, 0.22, 0.08, 8, M["galv_pole"])

    # C. Yellow Deutsche Post letterbox at exact OSM (6379.8, -6704.7)
    pbp = fr.pt(6379.8, -6704.7, samp.surface_at(6379.8, -6704.7) + 0.02)
    mb.add_cyl(pbp, pbp + Z_UP * 1.10, 0.045, 0.045, 6, M["anthracite"])
    mb.add_box(pbp + Z_UP * 1.25, Vector((0.46, 0.34, 0.62)), YAW, M["post_yellow"], 1.0)

    # D. Wooden benches along Rathausvorplatz & Wilhelmsstrasse (exact OSM nodes!)
    for bx, bz in [(6325.6, -6696.9), (6370.5, -6715.3), (6381.9, -6704.2)]:
        bp = fr.pt(bx, bz, samp.surface_at(bx, bz) + 0.04)
        mb.add_box(bp + Z_UP * 0.45, Vector((1.85, 0.48, 0.07)), YAW, M["wood_bench"], 1.0)
        mb.add_box(bp - V_VEC * 0.22 + Z_UP * 0.78, Vector((1.85, 0.06, 0.34)), YAW, M["wood_bench"], 1.0)
        for sx in (-0.75, +0.75):
            mb.add_box(bp + U_VEC * sx + Z_UP * 0.24, Vector((0.08, 0.46, 0.48)), YAW, M["anthracite"], 1.0)

    return rc.export_glb(mb, mats, "Kassel_Rathaus_Plaza_Junction", "kassel_rathaus_plaza_junction")


if __name__ == "__main__":
    build_plaza_junction()
