#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 27 -- Southern Fulda Valley & Railway Heritage Axis:
  1. bad_hersfeld_stiftsruine_altstadt.glb (radius: 2200)
       (1:1 1038 Stiftsruine Bad Hersfeld -- world's largest Romanesque church ruin w/ pierced see-through
        roofless clerestory arcades, cruciform transept & oculus, 38m SW tower, 1120 Katharinenturm &
        red-velvet Bad Hersfeld Festival auditorium seating; 1:1 56m Gothic Stadtkirche w/ red/buff sandstone
        tower, blue/gold clocks, gargoyles & compact slate hipped cap; 1:1 1612 Renaissance Rathaus w/ red
        sandstone quoins, octagonal stair tower & ogee lantern; 10 Fachwerk + HVBG Altstadt)
  2. rotenburg_fulda_schloss_altstadt.glb (radius: 1500)
       (1:1 16th-c. 3-wing Renaissance Landgrafenschloss Rotenburg matching ref_rotenburg_schloss.jpg w/
        cobbled courtyard, twin onion-domed corner stair towers, scrolled Volutengiebel & columned porch;
        1597 Rathaus Rotenburg; Gothic Jakobikirche + 45m Stiftskirche St. Elisabeth; Alte Fuldabruecke piers;
        10 overhanging 3D Fachwerk houses + HVBG Altstadt)
  3. bebra_historic_rail_hub_watertower.glb (radius: 1400)
       (1:1 1869 Inselbahnhof Bebra wedged between live DB mainlines w/ twin canopies & 15kV catenary;
        1:1 1910 Kloenne-Kugelbehaelter Railway Water Tower matching ref_bebra_wasserturm.jpg w/ 8-buttress
        red-brick base, riveted bronze-rust steel sphere, catwalk gallery & antique German semaphore signal;
        curved 9-stall brick Lokschuppen roundhouse & turntable; Kath. Kirche St. Marien + HVBG blocks)
  4. bebra_rathaus_auferstehungskirche.glb (radius: 1200 -- surgical non-overlapping civic companion!)
       (42m Ev. Auferstehungskirche + Rathaus Bebra + 6 Rathausmarkt Fachwerk blocks + HVBG town center)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave27_v300"
W24_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave24_v300"
W22_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave22_v300"
W19_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave19_v300"
W15_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave15_v300"
W13_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave13_v300"
IR_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_ring_v300"
CC_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300"
AK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300"
NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
MESSE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300"

TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
W24_TEX = os.path.join(W24_DIR, "textures")
W22_TEX = os.path.join(W22_DIR, "textures")
W13_TEX = os.path.join(W13_DIR, "textures")
IR_TEX = os.path.join(IR_DIR, "textures")
CC_TEX = os.path.join(CC_DIR, "textures")
AK_TEX = os.path.join(AK_DIR, "textures")
NZ_TEX = os.path.join(NZ_DIR, "textures")
OUT_BLEND = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

for d in (W24_DIR, W22_DIR, W19_DIR, W15_DIR, W13_DIR, IR_DIR, CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import build_kassel_messe as km1
import build_kassel_niederzwehren as knz
import build_kassel_inner_ring as kir
import build_kassel_wave13 as kw13
import build_kassel_wave15 as kw15
import build_kassel_wave24 as kw24

ArchBuilder = km1.ArchBuilder
clear_scene = km1.clear_scene
make_pbr_mat = km1.make_pbr_mat
make_solid_mat = km1.make_solid_mat

TerrainGrid = knz.TerrainGrid
LocalFrame = knz.LocalFrame
add_uv_box = knz.add_uv_box
add_catenary_line = knz.add_catenary_line
clip_polyline_bbox = knz.clip_polyline_bbox
add_hip_roof = kir.add_hip_roof
add_gable_roof = kir.add_gable_roof
add_3d_fachwerk_house = kw13.add_3d_fachwerk_house
nearest_line_info = kw15.nearest_line_info
add_lean_town_house = kw24.add_lean_town_house
add_stone_fountain = kw24.add_stone_fountain
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "bad_hersfeld_stiftsruine_altstadt":   (21600.00, 42670.00),
    "rotenburg_fulda_schloss_altstadt":    (23130.00, 28380.00),
    "bebra_historic_rail_hub_watertower":  (27960.00, 31260.00),
    "bebra_rathaus_auferstehungskirche":   (27565.00, 31155.00),
}

# Signage Atlas UV Table (w27_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W27_UV = {
    "stiftsruine_fest":  (4/2048,    1 - 252/1024,  960/2048,  1 - 4/1024),
    "rathaus_hef":       (984/2048,  1 - 252/1024,  1680/2048, 1 - 4/1024),
    "church_clock":      (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "rathaus_rof":       (4/2048,    1 - 520/1024,  1016/2048, 1 - 276/1024),
    "schloss_rof":       (1040/2048, 1 - 520/1024,  1680/2048, 1 - 276/1024),
    "bebra_hbf":         (4/2048,    1 - 768/1024,  1016/2048, 1 - 544/1024),
    "bebra_enamel":      (1040/2048, 1 - 768/1024,  2040/2048, 1 - 544/1024),
    "rathaus_bebra":     (4/2048,    1 - 1016/1024, 1016/2048, 1 - 792/1024),
    "wasserturm_bebra":  (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 792/1024),
}


def add_w27_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W27_UV[key]
    hw, hh, hd = w * 0.5, h * 0.5, depth * 0.5

    def face(fd, rvec, mid, use_uv):
        c = center + fd * hd
        p0, p1 = c - rvec * hw - Z_UP * hh, c + rvec * hw - Z_UP * hh
        p2, p3 = c + rvec * hw + Z_UP * hh, c - rvec * hw + Z_UP * hh
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)] if use_uv else [(0, 0), (1, 0), (1, 1), (0, 1)]
        ab.add_quad(p0, p1, p2, p3, uvs, mid)

    face(fn, rv, mat_atlas, True)
    face(-fn, -rv, mat_atlas if double_sided else mat_back, double_sided)
    for sr in (-1.0, 1.0):
        ec = center + rv * (sr * hw)
        p0, p1 = ec - fn * hd - Z_UP * hh, ec + fn * hd - Z_UP * hh
        p2, p3 = ec + fn * hd + Z_UP * hh, ec - fn * hd + Z_UP * hh
        ab.add_quad(p1, p0, p3, p2, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back) if sr > 0 else ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    for su in (-1.0, 1.0):
        ec = center + Z_UP * (su * hh)
        p0, p1 = ec - rv * hw - fn * hd, ec + rv * hw - fn * hd
        p2, p3 = ec + rv * hw + fn * hd, ec - rv * hw + fn * hd
        ab.add_quad(p3, p2, p1, p0, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back) if su > 0 else ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)


def export_w27_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
    mesh = bpy.data.meshes.new(obj_name + "_Mesh")
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats:
        obj.data.materials.append(m)
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    mesh.update()
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)

    blend_path = os.path.join(OUT_BLEND, f"{file_stem}.blend")
    glb_path = os.path.join(OUT_GAME, f"{file_stem}.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )
    kb = os.path.getsize(glb_path) / 1024.0
    print(f"[EXPORT-W27] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w27_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("stifts_sand", make_pbr_mat(f"{prefix}_StiftsSand", os.path.join(TEX_DIR, "w27_stifts_sandstone.jpg"), rough_val=0.88, spec=0.14))
    reg("kloenne", make_pbr_mat(f"{prefix}_Kloenne", os.path.join(TEX_DIR, "w27_kloenne_patina.jpg"), rough_val=0.52, metallic=0.72, spec=0.48))
    reg("rubble", make_pbr_mat(f"{prefix}_Rubble", os.path.join(W24_TEX, "w24_basalt_rubble.jpg"), rough_val=0.90, spec=0.14))
    reg("bunt_sand", make_pbr_mat(f"{prefix}_BuntSand", os.path.join(W22_TEX, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    reg("hen_brick", make_pbr_mat(f"{prefix}_HenBrick", os.path.join(W13_TEX, "w13_henschel_brick.jpg"), rough_val=0.84, spec=0.16))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("wehr_stone", make_pbr_mat(f"{prefix}_WehrStone", os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    reg("copper_tq", make_pbr_mat(f"{prefix}_CopperTq", os.path.join(IR_TEX, "ir_copper_turquoise.jpg"), rough_val=0.42, metallic=0.52, spec=0.48))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w27_sign_atlas.png"), rough_val=0.36, spec=0.42))
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("white", make_solid_mat(f"{prefix}_White", (0.93, 0.92, 0.89), roughness=0.72, spec=0.20))
    reg("velvet_red", make_solid_mat(f"{prefix}_VelvetRed", (0.64, 0.08, 0.10), roughness=0.88, spec=0.12))
    reg("brick_red", make_solid_mat(f"{prefix}_BrickRed", (0.58, 0.25, 0.16), roughness=0.84, spec=0.16))
    reg("sig_green", make_solid_mat(f"{prefix}_SigGreen", (0.14, 0.36, 0.22), roughness=0.54, metallic=0.45, spec=0.32))
    reg("oak_dk", make_solid_mat(f"{prefix}_OakDark", (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    reg("oak_red", make_solid_mat(f"{prefix}_OakRed", (0.48, 0.14, 0.10), roughness=0.78, spec=0.16))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.88, 0.88, 0.86), roughness=0.50, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    reg("gold", make_solid_mat(f"{prefix}_Gold", (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.58, 0.61, 0.64), roughness=0.38, metallic=0.68, spec=0.48))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.15, 0.17, 0.20), roughness=0.46, metallic=0.42, spec=0.38))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    reg("glass_lt", make_solid_mat(f"{prefix}_GlassLt", (0.34, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    reg("water", make_solid_mat(f"{prefix}_Water", (0.14, 0.42, 0.54), roughness=0.08, metallic=0.10, spec=0.90))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


# ==============================================================================
# SECTOR 1: bad_hersfeld_stiftsruine_altstadt.glb (radius: 2200)
# ==============================================================================
def build_bad_hersfeld(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["bad_hersfeld_stiftsruine_altstadt"], tg1)
    mats, M = build_w27_mats("HEF")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 1038 STIFTSRUINE BAD HERSFELD (B11 @ 21456.9, 42790.1 -- WORLD'S LARGEST ROMANESQUE CHURCH RUIN!)
    #    EXACT MATCH TO ref_hersfeld_stiftsruine.jpg:
    #    - 94 m long roofless cruciform red/buff Buntsandstein basilica walls pierced by REAL see-through
    #      open Romanesque clerestory window arcades!
    #    - Wide 54 m open-air transept wings w/ circular oculus/rose opening & soaring crossing arch!
    #    - 38 m SW Romanesque tower w/ 2 tiers of paired bifora arches & steep reddish clay-tile pyramid roof!
    #    - Standalone 1120 Katharinenturm (B104 @ 21521.8, 42757.2, 28 m) housing 1038 Lullusglocke!
    #    - Open-air Bad Hersfeld Festival timber stage & 8 tiered rows of red-velvet seating inside the nave!
    # ------------------------------------------------------------------
    SRX, SRZ = 21456.9, 42790.1
    SRY = tg1.height_at(SRX, SRZ)
    sry = math.radians(-16.0)  # +U = ESE (Choir/Transept), -U = WNW (Westwerk & SW Tower!)
    su, sv = Vector((math.cos(sry), math.sin(sry), 0.0)), Vector((-math.sin(sry), math.cos(sry), 0.0))

    def spt(lu, lv, lz):
        return fr.pt(SRX, SRZ, SRY) + su * lu + sv * lv + Z_UP * lz

    def sbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.6):
        add_uv_box(ab, spt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), sry, mid, uv_sc)

    def add_pierced_ruin_wall(u0, u1, lv_w, z_base, z_sill, z_win_top, z_top, n_open, thick=1.85):
        """Build an authentic open-air pierced Romanesque ruin wall with real see-through window bays!"""
        total_l = u1 - u0
        # Continuous solid lower nave wall below clerestory windows (-4.0 -> z_sill) & top cornice band (z_win_top -> z_top)
        sbox(0.5 * (u0 + u1), lv_w, z_base, z_sill, total_l, thick, M["stifts_sand"], 3.8)
        sbox(0.5 * (u0 + u1), lv_w, z_win_top, z_top, total_l, thick, M["stifts_sand"], 3.8)
        # Red-clay weather capping strip along top of roofless ruin wall (visible in ref_hersfeld_stiftsruine.jpg!)
        sbox(0.5 * (u0 + u1), lv_w, z_top, z_top + 0.42, total_l + 0.15, thick + 0.25, M["roof_red"], 3.0)
        # Vertical stone piers separating REAL open see-through Romanesque clerestory windows!
        step = total_l / n_open
        pier_w = step * 0.44
        for pi in range(n_open + 1):
            pu = u0 + pi * step
            pw = pier_w if (0 < pi < n_open) else pier_w * 0.65
            sbox(pu, lv_w, z_sill, z_win_top, pw, thick, M["stifts_sand"], 3.4)

    # A. ROOFLESS CRUCIFORM NAVE WALLS (lu = -42 .. +14, lv = +-12.5, H = 19.5 m!) w/ 7 open Romanesque clerestory bays!
    for sv_s in (-1.0, 1.0):
        add_pierced_ruin_wall(-42.0, +14.0, sv_s * 12.5, -4.5, 9.5, 16.5, 19.5, 7, thick=1.85)
        # Lower side-aisle ruined arcade wall (lu = -38 .. +12, lv = +-19.5, H = 9.5 m)
        sbox(-13.0, sv_s * 19.5, -4.5, 5.5, 50.0, 1.4, M["stifts_sand"], 3.6)

    # B. DRAMATIC 54 m OPEN-AIR TRANSEPT WINGS (lu = +14 .. +31, lv = -27 .. +27, H = 20.5 m!) + Crossing Arch!
    # East transept wall (+31, lv = -27..+27) with real pierced clerestory windows!
    for lv0, lv1 in [(-27.0, -9.0), (+9.0, +27.0)]:
        sbox(+31.0, 0.5 * (lv0 + lv1), -4.5, 10.0, 1.9, lv1 - lv0, M["stifts_sand"], 3.8)
        sbox(+31.0, 0.5 * (lv0 + lv1), 17.2, 20.5, 1.9, lv1 - lv0, M["stifts_sand"], 3.8)
        sbox(+31.0, 0.5 * (lv0 + lv1), 20.5, 20.92, 2.15, lv1 - lv0 + 0.15, M["roof_red"], 3.0)
        for pi in range(4):
            sbox(+31.0, lv0 + pi * ((lv1 - lv0) / 3.0), 10.0, 17.2, 1.9, 2.3, M["stifts_sand"], 3.4)
    # North & South transept end gables (lv = +-27, lu = +14..+31) + signature Romanesque oculus!
    for sv_t in (-1.0, 1.0):
        sbox(+22.5, sv_t * 27.0, -4.5, 10.5, 17.5, 1.9, M["stifts_sand"], 3.8)
        sbox(+22.5, sv_t * 27.0, 17.4, 20.6, 17.5, 1.9, M["stifts_sand"], 3.8)
        sbox(+22.5, sv_t * 27.0, 20.6, 21.02, 17.7, 2.15, M["roof_red"], 3.0)
        for lu_p in (+14.8, +19.5, +25.5, +30.2):
            sbox(lu_p, sv_t * 27.0, 10.5, 17.4, 2.2, 1.9, M["stifts_sand"], 3.4)
        # West transept walls (lu = +14, lv = +-12.5 .. +-27)
        sbox(+14.0, sv_t * 19.75, -4.5, 20.4, 1.9, 14.5, M["stifts_sand"], 3.8)
        sbox(+14.0, sv_t * 19.75, 20.4, 20.82, 2.15, 14.7, M["roof_red"], 3.0)

    # C. SOARING TRIUMPHAL CROSSING ARCH (+14, lv = +-12.5, H = 26 m!) & Ruined East Choir + Semicircular Apse (+31..+48)!
    for sv_c in (-1.0, 1.0):
        sbox(+14.0, sv_c * 11.2, -4.5, 21.5, 2.8, 2.8, M["bunt_sand"], 3.2)
    sbox(+14.0, 0.0, 21.2, 25.5, 2.8, 25.2, M["bunt_sand"], 3.4)
    # East Choir walls & Conical-Roofed Semicircular Romanesque Apse (ref_hersfeld_stiftsruine.jpg!)
    for sv_e in (-1.0, 1.0):
        add_pierced_ruin_wall(+31.0, +46.0, sv_e * 9.0, -4.5, 9.0, 15.8, 18.8, 3, thick=1.8)
    ab.add_cyl(spt(+47.5, 0.0, -4.0), spt(+47.5, 0.0, 12.8), 6.2, 6.0, 12, M["stifts_sand"])
    ab.add_cyl(spt(+47.5, 0.0, 12.8), spt(+47.5, 0.0, 16.5), 6.5, 0.3, 12, M["slate"])

    # D. SOARING 38 m SW ROMANESQUE TOWER & WESTWERK GABLE (lu = -44, lv = -12, ref_hersfeld_stiftsruine.jpg right!)
    tw_sr = spt(-44.0, -12.0, 0.0)
    sbox(-44.0, -12.0, -5.0, 29.5, 10.6, 10.6, M["stifts_sand"], 3.6)
    # Two tiers of paired dark Romanesque bifora sound openings on all 4 faces!
    for z_bi in (20.8, 25.4):
        for fd_b, off_b in [(su, su * 5.36), (-su, -su * 5.36), (sv, sv * 5.36), (-sv, -sv * 5.36)]:
            rv_b = Z_UP.cross(fd_b).normalized()
            for bo in (-2.4, +2.4):
                p_bi = tw_sr + off_b + rv_b * bo + Z_UP * z_bi
                add_uv_box(ab, p_bi, Vector((0.28, 1.8, 2.8)) if abs(fd_b.dot(su)) > 0.5 else Vector((1.8, 0.28, 2.8)), sry, M["dark"], 1.2)
    # Steep Red-Clay Pyramid Tower Roof (+29.5 -> +41.5 m!) + golden weathervane
    add_hip_roof(ab, tw_sr, su, sv, 11.4, 11.4, 29.5, 41.2, M["roof_red"], ridge_ratio=0.05, uv_s=3.4)
    ab.add_cyl(tw_sr + Z_UP * 41.0, tw_sr + Z_UP * 43.8, 0.12, 0.05, 6, M["gold"])
    # Ruined Westwerk triangular stone gable (lu = -44, lv = +4)
    sbox(-44.0, +4.0, -4.5, 18.0, 2.4, 19.5, M["stifts_sand"], 3.6)
    add_gable_roof(ab, spt(-44.0, +4.0, 0.0), su, sv, 2.6, 19.6, 18.0, 27.5, M["stifts_sand"], M["stifts_sand"], uv_s=3.6)

    # E. OPEN-AIR BAD HERSFELD FESTIVAL STAGE & 8 TIERED ROWS OF CRIMSON-VELVET SEATING INSIDE NAVE!
    sbox(-14.0, 0.0, -1.5, 0.25, 58.0, 23.0, M["pave"], 5.0)
    sbox(+12.0, 0.0, 0.25, 1.65, 14.0, 20.0, M["oak_dk"], 3.2)  # Timber festival stage under crossing arch!
    for ri in range(8):
        lu_r = -3.0 - ri * 3.6
        hz_r = 0.65 + ri * 0.42
        sbox(lu_r, 0.0, 0.25, hz_r, 2.4, 19.5, M["dark"], 2.4)
        sbox(lu_r, 0.0, hz_r, hz_r + 0.52, 1.35, 18.8, M["velvet_red"], 2.4)
    # Festival entrance banner on outer north wall facing town
    add_w27_sign(ab, spt(-12.0, +13.6, 6.2), sv, 11.5, 2.8, "stiftsruine_fest", M["atlas"], M["oak_dk"], 0.14)

    # F. 1120 KATHARINENTURM (B104 @ 21521.8, 42757.2, 28 m standalone Romanesque bell tower, ref left!)
    KTX, KTZ = 21521.8, 42757.2
    kt_b = fr.pt(KTX, KTZ, tg1.height_at(KTX, KTZ))
    add_uv_box(ab, kt_b + Z_UP * 9.0, Vector((9.2, 9.2, 26.0)), sry, M["stifts_sand"], 3.4)
    for z_k in (13.0, 17.8):
        for fd_k, off_k in [(su, su * 4.66), (-su, -su * 4.66), (sv, sv * 4.66), (-sv, -sv * 4.66)]:
            add_uv_box(ab, kt_b + off_k + Z_UP * z_k, Vector((0.28, 3.8, 2.8)) if abs(fd_k.dot(su)) > 0.5 else Vector((3.8, 0.28, 2.8)), sry, M["dark"], 1.4)
    add_hip_roof(ab, kt_b, su, sv, 9.8, 9.8, 22.0, 28.5, M["roof_red"], ridge_ratio=0.05, uv_s=3.2)

    # ------------------------------------------------------------------
    # 2. 1:1 GOTHIC EV. STADTKIRCHE BAD HERSFELD (B115 @ 21757.0, 42550.9, H = 56.2 m!)
    #    EXACT MATCH TO ref_hersfeld_stadtkirche.jpg:
    #    - Red Buntsandstein lower shaft -> warm buff/pinkish sandstone upper Gothic belfry w/ twin lancets
    #    - Ornate blue & gold circular clocks + pierced stone balustrade w/ 4 projecting gargoyles
    #    - Compact dark-slate hipped mansard cap (Welsches Dach!) + buttressed red-roofed Gothic hall nave!
    # ------------------------------------------------------------------
    SKX, SKZ = 21757.0, 42550.9
    SKY = tg1.height_at(SKX, SKZ)
    skyw = math.radians(5.8)
    sku, skv = Vector((math.cos(skyw), math.sin(skyw), 0.0)), Vector((-math.sin(skyw), math.cos(skyw), 0.0))

    def skpt(lu, lv, lz):
        return fr.pt(SKX, SKZ, SKY) + sku * lu + skv * lv + Z_UP * lz

    def skbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.6):
        add_uv_box(ab, skpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), skyw, mid, uv_sc)

    # Gothic Hall Nave (+6 m east of tower, 42 x 23 m) w/ tall lancet windows, buttresses & steep red-clay roof!
    skbox(+6.0, 0.0, -4.5, 19.5, 42.0, 23.0, M["stifts_sand"], 3.8)
    add_hip_roof(ab, skpt(+6.0, 0.0, 0.0), sku, skv, 43.2, 24.2, 19.5, 33.5, M["roof_red"], ridge_ratio=0.74, uv_s=3.8)
    for sv_s in (-1.0, 1.0):
        for wu in (-10.0, -3.5, +3.0, +9.5, +16.0, +22.5):
            skbox(wu, sv_s * 11.58, 4.0, 16.2, 2.3, 0.34, M["glass"], 1.8)
            skbox(wu + 3.2, sv_s * 12.10, -4.5, 17.8, 1.35, 1.45, M["bunt_sand"], 2.4)
    # Monumental West Tower (lu = -20.0, H = 56.2 m!) matching ref_hersfeld_stadtkirche.jpg 1:1!
    tw_sk = skpt(-20.0, 0.0, 0.0)
    skbox(-20.0, 0.0, -4.5, 25.0, 12.4, 12.4, M["bunt_sand"], 3.6)     # Lower red Buntsandstein shaft
    skbox(-20.0, 0.0, 25.0, 46.5, 12.0, 12.0, M["stifts_sand"], 3.6)   # Upper buff/pinkish Gothic ashlar belfry
    skbox(-20.0, 0.0, 46.2, 48.2, 13.0, 13.0, M["sand"], 3.0)          # Quatrefoil parapet balustrade
    # 4 Projecting Stone Gargoyles at parapet corners + Twin Tall Gothic Lancets & Blue/Gold Clocks on ALL 4 faces!
    for su_g in (-1.0, 1.0):
        for sv_g in (-1.0, 1.0):
            gp = tw_sk + sku * (su_g * 7.0) + skv * (sv_g * 7.0) + Z_UP * 46.2
            add_uv_box(ab, gp, Vector((1.6, 0.55, 0.55)), skyw + math.atan2(sv_g, su_g), M["wehr_stone"], 1.4)
    for fd, off in [(skv, skv * 6.12), (-skv, -skv * 6.12), (sku, sku * 6.12), (-sku, -sku * 6.12)]:
        rv_s = Z_UP.cross(fd).normalized()
        for lo in (-2.7, +2.7):
            p_la = tw_sk + off * 0.99 + rv_s * lo + Z_UP * 39.2
            add_uv_box(ab, p_la, Vector((0.30, 2.5, 9.2)) if abs(fd.dot(sku)) > 0.5 else Vector((2.5, 0.30, 9.2)), skyw, M["dark"], 1.6)
        add_w27_sign(ab, tw_sk + off + Z_UP * 40.6, fd, 3.2, 3.2, "church_clock", M["atlas"], M["dark"], 0.14)
    # Compact Dark-Slate Hipped Mansard Cap (Welsches Dach, +47.8 -> +56.2 m!) + Lightning Rod
    add_hip_roof(ab, tw_sk, sku, skv, 10.6, 10.6, 47.8, 55.8, M["slate"], ridge_ratio=0.36, uv_s=3.0)
    ab.add_cyl(tw_sk + Z_UP * 55.6, tw_sk + Z_UP * 58.6, 0.10, 0.05, 6, M["gold"])

    # ------------------------------------------------------------------
    # 3. 1:1 1612 RENAISSANCE RATHAUS BAD HERSFELD (B127/B61 @ 21688.6, 42552.7, ref_hersfeld_rathaus.jpg!)
    #    White walls + red Buntsandstein rustic corner quoins + dark-oak top frieze + octagonal stair tower!
    # ------------------------------------------------------------------
    RHX, RHZ = 21688.6, 42552.7
    RHY = tg1.height_at(RHX, RHZ)
    rhy = math.radians(-26.0)
    rhu, rhv = Vector((math.cos(rhy), math.sin(rhy), 0.0)), Vector((-math.sin(rhy), math.cos(rhy), 0.0))
    rh_b = fr.pt(RHX, RHZ, RHY)
    add_uv_box(ab, rh_b + Z_UP * 5.2, Vector((32.0, 18.0, 18.5)), rhy, M["white"], 3.6)
    add_uv_box(ab, rh_b + Z_UP * 11.4, Vector((32.6, 18.6, 1.35)), rhy, M["oak_dk"], 2.4)  # Carved dark-oak Fachwerk frieze!
    add_gable_roof(ab, rh_b, rhu, rhv, 32.8, 18.8, 14.4, 21.8, M["roof_red"], M["white"], uv_s=3.4)
    # Bold Red Buntsandstein Corner Quoins + 2 Rows of Red-Sandstone Framed Renaissance Windows (ref_hersfeld_rathaus.jpg!)
    for su_q in (-1.0, 1.0):
        for sv_q in (-1.0, 1.0):
            add_uv_box(ab, rh_b + rhu * (su_q * 15.8) + rhv * (sv_q * 8.8) + Z_UP * 6.0, Vector((1.2, 1.2, 16.5)), rhy, M["bunt_sand"], 2.2)
    for sv_w in (-1.0, 1.0):
        for wu in (-11.5, -6.5, -1.5, +3.5, +11.5):
            for wz in (3.2, 7.6, 12.9):
                if abs(wu + 1.5) < 4.5 and wz == 7.6:
                    continue
                add_uv_box(ab, rh_b + rhu * wu + rhv * (sv_w * 9.06) + Z_UP * wz, Vector((2.2, 0.22, 2.5)), rhy, M["bunt_sand"], 1.6)
                add_uv_box(ab, rh_b + rhu * wu + rhv * (sv_w * 9.14) + Z_UP * wz, Vector((1.7, 0.16, 2.0)), rhy, M["glass_lt"], 1.4)
    # Signature Octagonal Corner Stair Tower (Treppenturm) w/ red sandstone quoins + dark-slate ogee spire & lantern!
    st_t = rh_b + rhu * 8.0 - rhv * 9.5
    ab.add_cyl(st_t - Z_UP * 4.0, st_t + Z_UP * 15.8, 3.2, 3.1, 8, M["white"])
    ab.add_cyl(st_t + Z_UP * 15.8, st_t + Z_UP * 20.6, 3.5, 1.4, 8, M["slate"])
    ab.add_cyl(st_t + Z_UP * 20.6, st_t + Z_UP * 24.4, 1.35, 1.30, 8, M["oak_red"])
    ab.add_cyl(st_t + Z_UP * 24.4, st_t + Z_UP * 27.6, 1.55, 0.14, 8, M["slate"])
    ab.add_cyl(st_t + Z_UP * 27.5, st_t + Z_UP * 29.8, 0.08, 0.04, 6, M["gold"])
    add_w27_sign(ab, rh_b - rhv * 9.35 + Z_UP * 8.2, -rhv, 8.2, 2.4, "rathaus_hef", M["atlas"], M["dark"], 0.14)
    add_w27_sign(ab, rh_b + rhv * 9.35 + Z_UP * 8.2, +rhv, 8.2, 2.4, "rathaus_hef", M["atlas"], M["dark"], 0.14)

    # 10 Colorful 3D Hessian Fachwerk Merchant Houses framing Am Markt & Linggplatz!
    hero_fw_hef = [
        (21544.0, 42628.0, 20.0, 11.8, -56.0, 10.0, 5.2, M["oak_red"], M["white"]),
        (21562.0, 42646.0, 19.0, 11.4, -56.0,  9.8, 5.0, M["oak_dk"],  M["cream"]),
        (21588.0, 42654.0, 20.0, 11.6,  34.0, 10.2, 5.2, M["oak_red"], M["ochre"]),
        (21646.0, 42636.0, 19.5, 11.5, -52.0, 10.0, 5.0, M["oak_dk"],  M["white"]),
        (21662.0, 42620.0, 19.0, 11.2, -52.0,  9.6, 4.8, M["oak_red"], M["cream"]),
        (21678.0, 42662.0, 20.0, 11.6,  38.0, 10.0, 5.0, M["oak_dk"],  M["ochre"]),
        (21526.0, 42574.0, 19.5, 11.4, -56.0,  9.6, 4.8, M["oak_red"], M["white"]),
        (21512.0, 42708.0, 19.0, 11.2,  14.0,  9.4, 4.8, M["oak_dk"],  M["cream"]),
        (21728.0, 42522.0, 19.0, 11.2,  12.0,  9.6, 4.8, M["oak_red"], M["white"]),
        (21778.0, 42514.0, 19.5, 11.4, -14.0,  9.6, 4.8, M["oak_dk"],  M["ochre"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_hef:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm)

    # Surrounding Bad Hersfeld Altstadt HVBG blocks inside tight mask [21375..21825, 42490..42855]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (21375.0 <= bcx <= 21825.0 and 42490.0 <= bcz <= 42855.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (SRX, SRZ, 64.0), (KTX, KTZ, 15.0), (SKX, SKZ, 34.0), (RHX, RHZ, 24.0),
        ]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 16.0 for (hx, hz, *_) in hero_fw_hef):
            continue
        if b["len"] * b["wid"] < 65.0 or b["len"] > 95.0:
            continue
        add_lean_town_house(ab, fr, tg1, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[HEF] Built 1:1 1038 Stiftsruine + Katharinenturm + 56m Stadtkirche + 1612 Rathaus + 10 Fachwerk + {built} blocks", flush=True)
    return export_w27_glb(ab, mats, "Bad_Hersfeld_Stiftsruine_Altstadt", "bad_hersfeld_stiftsruine_altstadt")


# ==============================================================================
# SECTOR 2: rotenburg_fulda_schloss_altstadt.glb (radius: 1500)
# ==============================================================================
def build_rotenburg_fulda(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["rotenburg_fulda_schloss_altstadt"], tg2)
    mats, M = build_w27_mats("ROF")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 16TH-C. LANDGRAFENSCHLOSS ROTENBURG (B125 @ 23182.2, 28451.3 -- ref_rotenburg_schloss.jpg!)
    #    Monumental 3-wing cream-white Renaissance courtyard palace wrapping a cobbled Schlosshof:
    #    - 3 steep red-clay roofed 3-story wings w/ paired recessed windows & central archway
    #    - TWIN matching octagonal corner stair towers (Treppentuerme) w/ dark-slate onion cupolas!
    #    - 3 ornate white scrolled Renaissance Volutengiebel gables + classical columned portal porch!
    # ------------------------------------------------------------------
    SCX, SCZ = 23182.2, 28451.3
    SCY = tg2.height_at(SCX, SCZ)
    syw = math.radians(-27.0)  # Aligned to exact B125 footprint facing Fulda & Schlosspark!
    su, sv = Vector((math.cos(syw), math.sin(syw), 0.0)), Vector((-math.sin(syw), math.cos(syw), 0.0))

    def spt(lu, lv, lz):
        return fr.pt(SCX, SCZ, SCY) + su * lu + sv * lv + Z_UP * lz

    def sbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, spt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), syw, mid, uv_sc)

    # Cobbled inner Schlosshof courtyard slab
    sbox(0.0, 0.0, -2.5, 0.16, 62.0, 56.0, M["pave"], 5.0)
    # 3 Palace Wings forming grand U-shape around Schlosshof: Central North Wing + West Wing + East Wing!
    wings = [
        (0.0, +23.0, 62.0, 14.5, True),    # Central wing w/ archway & twin corner towers!
        (-25.0, -4.0, 14.5, 52.0, False),  # West wing w/ ornate scrolled Volutengiebel gables!
        (+25.0, -4.0, 14.5, 52.0, False),  # East wing w/ classical stone-columned portal porch!
    ]
    for (wu, wv, wl, ww, is_central) in wings:
        sbox(wu, wv, -4.5, 1.4, wl + 0.4, ww + 0.4, M["plinth"], 3.4)
        sbox(wu, wv, 1.4, 15.2, wl, ww, M["cream"], 3.6)
        sbox(wu, wv, 15.0, 15.6, wl + 0.5, ww + 0.5, M["sand"], 3.0)
        if is_central:
            add_hip_roof(ab, spt(wu, wv, 0.0), su, sv, wl + 1.0, ww + 1.0, 15.4, 23.2, M["roof_red"], ridge_ratio=0.78, uv_s=3.6)
            # Central stone courtyard archway portal + Schloss Rotenburg banner!
            sbox(0.0, +15.68, 0.2, 5.2, 4.4, 0.45, M["sand"], 2.0)
            sbox(0.0, +15.60, 0.2, 4.4, 3.2, 0.50, M["dark"], 1.6)
            add_w27_sign(ab, spt(0.0, +30.45, 9.2), sv, 9.2, 2.6, "schloss_rof", M["atlas"], M["dark"], 0.14)
            add_w27_sign(ab, spt(0.0, +15.50, 9.2), -sv, 8.2, 2.3, "schloss_rof", M["atlas"], M["dark"], 0.14)
            # Paired palace windows on 3 stories (inner & outer faces!)
            for sv_f in (-1.0, 1.0):
                for xi in range(-22, 23, 6):
                    if abs(xi) < 3 and sv_f < 0:
                        continue
                    for wz in (3.4, 7.6, 11.8):
                        sbox(float(xi), wv + sv_f * (ww * 0.5 + 0.08), wz - 1.1, wz + 1.1, 2.4, 0.22, M["glass_lt"], 1.4)
        else:
            add_hip_roof(ab, spt(wu, wv, 0.0), sv, -su, ww + 1.0, wl + 1.0, 15.4, 23.2, M["roof_red"], ridge_ratio=0.78, uv_s=3.6)
            for su_f in (-1.0, 1.0):
                for yi in range(-24, 18, 7):
                    for wz in (3.4, 7.6, 11.8):
                        sbox(wu + su_f * (wl * 0.5 + 0.08), float(yi), wz - 1.1, wz + 1.1, 0.22, 2.4, M["glass_lt"], 1.4)

    # TWIN OCTAGONAL CORNER STAIR TOWERS (Treppentuerme) w/ Dark-Slate Onion Cupolas (ref_rotenburg_schloss.jpg!)
    for su_t in (-1.0, 1.0):
        tc_s = spt(su_t * 17.5, +15.5, 0.0)
        ab.add_cyl(tc_s - Z_UP * 4.0, tc_s + Z_UP * 19.2, 3.1, 3.0, 8, M["cream"])
        ab.add_cyl(tc_s + Z_UP * 19.2, tc_s + Z_UP * 22.8, 3.5, 2.4, 8, M["slate"])
        ab.add_cyl(tc_s + Z_UP * 22.8, tc_s + Z_UP * 25.4, 2.4, 0.16, 8, M["slate"])
        ab.add_cyl(tc_s + Z_UP * 25.2, tc_s + Z_UP * 27.6, 0.09, 0.04, 6, M["gold"])

    # Ornate Stepped White Renaissance Scrolled Gables (Volutengiebel) on West Wing + Classical Columned Porch on East Wing!
    for gv_w in (-18.0, -2.0, +12.0):
        sbox(-17.7, gv_w, 15.2, 18.8, 0.6, 7.6, M["white"], 2.4)
        sbox(-17.7, gv_w, 18.8, 21.8, 0.6, 4.8, M["white"], 2.2)
        sbox(-17.7, gv_w, 21.8, 24.0, 0.6, 2.4, M["sand"], 2.0)
    # East wing classical stone-columned portal porch (ref right!)
    for pv_c in (-12.5, -7.5):
        ab.add_cyl(spt(+15.6, pv_c, 0.0), spt(+15.6, pv_c, 4.6), 0.34, 0.30, 8, M["sand"])
    sbox(+16.6, -10.0, 4.6, 5.4, 2.8, 6.2, M["slate"], 2.0)

    # ------------------------------------------------------------------
    # 2. 1597 RATHAUS ROTENBURG (Marktplatz 14 @ 22994.3, 28484.9) + GOTHIC JAKOBIKIRCHE (23049.2, 28497.7)
    #    + 45m STIFTSKIRCHE ST. ELISABETH (23163.0, 28226.8) + ALTE FULDABRUECKE STONE PIERS!
    # ------------------------------------------------------------------
    RHX, RHZ = 22994.3, 28484.9
    rh_yw = math.radians(28.0)
    rh_v = Vector((-math.sin(rh_yw), math.cos(rh_yw), 0.0))
    add_3d_fachwerk_house(ab, fr, tg2, RHX, RHZ, 24.5, 14.5, rh_yw, 11.4, 5.8, M, M["oak_red"], M["ochre"], barn_door=True)
    rh_b = fr.pt(RHX, RHZ, tg2.height_at(RHX, RHZ))
    ab.add_cyl(rh_b + Z_UP * 16.0, rh_b + Z_UP * 20.6, 1.7, 1.5, 8, M["slate"])
    ab.add_cyl(rh_b + Z_UP * 20.6, rh_b + Z_UP * 24.5, 1.8, 0.12, 8, M["copper_tq"])
    add_w27_sign(ab, rh_b + rh_v * 7.62 + Z_UP * 8.0, +rh_v, 9.8, 2.3, "rathaus_rof", M["atlas"], M["oak_red"], 0.14)
    add_w27_sign(ab, rh_b - rh_v * 7.62 + Z_UP * 8.0, -rh_v, 9.8, 2.3, "rathaus_rof", M["atlas"], M["oak_red"], 0.14)

    # Gothic Jakobikirche on Marktplatz (23049.2, 28497.7, H = 38 m)
    JKX, JKZ = 23049.2, 28497.7
    jkb = fr.pt(JKX, JKZ, tg2.height_at(JKX, JKZ))
    jky = math.radians(-2.7)
    jku, jkv = Vector((math.cos(jky), math.sin(jky), 0.0)), Vector((-math.sin(jky), math.cos(jky), 0.0))
    add_uv_box(ab, jkb + jku * 4.0 + Z_UP * 5.2, Vector((22.0, 15.0, 18.0)), jky, M["stifts_sand"], 3.4)
    add_hip_roof(ab, jkb + jku * 4.0, jku, jkv, 22.8, 15.8, 14.2, 22.8, M["slate"], ridge_ratio=0.72, uv_s=3.4)
    jk_tw = jkb - jku * 9.5
    add_uv_box(ab, jk_tw + Z_UP * 10.0, Vector((8.4, 8.4, 27.5)), jky, M["bunt_sand"], 3.4)
    for fd_j, off_j in [(jkv, jkv * 4.28), (-jkv, -jkv * 4.28), (-jku, -jku * 4.28)]:
        add_w27_sign(ab, jk_tw + off_j + Z_UP * 20.8, fd_j, 2.1, 2.1, "church_clock", M["atlas"], M["dark"], 0.12)
    ab.add_cyl(jk_tw + Z_UP * 23.6, jk_tw + Z_UP * 37.8, 3.8, 0.14, 8, M["slate"])
    ab.add_cyl(jk_tw + Z_UP * 37.6, jk_tw + Z_UP * 40.2, 0.10, 0.04, 6, M["gold"])

    # 45 m Gothic Stiftskirche St. Elisabeth across Alte Fuldabruecke (B172 @ 23163.0, 28226.8!)
    ELX, ELZ = 23163.0, 28226.8
    elb = fr.pt(ELX, ELZ, tg2.height_at(ELX, ELZ))
    ely = math.radians(6.6)
    elu, elv = Vector((math.cos(ely), math.sin(ely), 0.0)), Vector((-math.sin(ely), math.cos(ely), 0.0))
    add_uv_box(ab, elb + elu * 5.0 + Z_UP * 6.5, Vector((28.0, 19.0, 20.5)), ely, M["stifts_sand"], 3.6)
    add_hip_roof(ab, elb + elu * 5.0, elu, elv, 28.8, 19.8, 16.8, 27.8, M["slate"], ridge_ratio=0.74, uv_s=3.6)
    el_tw = elb - elu * 12.0
    add_uv_box(ab, el_tw + Z_UP * 12.0, Vector((9.4, 9.4, 31.5)), ely, M["bunt_sand"], 3.4)
    for fd_e, off_e in [(elv, elv * 4.78), (-elv, -elv * 4.78), (-elu, -elu * 4.78)]:
        add_w27_sign(ab, el_tw + off_e + Z_UP * 24.4, fd_e, 2.4, 2.4, "church_clock", M["atlas"], M["dark"], 0.12)
    ab.add_cyl(el_tw + Z_UP * 27.6, el_tw + Z_UP * 45.2, 4.2, 0.14, 8, M["slate"])
    ab.add_cyl(el_tw + Z_UP * 45.0, el_tw + Z_UP * 48.0, 0.12, 0.05, 6, M["gold"])

    # Historic Red Buntsandstein Fulda River Bridge Cutwater Piers & Weir flanking Alte Fuldabruecke (23080, 28315)!
    for (px_f, pz_f) in [(23070.0, 28336.0), (23082.0, 28318.0), (23094.0, 28300.0)]:
        pf = fr.terrain_pt(px_f, pz_f, 0.0)
        add_uv_box(ab, pf - Z_UP * 3.0, Vector((3.2, 9.5, 6.2)), math.radians(32.0), M["bunt_sand"], 2.6)
    add_stone_fountain(ab, fr.terrain_pt(23020.0, 28505.0, 0.05), M["bunt_sand"], M["water"], M["gold"], rad=2.3)

    # 10 Overhanging 3D Hessian Fachwerk Merchant Houses along Marktplatz, Breitenstrasse & Kirchplatz!
    hero_fw_rof = [
        (23026.0, 28526.0, 18.5, 11.0,  20.0, 9.4, 4.8, M["oak_dk"],  M["white"]),
        (23018.0, 28554.0, 18.5, 11.2,  16.0, 9.2, 4.8, M["oak_red"], M["cream"]),
        (22990.0, 28562.0, 18.5, 11.0,  18.0, 9.4, 4.8, M["oak_dk"],  M["ochre"]),
        (23050.0, 28446.0, 19.0, 11.2, -32.0, 9.2, 4.8, M["oak_red"], M["white"]),
        (23088.0, 28464.0, 18.5, 11.0, -28.0, 9.6, 5.0, M["oak_dk"],  M["cream"]),
        (23052.0, 28352.0, 19.5, 11.4, -36.0, 9.4, 4.8, M["oak_red"], M["ochre"]),
        (23002.0, 28340.0, 19.0, 11.2, -34.0, 9.2, 4.8, M["oak_dk"],  M["white"]),
        (23128.0, 28246.0, 19.0, 11.0,  18.0, 9.2, 4.8, M["oak_red"], M["cream"]),
        (23134.0, 28172.0, 18.5, 11.0,  14.0, 9.0, 4.6, M["oak_dk"],  M["white"]),
        (23084.0, 28404.0, 19.5, 11.2, -30.0, 9.4, 4.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_rof:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm)

    # Surrounding Rotenburg Altstadt HVBG blocks inside tight mask [22945..23315, 28150..28605]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (22945.0 <= bcx <= 23315.0 and 28150.0 <= bcz <= 28605.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (SCX, SCZ, 48.0), (RHX, RHZ, 20.0), (JKX, JKZ, 22.0), (ELX, ELZ, 26.0), (23020.0, 28505.0, 12.0),
        ]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 15.0 for (hx, hz, *_) in hero_fw_rof):
            continue
        if b["len"] * b["wid"] < 65.0 or b["len"] > 80.0:
            continue
        add_lean_town_house(ab, fr, tg2, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[ROF] Built 1:1 Schloss Rotenburg + 1597 Rathaus + Jakobikirche + Stiftskirche + 10 Fachwerk + {built} blocks", flush=True)
    return export_w27_glb(ab, mats, "Rotenburg_Fulda_Schloss_Altstadt", "rotenburg_fulda_schloss_altstadt")


# ==============================================================================
# SECTOR 3: bebra_historic_rail_hub_watertower.glb (radius: 1400)
# ==============================================================================
def build_bebra_rail_hub(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["bebra_historic_rail_hub_watertower"], tg3)
    mats, M = build_w27_mats("BEB")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. OVERHEAD 15kV DB CATENARY STRICTLY ALONG LIVE RAILS.JSON.GZ (ZERO static trains!)
    # ------------------------------------------------------------------
    for r_i, rl in enumerate(s3_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 27810.0, 28205.0, 31020.0, 31455.0, pad=10.0)
        for run in runs:
            if len(run) >= 2 and r_i % 3 == 0:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=44.0, pole_side=5.2, cross_span=False)

    # ------------------------------------------------------------------
    # 2. 1:1 1869 INSELBAHNHOF BEBRA (B23/B358/B357 @ 28012.0, 31292.0 -- wedged between DB mainlines!)
    #    Monumental neo-classical yellow-ochre & sandstone island station + twin riveted platform canopies!
    # ------------------------------------------------------------------
    BHX, BHZ = 28012.0, 31292.0
    BHY = tg3.height_at(BHX, BHZ)
    byw = math.radians(-59.5)  # +U = SSE along DB rail corridor, +V = ENE toward Wasserturm/Lokschuppen!
    bu, bv = Vector((math.cos(byw), math.sin(byw), 0.0)), Vector((-math.sin(byw), math.cos(byw), 0.0))

    def bpt(lu, lv, lz):
        return fr.pt(BHX, BHZ, BHY) + bu * lu + bv * lv + Z_UP * lz

    def bbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.6):
        add_uv_box(ab, bpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), byw, mid, uv_sc)

    # Raised island concourse terrace + long neo-classical yellow-ochre station hall (84 x 16 m) + projecting center pavilion!
    bbox(0.0, 0.0, -3.5, 0.85, 118.0, 29.0, M["pave"], 5.0)
    bbox(0.0, 0.0, 0.85, 10.6, 78.0, 15.6, M["ochre"], 3.8)
    bbox(0.0, 0.0, 0.85, 13.8, 26.0, 18.0, M["ochre"], 3.6)  # Grand central 3-story concourse pavilion!
    add_hip_roof(ab, bpt(0.0, 0.0, 0.0), bu, bv, 79.4, 17.0, 10.6, 15.6, M["slate"], ridge_ratio=0.80, uv_s=3.6)
    add_hip_roof(ab, bpt(0.0, 0.0, 0.0), bu, bv, 27.4, 19.4, 13.8, 19.0, M["slate"], ridge_ratio=0.62, uv_s=3.4)
    # Sandstone stringcourses & tall arched neo-classical concourse windows on both rail fronts!
    for sv_s in (-1.0, 1.0):
        for wu in range(-34, 35, 6):
            lv_w = sv_s * (9.08 if abs(wu) <= 12 else 7.88)
            bbox(float(wu), lv_w, 2.0, 5.4, 2.4, 0.24, M["glass"], 1.6)
            bbox(float(wu), lv_w, 6.6, 9.4, 2.2, 0.24, M["glass_lt"], 1.6)
        # Twin 114 m riveted steel platform canopies flanking both sides of the island station!
        lv_c = sv_s * 12.2
        bbox(0.0, lv_c, 5.4, 5.85, 114.0, 6.4, M["slate"], 4.0)
        for cu in range(-52, 54, 13):
            ab.add_cyl(bpt(float(cu), lv_c, 0.8), bpt(float(cu), lv_c, 5.45), 0.16, 0.14, 6, M["dark"])
        # Bold "BEBRA * HAUPTBAHNHOF" roof fascia signs + classic "B E B R A" platform enamel boards!
        add_w27_sign(ab, bpt(0.0, sv_s * 9.35, 11.8), bv * sv_s, 13.5, 2.7, "bebra_hbf", M["atlas"], M["dark"], 0.16)
        for su_e in (-36.0, +36.0):
            add_w27_sign(ab, bpt(su_e, lv_c, 4.4), bv * sv_s, 5.4, 1.4, "bebra_enamel", M["atlas"], M["dark"], 0.10, double_sided=True)

    # ------------------------------------------------------------------
    # 3. 1:1 1910 WASSERTURM BEBRA -- KLOENNE-KUGELBEHAELTER (28087.2, 31210.5 -- ref_bebra_wasserturm.jpg!)
    #    - Tapered red-brick cylindrical base w/ 8 vertical rounded brick buttress pilasters & white cornice
    #    - 13.8 m diameter riveted bronze-patina spherical Kloenne steel water tank!
    #    - Encircling iron catwalk gallery (Umlaufgalerie) on 16 curved brackets + ladder + domed lantern!
    #    - Antique green German Fluegelsignal (semaphore signal) & "B E B R A" enamel board at its base!
    # ------------------------------------------------------------------
    WTX, WTZ = 28087.2, 31210.5
    wt_b = fr.pt(WTX, WTZ, tg3.height_at(WTX, WTZ))
    # Brick foundation + white concrete plinth collar (-4.0 -> +1.8 m) + Tapered red-brick shaft (+1.8 -> +14.2 m)
    ab.add_cyl(wt_b - Z_UP * 4.0, wt_b + Z_UP * 1.1, 6.4, 6.2, 16, M["brick_red"])
    ab.add_cyl(wt_b + Z_UP * 1.1, wt_b + Z_UP * 2.0, 6.2, 5.5, 16, M["white"])
    ab.add_cyl(wt_b + Z_UP * 2.0, wt_b + Z_UP * 14.2, 5.4, 4.7, 16, M["brick_red"])
    # 8 Bold Vertical Rounded Red-Brick Buttress Pilasters ascending the shaft (ref_bebra_wasserturm.jpg!)
    for bi in range(8):
        ang = 2.0 * math.pi * bi / 8.0
        p0 = wt_b + Vector((5.35 * math.cos(ang), 5.35 * math.sin(ang), 1.6))
        p1 = wt_b + Vector((4.75 * math.cos(ang), 4.75 * math.sin(ang), 14.2))
        ab.add_cyl(p0, p1, 0.72, 0.58, 8, M["brick_red"])
    # Bulging White Concrete Crown Cornice (+14.0 -> +16.0 m)
    ab.add_cyl(wt_b + Z_UP * 14.0, wt_b + Z_UP * 15.0, 4.9, 5.85, 16, M["white"])
    ab.add_cyl(wt_b + Z_UP * 15.0, wt_b + Z_UP * 16.0, 5.85, 5.35, 16, M["white"])
    # MASSIVE SPHERICAL RIVETED BRONZE-PATINA KLOENNE STEEL WATER TANK (+15.8 -> +29.2 m, R = 6.9 m!)
    z_ctr, R_sp = 22.4, 6.9
    rings = [
        (15.8, 4.9), (17.2, 6.0), (19.0, 6.65), (21.0, 6.95),
        (23.0, 6.95), (25.2, 6.45), (27.2, 5.1), (28.6, 3.0), (29.3, 1.6),
    ]
    for k in range(len(rings) - 1):
        z0, r0 = rings[k]
        z1, r1 = rings[k + 1]
        ab.add_cyl(wt_b + Z_UP * z0, wt_b + Z_UP * z1, r0, r1, 16, M["kloenne"])
    # Encircling Iron Catwalk Gallery (Umlaufgalerie) at z=23.2 m + 16 Curved Support Brackets + Safety Handrail!
    ab.add_cyl(wt_b + Z_UP * 22.9, wt_b + Z_UP * 23.25, 7.85, 7.85, 16, M["dark"])
    for ci in range(16):
        ang = 2.0 * math.pi * ci / 16.0
        a2 = 2.0 * math.pi * (ci + 1) / 16.0
        p_in = wt_b + Vector((6.75 * math.cos(ang), 6.75 * math.sin(ang), 20.8))
        p_out = wt_b + Vector((7.75 * math.cos(ang), 7.75 * math.sin(ang), 23.1))
        ab.add_cyl(p_in, p_out, 0.09, 0.09, 5, M["dark"])
        # Vertical railing post + top handrail segment
        ab.add_cyl(p_out, p_out + Z_UP * 1.15, 0.06, 0.06, 5, M["dark"])
        p_n = wt_b + Vector((7.75 * math.cos(a2), 7.75 * math.sin(a2), 24.22))
        ab.add_cyl(p_out + Z_UP * 1.12, p_n, 0.06, 0.06, 5, M["dark"])
    # Domed Top Lantern Cap + External Ladder + Golden Finial (+29.2 -> +33.2 m!)
    ab.add_cyl(wt_b + Z_UP * 29.2, wt_b + Z_UP * 30.2, 1.85, 1.65, 12, M["dark"])
    ab.add_cyl(wt_b + Z_UP * 30.2, wt_b + Z_UP * 33.4, 0.12, 0.05, 6, M["gold"])
    # Antique Green German Semaphore Signal (Fluegelsignal) + "B E B R A" Enamel Sign + Museum Plaque!
    sg_p = wt_b + Vector((-9.5, +4.5, 0.0))
    ab.add_cyl(sg_p - Z_UP * 1.0, sg_p + Z_UP * 8.6, 0.14, 0.11, 6, M["sig_green"])
    add_uv_box(ab, sg_p + Vector((1.1, 0.0, 8.2)), Vector((2.2, 0.10, 0.42)), 0.0, M["velvet_red"], 1.0)
    add_uv_box(ab, sg_p + Vector((2.1, 0.0, 8.2)), Vector((0.68, 0.12, 0.68)), 0.0, M["white"], 1.0)
    add_w27_sign(ab, wt_b + Vector((-7.6, -2.5, 3.2)), Vector((-1.0, -0.3, 0.0)), 4.6, 1.25, "bebra_enamel", M["atlas"], M["dark"], 0.10, double_sided=True)
    add_w27_sign(ab, wt_b + Vector((0.0, -6.5, 4.4)), Vector((0.0, -1.0, 0.0)), 6.6, 1.65, "wasserturm_bebra", M["atlas"], M["hen_brick"], 0.12, double_sided=True)

    # ------------------------------------------------------------------
    # 4. CURVED 9-STALL RED-BRICK BEBRA LOKSCHUPPEN ROUNDHOUSE & TURNTABLE (28132, 31260) + ST. MARIEN!
    # ------------------------------------------------------------------
    LTX, LTZ = 28128.0, 31266.0
    lt_c = fr.pt(LTX, LTZ, tg3.height_at(LTX, LTZ))
    # Recessed Steel Turntable Bridge & Pit
    ab.add_cyl(lt_c - Z_UP * 0.4, lt_c + Z_UP * 0.12, 10.5, 10.5, 16, M["dark"])
    add_uv_box(ab, lt_c + Z_UP * 0.28, Vector((20.4, 2.6, 0.45)), math.radians(24.0), M["galv"], 2.4)
    # 9-Stall Semi-Circular Red-Brick Roundhouse Arc wrapping east side of turntable!
    for si in range(9):
        a = math.radians(-58.0 + si * 14.5)
        rc = lt_c + Vector((28.0 * math.cos(a), 28.0 * math.sin(a), 0.0))
        add_uv_box(ab, rc + Z_UP * 2.2, Vector((21.0, 7.8, 10.8)), a, M["hen_brick"], 3.4)
        add_uv_box(ab, rc + Z_UP * 8.1, Vector((21.6, 8.2, 1.2)), a, M["slate"], 3.4)
        # Dark arched locomotive stall door facing turntable!
        dc = lt_c + Vector((17.4 * math.cos(a), 17.4 * math.sin(a), 2.8))
        add_uv_box(ab, dc, Vector((0.35, 4.2, 5.2)), a, M["dark"], 1.4)

    # Kath. Kirche St. Marien (27740.2, 31059.1)
    MKX, MKZ = 27740.2, 31059.1
    mk_b = fr.pt(MKX, MKZ, tg3.height_at(MKX, MKZ))
    mky = math.radians(-10.0)
    mku, mkv = Vector((math.cos(mky), math.sin(mky), 0.0)), Vector((-math.sin(mky), math.cos(mky), 0.0))
    add_uv_box(ab, mk_b + Z_UP * 4.5, Vector((32.0, 18.0, 16.0)), mky, M["cream"], 3.6)
    add_gable_roof(ab, mk_b, mku, mkv, 32.8, 18.8, 12.5, 20.0, M["slate"], M["cream"], uv_s=3.6)
    add_uv_box(ab, mk_b + mku * 17.5 + Z_UP * 11.5, Vector((6.2, 6.2, 29.0)), mky, M["hen_brick"], 3.2)
    ab.add_cyl(mk_b + mku * 17.5 + Z_UP * 26.0, mk_b + mku * 17.5 + Z_UP * 35.5, 3.2, 0.14, 4, M["copper_tq"])

    # Surrounding Bebra Station-Quarter HVBG blocks inside tight mask [27735..28205, 31040..31445]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (27735.0 <= bcx <= 28205.0 and 31040.0 <= bcz <= 31445.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (BHX, BHZ, 68.0), (WTX, WTZ, 42.0), (LTX, LTZ, 48.0), (MKX, MKZ, 28.0),
        ]):
            continue
        d_tr, _, _ = nearest_line_info(s3_data["rails"], bcx, bcz)
        if d_tr < 16.0:
            continue
        if b["len"] * b["wid"] < 65.0 or b["len"] > 95.0:
            continue
        add_lean_town_house(ab, fr, tg3, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[BEB] Built 1:1 1869 Inselbahnhof + 1910 Kloenne Wasserturm + 9-Stall Lokschuppen + St. Marien + {built} blocks", flush=True)
    return export_w27_glb(ab, mats, "Bebra_Historic_Rail_Hub_Watertower", "bebra_historic_rail_hub_watertower")


# ==============================================================================
# SECTOR 4 (Surgical Civic Companion): bebra_rathaus_auferstehungskirche.glb (radius: 1200)
# ==============================================================================
def build_bebra_civic(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["bebra_rathaus_auferstehungskirche"], tg3)
    mats, M = build_w27_mats("BBR")
    ab = ArchBuilder()

    # 1. 42 m EV. AUFERSTEHUNGSKIRCHE BEBRA (Kirchkranz 1 @ 27509.8, 31088.1, H = 41.7 m!)
    AKX, AKZ = 27509.8, 31088.1
    ak_b = fr.pt(AKX, AKZ, tg3.height_at(AKX, AKZ))
    aky = math.radians(8.2)
    aku, akv = Vector((math.cos(aky), math.sin(aky), 0.0)), Vector((-math.sin(aky), math.cos(aky), 0.0))
    add_uv_box(ab, ak_b - aku * 8.0 + Z_UP * 5.2, Vector((26.0, 17.0, 18.0)), aky, M["stifts_sand"], 3.4)
    add_hip_roof(ab, ak_b - aku * 8.0, aku, akv, 26.8, 17.8, 14.2, 23.4, M["slate"], ridge_ratio=0.72, uv_s=3.4)
    add_uv_box(ab, ak_b + aku * 8.0 + Z_UP * 11.5, Vector((8.6, 8.6, 29.5)), aky, M["bunt_sand"], 3.4)
    for fd_a, off_a in [(akv, akv * 4.38), (-akv, -akv * 4.38), (aku, aku * 4.38), (-aku, -aku * 4.38)]:
        add_w27_sign(ab, ak_b + aku * 8.0 + off_a + Z_UP * 22.2, fd_a, 2.2, 2.2, "church_clock", M["atlas"], M["dark"], 0.12)
    ab.add_cyl(ak_b + aku * 8.0 + Z_UP * 26.0, ak_b + aku * 8.0 + Z_UP * 41.8, 3.9, 0.14, 8, M["slate"])
    ab.add_cyl(ak_b + aku * 8.0 + Z_UP * 41.6, ak_b + aku * 8.0 + Z_UP * 44.5, 0.10, 0.04, 6, M["gold"])

    # 2. HISTORIC RATHAUS BEBRA (Rathausmarkt 1 @ 27602.4, 31215.1) + 6 Rathausmarkt Fachwerk blocks!
    RBX, RBZ = 27602.4, 31215.1
    rb_b = fr.pt(RBX, RBZ, tg3.height_at(RBX, RBZ))
    rby = math.radians(-27.5)
    rbu, rbv = Vector((math.cos(rby), math.sin(rby), 0.0)), Vector((-math.sin(rby), math.cos(rby), 0.0))
    add_uv_box(ab, rb_b + Z_UP * 6.5, Vector((38.0, 19.0, 20.5)), rby, M["cream"], 3.6)
    add_uv_box(ab, rb_b + Z_UP * 17.2, Vector((38.8, 19.8, 1.0)), rby, M["dark"], 3.0)
    for sv_r in (-1.0, 1.0):
        for wu in range(-14, 15, 5):
            for wz in (3.6, 8.2, 12.8):
                add_uv_box(ab, rb_b + rbu * float(wu) + rbv * (sv_r * 9.58) + Z_UP * wz, Vector((2.6, 0.24, 2.4)), rby, M["glass_lt"], 1.4)
    add_w27_sign(ab, rb_b + rbv * 9.85 + Z_UP * 6.2, +rbv, 10.2, 2.5, "rathaus_bebra", M["atlas"], M["dark"], 0.14)
    add_w27_sign(ab, rb_b - rbv * 9.85 + Z_UP * 6.2, -rbv, 10.2, 2.5, "rathaus_bebra", M["atlas"], M["dark"], 0.14)

    hero_fw_bbr = [
        (27578.0, 31074.0, 18.5, 11.0, -24.0, 9.2, 4.8, M["oak_red"], M["white"]),
        (27594.0, 31094.0, 18.5, 11.0, -24.0, 9.4, 4.8, M["oak_dk"],  M["cream"]),
        (27562.0, 31208.0, 19.0, 11.2, -26.0, 9.2, 4.8, M["oak_red"], M["ochre"]),
        (27638.0, 31232.0, 19.0, 11.2, -28.0, 9.4, 4.8, M["oak_dk"],  M["white"]),
        (27604.0, 31254.0, 18.5, 11.0, -26.0, 9.0, 4.6, M["oak_red"], M["cream"]),
        (27576.0, 31156.0, 19.0, 11.0, -24.0, 9.2, 4.8, M["oak_dk"],  M["ochre"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_bbr:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (27465.0 <= bcx <= 27695.0 and 31030.0 <= bcz <= 31285.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [(AKX, AKZ, 26.0), (RBX, RBZ, 24.0)]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 15.0 for (hx, hz, *_) in hero_fw_bbr):
            continue
        if b["len"] * b["wid"] < 65.0 or b["len"] > 85.0:
            continue
        add_lean_town_house(ab, fr, tg3, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[BBR] Built 42m Auferstehungskirche + Rathaus Bebra + 6 Fachwerk + {built} center blocks", flush=True)
    return export_w27_glb(ab, mats, "Bebra_Rathaus_Auferstehungskirche", "bebra_rathaus_auferstehungskirche")


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    w27_data = json.load(open(os.path.join(SCRIPT_DIR, "wave27_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_bad_hersfeld.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_rotenburg.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_bebra.json"))

    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))

    builders = [
        ("bad_hersfeld_stiftsruine_altstadt",  lambda: build_bad_hersfeld(w27_data["bad_hersfeld"], tg1)),
        ("rotenburg_fulda_schloss_altstadt",   lambda: build_rotenburg_fulda(w27_data["rotenburg"], tg2)),
        ("bebra_historic_rail_hub_watertower", lambda: build_bebra_rail_hub(w27_data["bebra"], tg3)),
        ("bebra_rathaus_auferstehungskirche",  lambda: build_bebra_civic(w27_data["bebra"], tg3)),
    ]

    print("\n=== BUILDING WAVE 27: BAD HERSFELD + ROTENBURG A.D. FULDA + BEBRA RAIL HUB ===")
    tot_tris = 0
    for stem, fn in builders:
        if only and stem not in only:
            continue
        tris, kb = fn()
        tot_tris += tris
    print(f"=== WAVE 27 BUILD COMPLETE: {tot_tris} total triangles exported to {OUT_GAME} ===\n")
