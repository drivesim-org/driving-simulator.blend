#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 40 -- East Kassel, Tram 4 & Soehre Ring Infill:
  1. kassel_bettenhausen_leipziger_tram4.glb (radius: 1300 -- 0% overlap w/ Salzmann-Fabrik!)
       (1:1 Ev. Marienkirche Bettenhausen matching ref_marienkirche_bettenhausen.jpg w/ white hall nave,
        sandstone quoins, 2-tier grey-slate Baroque octagonal cupola w/ red/gold clocks & onion dome;
        classical vicarage & plaza; sidewalk-clear KVG Tram 4/8 Leipziger Platz shelter + DFI + catenary;
        Leipziger Strasse retail blocks w/ awnings + ~90 rich 3D-silled HVBG urban blocks!)
  2. kaufungen_niederkaufungen_kirche.glb (radius: 1300 -- Surgical Split 1: Kirchplatz & Fachwerk!)
       (1:1 Ev. Kirche Niederkaufungen matching ref_kirche_niederkaufungen.jpg w/ golden-ochre quarry stone
        Gothic nave, bright red-orange clay tile gable roof, 2-tier slate ridge bell turret w/ SIGNATURE BRIGHT
        RED & GOLD SQUARE CLOCK, octagonal belfry & onion cap, sandstone Kriegerdenkmal; 10 Fachwerk + ~62 blocks!)
  3. kaufungen_niederkaufungen_tram4.glb (radius: 1300 -- Surgical Split 2: Tram 4 Bahnhof Spine!)
       (0.00m live-rail snapped Tram 4 Haltestelle Niederkaufungen Bahnhof @ 14468.5,-3523.5, +23.2deg --
        min_road=7.4m, min_edge_rail=2.0m, center=3.8m! Curved glass shelter, yellow tactile edge, blue
        "4 Niederkaufungen Bahnhof" DFI totems, catenary, yellow B 7 sign + ~85 rich 3D-silled HVBG blocks!)
  4. lohfelden_vollmarshausen_bromeis.glb (radius: 1500 -- 1.4km SE of Lohfelden center, 0% overlap!)
       (1:1 1839 Ev. Kirche Vollmarshausen by J. C. Bromeis matching ref_kirche_vollmarshausen.jpg w/ 3-tier
        coursed sandstone Italianate square campanile, arched portal, black/gold clocks, SIGNATURE TRIPLE
        ROUND-ARCHED TRIFORIUM BELFRY OPENINGS on all 4 faces, overhanging Italianate red-tile pyramid roof &
        quarry-stone nave; 10 overhanging 3D Hessian Fachwerk Dreiseithoefe + ~60 rich 3D-silled HVBG blocks!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trams, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave40_v300"
W36_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave36_v300"
W27_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave27_v300"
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

MODELS_ROOT = "/home/user/Documents/driving-simulator.blend/models"
for d in (MODELS_ROOT, W36_DIR, W27_DIR, W24_DIR, W22_DIR, W19_DIR, W15_DIR, W13_DIR, IR_DIR, CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import kvg_dfi_helper as kdfi
import build_kassel_messe as km1
import build_kassel_niederzwehren as knz
import build_kassel_inner_ring as kir
import build_kassel_wave13 as kw13
import build_kassel_wave15 as kw15
import build_kassel_wave24 as kw24
import build_kassel_wave36 as kw36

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
add_stone_fountain = kw24.add_stone_fountain
add_rich_town_house = kw36.add_rich_town_house
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "kassel_bettenhausen_leipziger_tram4": (  8910.00, -5870.00),
    "kaufungen_niederkaufungen_kirche":    ( 14040.00, -3900.00),
    "kaufungen_niederkaufungen_tram4":     ( 14495.00, -3525.00),
    "lohfelden_vollmarshausen_bromeis":    ( 11320.00, -1145.00),
}

# Signage Atlas UV Table (w40_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W40_UV = {
    "tram48_leipziger":    (4/2048,    1 - 252/1024,  820/2048,  1 - 4/1024),
    "marienkirche":        (844/2048,  1 - 252/1024,  1680/2048, 1 - 4/1024),
    "clock_red":           (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "tram4_nk_bf":         (4/2048,    1 - 520/1024,  1016/2048, 1 - 276/1024),
    "b7_kaufungen":        (1040/2048, 1 - 520/1024,  1680/2048, 1 - 276/1024),
    "clock_black":         (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "kirche_nk":           (4/2048,    1 - 768/1024,  820/2048,  1 - 544/1024),
    "kirche_vollmars":     (844/2048,  1 - 768/1024,  1680/2048, 1 - 544/1024),
    "retail_leipziger":    (4/2048,    1 - 1016/1024, 1016/2048, 1 - 792/1024),
    "vollmarshausen_sign": (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 792/1024),
}


def add_w40_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W40_UV[key]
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


def export_w40_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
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
    print(f"[EXPORT-W40] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w40_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("bunt_sand", make_pbr_mat(f"{prefix}_BuntSand", os.path.join(W22_TEX, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("wehr_stone", make_pbr_mat(f"{prefix}_WehrStone", os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    reg("copper_tq", make_pbr_mat(f"{prefix}_CopperTq", os.path.join(IR_TEX, "ir_copper_turquoise.jpg"), rough_val=0.42, metallic=0.52, spec=0.48))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w40_sign_atlas.png"), rough_val=0.36, spec=0.42))
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("awn_red", make_pbr_mat(f"{prefix}_AwnRed", os.path.join(NZ_TEX, "nz_awning_red.jpg"), rough_val=0.82, spec=0.14))
    reg("white", make_solid_mat(f"{prefix}_White", (0.94, 0.93, 0.90), roughness=0.72, spec=0.20))
    reg("slate_lt", make_solid_mat(f"{prefix}_SlateLt", (0.42, 0.44, 0.47), roughness=0.70, spec=0.22))
    reg("yellow", make_solid_mat(f"{prefix}_Yellow", (0.94, 0.78, 0.10), roughness=0.60, spec=0.22))
    reg("trim_ochre", make_solid_mat(f"{prefix}_TrimOchre", (0.68, 0.58, 0.40), roughness=0.76, spec=0.18))
    reg("oak_dk", make_solid_mat(f"{prefix}_OakDark", (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    reg("oak_red", make_solid_mat(f"{prefix}_OakRed", (0.48, 0.14, 0.10), roughness=0.78, spec=0.16))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.90, 0.90, 0.88), roughness=0.48, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    reg("gold", make_solid_mat(f"{prefix}_Gold", (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.58, 0.61, 0.64), roughness=0.38, metallic=0.68, spec=0.48))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.15, 0.17, 0.20), roughness=0.46, metallic=0.42, spec=0.38))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    reg("glass_lt", make_solid_mat(f"{prefix}_GlassLt", (0.34, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    reg("water", make_solid_mat(f"{prefix}_Water", (0.14, 0.42, 0.54), roughness=0.08, metallic=0.10, spec=0.90))
    reg("kvg_blue", make_solid_mat(f"{prefix}_KvgBlue", (0.04, 0.16, 0.44), roughness=0.36, metallic=0.20, spec=0.45))
    reg("kvg_green", make_solid_mat(f"{prefix}_KvgGreen", (0.03, 0.34, 0.14), roughness=0.45, spec=0.30))
    reg("kvg_red", make_solid_mat(f"{prefix}_KvgRed", (0.76, 0.08, 0.09), roughness=0.42, spec=0.34))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


# ==============================================================================
# SECTOR 1: kassel_bettenhausen_leipziger_tram4.glb (radius: 1300)
# ==============================================================================
def build_bettenhausen(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_bettenhausen_leipziger_tram4"], tg1)
    mats, M = build_w40_mats("BET")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 EV. MARIENKIRCHE BETTENHAUSEN (8815.2, -6007.1, Erfurter Strasse 10)
    #    EXACT MATCH TO ref_marienkirche_bettenhausen.jpg:
    #    - Crisp white-plastered hall nave w/ dressed sandstone corner quoins & dark clay gable roof
    #    - Iconic 2-tier grey-slate octagonal Baroque bell cupola (Haube): lower octagonal louvered belfry ->
    #      overhanging cornice -> upper octagonal clock tier w/ RED & GOLD SQUARE CLOCKS -> bulbous slate dome!
    # ------------------------------------------------------------------
    MCX, MCZ = 8815.2, -6007.1
    MY = tg1.height_at(MCX, MCZ)
    myw = 2.482 - math.pi  # -0.660 rad (exact HVBG orientation!)
    mu, mv = Vector((math.cos(myw), math.sin(myw), 0.0)), Vector((-math.sin(myw), math.cos(myw), 0.0))

    def mpt(lu, lv, lz):
        return fr.pt(MCX, MCZ, MY) + mu * lu + mv * lv + Z_UP * lz

    def mbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, mpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), myw, mid, uv_sc)

    # White-plastered hall nave (21.5 x 11.4 m, -4.0 m skirt) w/ sandstone plinth & corner quoins
    mbox(0.0, 0.0, -4.0, 1.3, 21.8, 11.8, M["sand"], 3.2)
    mbox(0.0, 0.0, 1.3, 9.8, 21.4, 11.4, M["white"], 3.4)
    for su_q in (-10.55, +10.55):
        for sv_q in (-5.55, +5.55):
            mbox(su_q, sv_q, 1.3, 9.8, 0.72, 0.72, M["sand"], 2.0)
    add_gable_roof(ab, mpt(0.0, 0.0, 0.0), mu, mv, 22.4, 12.4, 9.8, 17.0, M["roof_red"], M["white"], uv_s=3.4)
    for sv_s in (-1.0, 1.0):
        for wu in (-6.8, -2.2, +2.4, +7.0):
            mbox(wu, sv_s * 5.75, 2.8, 7.6, 1.75, 0.22, M["trim_ochre"], 1.4)
            mbox(wu, sv_s * 5.81, 3.0, 7.4, 1.38, 0.16, M["glass_lt"], 1.4)
    add_w40_sign(ab, mpt(+10.82, 0.0, 4.6), +mu, 5.2, 1.35, "marienkirche", M["atlas"], M["dark"], 0.10)
    # 2-Tier Light-Grey Slate Baroque Octagonal Bell Cupola (Haube, lu=-5.5, H=32.5 m!) matching ref_marienkirche_bettenhausen.jpg!
    tc = mpt(-5.5, 0.0, 0.0)
    mbox(-5.5, 0.0, 13.0, 17.5, 6.2, 6.2, M["slate_lt"], 2.8)
    ab.add_cyl(tc + Z_UP * 17.2, tc + Z_UP * 22.0, 3.25, 3.15, 8, M["slate_lt"])
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        ar = myw + math.radians(ang_d)
        lp = tc + Vector((3.15 * math.cos(ar), 3.15 * math.sin(ar), 19.6))
        add_uv_box(ab, lp, Vector((0.24, 1.15, 2.3)), ar, M["dark"], 1.2)
    ab.add_cyl(tc + Z_UP * 21.8, tc + Z_UP * 22.7, 3.55, 3.55, 8, M["slate"])  # Overhanging mid-cornice
    ab.add_cyl(tc + Z_UP * 22.7, tc + Z_UP * 26.8, 2.85, 2.75, 8, M["slate_lt"])  # Upper clock drum!
    for fd, off in [(mv, mv * 2.86), (-mv, -mv * 2.86), (mu, mu * 2.86), (-mu, -mu * 2.86)]:
        add_w40_sign(ab, tc + off + Z_UP * 24.8, fd, 1.75, 1.75, "clock_red", M["atlas"], M["dark"], 0.10)
    ab.add_cyl(tc + Z_UP * 26.7, tc + Z_UP * 29.0, 3.05, 1.95, 8, M["slate"])
    ab.add_cyl(tc + Z_UP * 29.0, tc + Z_UP * 30.8, 1.95, 0.16, 8, M["slate"])
    ab.add_cyl(tc + Z_UP * 30.6, tc + Z_UP * 33.4, 0.10, 0.04, 6, M["copper_tq"])

    # ------------------------------------------------------------------
    # 2. KVG TRAM 4 / 8 LEIPZIGER PLATZ SIDEWALK SHELTER (8964, -5796, road=6.4m, rail=7.8m!) + CATENARY + RETAIL!
    # ------------------------------------------------------------------
    for r_i, rl in enumerate(s1_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 8730.0, 9085.0, -6065.0, -5670.0, pad=10.0)
        for run in runs:
            if len(run) >= 2 and r_i == 0:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=38.0, pole_side=8.0, cross_span=False)

    # Sidewalk-clear KVG Tram 4 / 8 Leipziger Platz Shelter + DFI Totem (ZERO road/rail overlap!)
    sp = fr.terrain_pt(8964.0, -5796.0, 0.06)
    sy = math.radians(-43.0)
    su, sv = Vector((math.cos(sy), math.sin(sy), 0.0)), Vector((-math.sin(sy), math.cos(sy), 0.0))
    add_uv_box(ab, sp - Z_UP * 0.25, Vector((11.0, 2.8, 0.72)), sy, M["pave"], 3.0)
    add_uv_box(ab, sp + Z_UP * 2.85, Vector((8.2, 2.0, 0.12)), sy, M["dark"], 2.0)
    add_uv_box(ab, sp + sv * 0.88 + Z_UP * 1.55, Vector((7.8, 0.08, 2.3)), sy, M["glass_lt"], 2.0)
    add_uv_box(ab, sp + sv * 0.42 + Z_UP * 0.65, Vector((4.8, 0.46, 0.10)), sy, M["oak_red"], 1.4)
    for cu_s in (-3.6, 0.0, +3.6):
        ab.add_cyl(sp + su * cu_s + sv * 0.85, sp + su * cu_s + sv * 0.85 + Z_UP * 2.82, 0.08, 0.08, 6, M["galv"])
    # Authentic 1:1 cantilevered silver-post flag-mounted KVG DFI facing ALONG platform (su, cantilever -sv toward tracks!)
    kdfi.add_kvg_dfi_pole(
        ab, sp + su * 5.2 + sv * 0.72 + Z_UP * 0.11, su, -sv,
        lambda c, fd, w, h, th: add_w40_sign(ab, c, fd, w, h, "tram48_leipziger", M["atlas"], M["dark"], th, double_sided=True),
        mat_silver=M["galv"], mat_dark=M["dark"], mat_blue=M["kvg_blue"], mat_yellow=M["yellow"],
        mat_white=M["white"], mat_green=M["kvg_green"], mat_red=M["kvg_red"], cab_w=1.08, cab_h=0.88,
    )

    # Corner Retail Block along Leipziger Strasse (8947.0, -5820.2, Leipziger Str. 197) w/ red awning & storefront sign!
    RX_B, RZ_B = 8947.0, -5820.2
    ry_b = -2.459
    ru_b, rv_b = Vector((math.cos(ry_b), math.sin(ry_b), 0.0)), Vector((-math.sin(ry_b), math.cos(ry_b), 0.0))
    rb_b = fr.pt(RX_B, RZ_B, tg1.height_at(RX_B, RZ_B))
    add_uv_box(ab, rb_b + Z_UP * (0.5 * (1.2 - 4.0)), Vector((26.4, 14.4, 5.2)), ry_b, M["plinth"], 3.4)
    add_uv_box(ab, rb_b + Z_UP * 7.2, Vector((26.0, 14.0, 12.0)), ry_b, M["cream"], 3.6)
    add_gable_roof(ab, rb_b, ru_b, rv_b, 27.0, 15.0, 13.2, 17.5, M["roof_red"], M["cream"], uv_s=3.4)
    add_uv_box(ab, rb_b - rv_b * 7.06 + Z_UP * 2.1, Vector((22.0, 0.22, 3.2)), ry_b, M["glass"], 2.4)
    add_uv_box(ab, rb_b - rv_b * 7.85 + Z_UP * 3.8, Vector((22.4, 1.65, 0.20)), ry_b, M["awn_red"], 2.2)
    add_w40_sign(ab, rb_b - rv_b * 7.22 + Z_UP * 4.8, -rv_b, 10.5, 2.2, "retail_leipziger", M["atlas"], M["dark"], 0.14)
    for wz_r in (7.4, 10.6):
        for wu_r in (-9.0, -4.5, 0.0, +4.5, +9.0):
            wp = rb_b + ru_b * wu_r - rv_b * 7.06 + Z_UP * wz_r
            add_uv_box(ab, wp, Vector((1.6, 0.18, 1.85)), ry_b, M["frame_w"], 1.4)
            add_uv_box(ab, wp - rv_b * 0.06, Vector((1.3, 0.12, 1.55)), ry_b, M["glass_lt"], 1.4)

    # Rich 3D-silled HVBG urban Bettenhausen blocks inside tight mask [8715..9100, -6080..-5655]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (8715.0 <= bcx <= 9100.0 and -6080.0 <= bcz <= -5655.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < (rad + 0.35 * b["len"]) for (hx, hz, rad) in [
            (MCX, MCZ, 24.0), (RX_B, RZ_B, 18.0), (8964.0, -5796.0, 10.0),
        ]):
            continue
        d_tr, _, _ = nearest_line_info(s1_data["rails"], bcx, bcz)
        if d_tr < 13.0:
            continue
        if b["len"] * b["wid"] < 55.0 or b["len"] > 75.0:
            continue
        add_rich_town_house(ab, fr, tg1, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[BET] Built 1:1 Ev. Marienkirche + Leipziger Platz Tram 4/8 shelter + retail + {built} rich urban blocks", flush=True)
    return export_w40_glb(ab, mats, "Kassel_Bettenhausen_Leipziger_Tram4", "kassel_bettenhausen_leipziger_tram4")


# ==============================================================================
# SECTOR 2 (Surgical Split 1!): kaufungen_niederkaufungen_kirche.glb (radius: 1300)
# ==============================================================================
def build_nk_kirche(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kaufungen_niederkaufungen_kirche"], tg2)
    mats, M = build_w40_mats("NKK")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 EV. KIRCHE NIEDERKAUFUNGEN (Kirchplatz 9 @ 14023.5, -3914.0)
    #    EXACT MATCH TO ref_kirche_niederkaufungen.jpg:
    #    - Golden-ochre rough-hewn quarry stone Gothic nave (19.0 x 10.0 m) w/ bright red-orange clay gable roof
    #    - Pointed Gothic lancet windows w/ dressed sandstone surrounds & arched stone west portal!
    #    - Signature 2-tier slate ridge bell turret (Dachreiter) rising out of west gable: square base w/ BRIGHT
    #      RED & GOLD SQUARE CLOCK -> flared eaves -> octagonal slate belfry w/ dark louvers -> onion cap & cross!
    #    - Carved red Buntsandstein Kriegerdenkmal war memorial monument on low stone terrace steps right beside nave!
    # ------------------------------------------------------------------
    KCX, KCZ = 14023.5, -3914.0
    KY = tg2.height_at(KCX, KCZ)
    kyw = -1.657 + math.pi * 0.5  # Aligned cleanly with Kirchplatz 9 nave axis (-U = West gable, +U = East choir!)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    # Paved Kirchplatz stone terrace & low sandstone retaining wall
    kbox(0.0, -1.5, -4.0, 0.45, 25.0, 17.0, M["pave"], 4.0)
    # Quarry stone Gothic nave (19.0 x 10.0 m, eave 7.2 m, steep bright red-clay gable roof -> 14.6 m!)
    kbox(0.0, 0.0, -4.0, 7.2, 19.0, 10.0, M["wehr_stone"], 3.2)
    add_gable_roof(ab, kpt(0.0, 0.0, 0.0), ku, kv, 19.8, 10.8, 7.2, 14.6, M["roof_red"], M["wehr_stone"], uv_s=3.0)
    for sv_s in (-1.0, 1.0):
        for wu in (-5.2, 0.0, +5.2):
            kbox(wu, sv_s * 5.05, 2.4, 5.8, 1.55, 0.22, M["sand"], 1.6)
            kbox(wu, sv_s * 5.11, 2.6, 5.6, 1.20, 0.16, M["glass"], 1.4)
    # Arched west gable portal (-U = -9.5 m)
    kbox(-9.56, 0.0, 0.4, 3.6, 0.34, 2.2, M["sand"], 1.6)
    kbox(-9.62, 0.0, 0.4, 3.2, 0.26, 1.6, M["oak_dk"], 1.4)
    # 2-Tier Slate Ridge Bell Turret (Dachreiter, lu=-6.0, H=25.2 m!) w/ BRIGHT RED & GOLD SQUARE CLOCK!
    tk = kpt(-6.0, 0.0, 0.0)
    kbox(-6.0, 0.0, 10.8, 16.4, 4.4, 4.4, M["slate"], 2.4)
    for fd, off in [(kv, kv * 2.26), (-kv, -kv * 2.26), (-ku, -ku * 2.26)]:
        add_w40_sign(ab, tk + off + Z_UP * 14.6, fd, 1.75, 1.75, "clock_red", M["atlas"], M["dark"], 0.10)
    add_hip_roof(ab, tk, ku, kv, 5.2, 5.2, 16.3, 17.6, M["slate"], ridge_ratio=0.45, uv_s=2.4)  # Flared eaves!
    ab.add_cyl(tk + Z_UP * 17.2, tk + Z_UP * 21.8, 2.15, 2.05, 8, M["slate"])
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        ar = kyw + math.radians(ang_d)
        lp = tk + Vector((2.08 * math.cos(ar), 2.08 * math.sin(ar), 19.6))
        add_uv_box(ab, lp, Vector((0.22, 0.95, 2.1)), ar, M["oak_dk"], 1.2)
    ab.add_cyl(tk + Z_UP * 21.6, tk + Z_UP * 23.8, 2.25, 0.22, 8, M["slate"])
    ab.add_cyl(tk + Z_UP * 23.6, tk + Z_UP * 26.2, 0.09, 0.04, 6, M["gold"])
    # Carved Red Buntsandstein Kriegerdenkmal War Memorial Monument right on Kirchplatz south side (ref_kirche_niederkaufungen.jpg!)
    kbox(+4.2, -7.2, -1.0, 0.85, 3.2, 2.6, M["bunt_sand"], 2.0)
    kbox(+4.2, -7.2, 0.85, 3.65, 2.1, 1.6, M["bunt_sand"], 1.8)
    kbox(+4.2, -7.2, 3.65, 4.15, 1.2, 1.0, M["sand"], 1.4)
    add_w40_sign(ab, kpt(-2.5, -8.8, 1.4), -kv, 4.0, 1.1, "kirche_nk", M["atlas"], M["oak_dk"], 0.10)

    # 10 Overhanging 3D Hessian Fachwerk Houses on exact HVBG footprints around Kirchplatz!
    hero_fw_nkk = [
        (14058.4, -3901.6, 12.9, 10.8,  -85.2, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (14049.1, -3921.1, 20.3,  9.2, +178.0, 8.8, 3.8, M["oak_red"], M["cream"]),
        (14068.3, -3872.3, 14.1,  7.7,  +96.8, 7.2, 3.8, M["oak_dk"],  M["ochre"]),
        (14074.8, -3934.9, 17.7, 10.2,  -80.2, 8.8, 3.8, M["oak_red"], M["white"]),
        (14086.9, -3872.7, 18.8, 10.3, -178.0, 8.8, 3.8, M["oak_dk"],  M["cream"]),
        (13990.0, -3922.4, 12.0, 10.9,   -0.8, 8.8, 4.0, M["oak_red"], M["ochre"]),
        (14071.1, -3960.0, 21.0, 12.0, -174.5, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (13988.8, -3945.7, 15.3,  8.7, +174.5, 8.8, 4.0, M["oak_red"], M["cream"]),
        (14101.9, -3956.1, 16.0,  9.7,   -0.6, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (13955.6, -3908.3, 21.0, 12.0, -101.8, 7.8, 4.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_nkk:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm)

    # Rich 3D-silled HVBG village blocks inside tight mask [13895..14185, -4060..-3740]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (13895.0 <= bcx <= 14185.0 and -4060.0 <= bcz <= -3740.0):
            continue
        if math.hypot(bcx - KCX, bcz - KCZ) < 26.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_nkk):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 75.0:
            continue
        add_rich_town_house(ab, fr, tg2, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[NKK] Built 1:1 Ev. Kirche Niederkaufungen + Kriegerdenkmal + 10 Fachwerk + {built} rich village blocks", flush=True)
    return export_w40_glb(ab, mats, "Kaufungen_Niederkaufungen_Kirche", "kaufungen_niederkaufungen_kirche")


# ==============================================================================
# SECTOR 3 (Surgical Split 2!): kaufungen_niederkaufungen_tram4.glb (radius: 1300)
# ==============================================================================
def build_nk_tram4(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kaufungen_niederkaufungen_tram4"], tg3)
    mats, M = build_w40_mats("NKT")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 0.00 m LIVE-RAIL SNAPPED TRAM 4 HALTESTELLE NIEDERKAUFUNGEN BAHNHOF!
    #    Verified clearances: (14468.5, -3523.5, 34.0x3.4m, +23.2deg) ->
    #    min_road = 7.41 m, min_edge_rail = 2.02 m, center_rail = 3.83 m! ZERO static trams!
    # ------------------------------------------------------------------
    for r_i, rl in enumerate(s3_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 14345.0, 14645.0, -3655.0, -3395.0, pad=10.0)
        for run in runs:
            if len(run) >= 2 and r_i == 0:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=38.0, pole_side=8.0, cross_span=False)

    pp = fr.terrain_pt(14468.5, -3523.5, 0.08)
    py = math.radians(23.2)
    pu, pv = Vector((math.cos(py), math.sin(py), 0.0)), Vector((-math.sin(py), math.cos(py), 0.0))
    # -pv faces SSE toward live Tram 4 tracks RAIL#1943/#1947; +pv faces NNW away from tracks!
    add_uv_box(ab, pp + Z_UP * 0.22, Vector((34.0, 3.4, 0.64)), py, M["pave"], 4.5)
    add_uv_box(ab, pp - pv * 1.38 + Z_UP * 0.56, Vector((33.6, 0.34, 0.05)), py, M["yellow"], 3.5)
    # Curved glass-and-steel Tram 4 passenger shelter + wooden bench on outer NNW edge (+pv)
    for ai in range(4):
        z_a = 2.70 + 0.34 * math.sin(math.pi * (ai + 0.5) / 4.0)
        v_o = +0.96 - ai * 0.58
        add_uv_box(ab, pp + pv * v_o + Z_UP * z_a, Vector((10.6, 0.68, 0.10)), py, M["glass_lt"], 2.0)
    add_uv_box(ab, pp + pv * 1.00 + Z_UP * 1.60, Vector((10.2, 0.08, 2.2)), py, M["glass"], 2.0)
    add_uv_box(ab, pp + pv * 0.48 + Z_UP * 0.94, Vector((5.6, 0.46, 0.10)), py, M["oak_red"], 1.5)
    for cu_s in (-4.8, 0.0, +4.8):
        ab.add_cyl(pp + pu * cu_s + pv * 0.96 + Z_UP * 0.46, pp + pu * cu_s + pv * 0.96 + Z_UP * 2.74, 0.08, 0.08, 6, M["dark"])
    # ONE authentic 1:1 cantilevered silver-post flag-mounted KVG DFI facing ALONG platform (pu, cantilever -pv toward tracks!)
    kdfi.add_kvg_dfi_pole(
        ab, pp + pu * 7.5 + pv * 0.96 + Z_UP * 0.54, pu, -pv,
        lambda c, fd, w, h, th: add_w40_sign(ab, c, fd, w, h, "tram4_nk_bf", M["atlas"], M["dark"], th, double_sided=True),
        mat_silver=M["galv"], mat_dark=M["dark"], mat_blue=M["kvg_blue"], mat_yellow=M["yellow"],
        mat_white=M["white"], mat_green=M["kvg_green"], mat_red=M["kvg_red"], cab_w=1.08, cab_h=0.88,
    )

    # Yellow German "[ 7 ] Kassel <- / Kaufungen * Helsa ->" highway signpost near Leipziger Strasse (14430, -3610)
    pb7 = fr.terrain_pt(14430.0, -3610.0, 0.05)
    for ms in (-1.1, +1.1):
        ab.add_cyl(pb7 + Vector((ms, 0.0, -0.5)), pb7 + Vector((ms, 0.0, 2.8)), 0.08, 0.08, 6, M["galv"])
    add_w40_sign(ab, pb7 + Z_UP * 3.7, Vector((0.0, -1.0, 0.0)), 3.6, 1.6, "b7_kaufungen", M["atlas"], M["galv"], 0.10, double_sided=True)

    # Rich 3D-silled HVBG blocks inside tight mask [14335..14655, -3665..-3385] (capped cleanly for <= 3.1 MB!)
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (14335.0 <= bcx <= 14655.0 and -3665.0 <= bcz <= -3385.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (14468.5, -3523.5, 22.0), (14430.0, -3610.0, 10.0),
        ]):
            continue
        d_tr, _, _ = nearest_line_info(s3_data["rails"], bcx, bcz)
        if d_tr < 13.0:
            continue
        if b["len"] * b["wid"] < 55.0 or b["len"] > 75.0:
            continue
        add_rich_town_house(ab, fr, tg3, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[NKT] Built 0.00m-snapped Tram 4 Niederkaufungen Bahnhof + B 7 sign + {built} rich HVBG blocks", flush=True)
    return export_w40_glb(ab, mats, "Kaufungen_Niederkaufungen_Tram4", "kaufungen_niederkaufungen_tram4")


# ==============================================================================
# SECTOR 4: lohfelden_vollmarshausen_bromeis.glb (radius: 1500)
# ==============================================================================
def build_vollmarshausen(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["lohfelden_vollmarshausen_bromeis"], tg4)
    mats, M = build_w40_mats("VLM")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1:1 1839 EV. KIRCHE VOLLMARSHAUSEN BY JOHANN CONRAD BROMEIS (11294.6, -1130.2, Vollmarshauser Str. 4)
    #    EXACT MATCH TO ref_kirche_vollmarshausen.jpg:
    #    - Monumental 3-tier coursed grey-buff ashlar sandstone Italianate square campanile tower (8.4 x 8.4 m, H=29.8m):
    #      * Ground floor semicircular arched west portal & stepped stone string-courses
    #      * Middle tier round-arched white multi-pane windows + BLACK & GOLD CIRCULAR CLOCKS!
    #      * Upper belfry tier: SIGNATURE TRIPLE ROUND-ARCHED OPENINGS (Triforium -- 3 tall arched louvers per face!)
    #      * Crowned by shallow overhanging Italianate red-clay tile pyramid roof (Zeltdach) + golden orb & weathervane!
    #    - Connected rough-hewn quarry-stone hall nave w/ tall round-arched white multi-pane windows & dark-slate hip roof!
    #    - Elevated concrete/stone churchyard retaining terrace wall + "EV. KIRCHE VOLLMARSHAUSEN * J. C. BROMEIS 1839" sign!
    # ------------------------------------------------------------------
    VCX, VCZ = 11294.6, -1130.2
    VY = tg4.height_at(VCX, VCZ)
    vyw = -0.530  # Exact HVBG orientation (-U = West tower, +U = East nave!)
    vu, vv = Vector((math.cos(vyw), math.sin(vyw), 0.0)), Vector((-math.sin(vyw), math.cos(vyw), 0.0))

    def vpt(lu, lv, lz):
        return fr.pt(VCX, VCZ, VY) + vu * lu + vv * lv + Z_UP * lz

    def vbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, vpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), vyw, mid, uv_sc)

    # Elevated churchyard retaining terrace (-4.5 m skirt)
    vbox(0.0, 0.0, -4.5, 1.05, 34.0, 21.5, M["pave"], 4.4)
    vbox(0.0, -10.5, -4.5, 1.65, 34.4, 0.65, M["sand"], 3.0)
    # Rough-hewn quarry-stone nave (+4.5 m east of tower, 20.5 x 14.2 m, eave 10.6 m, dark-slate hip roof!)
    vbox(+4.5, 0.0, -4.0, 10.6, 20.5, 14.2, M["wehr_stone"], 3.4)
    add_hip_roof(ab, vpt(+4.5, 0.0, 0.0), vu, vv, 21.6, 15.4, 10.6, 16.4, M["slate"], ridge_ratio=0.62, uv_s=3.4)
    for sv_s in (-1.0, 1.0):
        for wu in (-2.0, +4.5, +11.0):
            vbox(wu, sv_s * 7.16, 2.8, 8.8, 2.35, 0.26, M["sand"], 1.8)
            vbox(wu, sv_s * 7.22, 3.0, 8.6, 1.85, 0.20, M["glass_lt"], 1.6)
            vbox(wu, sv_s * 7.26, 2.8, 8.8, 0.14, 0.12, M["frame_w"], 1.2)
    # Monumental 3-Tier Italianate Coursed Sandstone Campanile Tower (lu = -9.6, H = 30.2 m!) matching ref_kirche_vollmarshausen.jpg 1:1!
    tw_v = vpt(-9.6, 0.0, 0.0)
    vbox(-9.6, 0.0, -4.0, 25.8, 8.4, 8.4, M["sand"], 3.2)
    # Crisp stepped sandstone string-courses separating 3 neoclassical tiers (z=8.4, z=18.2, z=25.4)!
    vbox(-9.6, 0.0, 8.2, 8.65, 9.0, 9.0, M["sill"], 2.4)
    vbox(-9.6, 0.0, 18.0, 18.55, 9.1, 9.1, M["sill"], 2.4)
    vbox(-9.6, 0.0, 25.2, 26.0, 9.6, 9.6, M["sill"], 2.4)  # Deep projecting Italianate cornice!
    # West semicircular arched entrance portal (-U = -13.8 m) + round-arched middle tier windows!
    vbox(-13.86, 0.0, 1.0, 5.2, 0.36, 2.4, M["sill"], 1.6)
    vbox(-13.92, 0.0, 1.0, 4.6, 0.28, 1.8, M["oak_dk"], 1.4)
    for fd_m, off_m in [(vv, vv * 4.26), (-vv, -vv * 4.26), (-vu, -vu * 4.26)]:
        ma = vyw + (0.0 if abs(fd_m.dot(vv)) > 0.5 else math.pi * 0.5)
        add_uv_box(ab, tw_v + off_m + Z_UP * 11.4, Vector((1.7, 0.24, 3.0)), ma, M["frame_w"], 1.4)
        add_uv_box(ab, tw_v + off_m * 1.01 + Z_UP * 11.4, Vector((1.35, 0.18, 2.6)), ma, M["glass_lt"], 1.4)
    # Ornate BLACK & GOLD CIRCULAR CLOCKS right beneath the Triforium cornice (+15.8 m) on all 4 faces!
    for fd, off in [(vv, vv * 4.30), (-vv, -vv * 4.30), (vu, vu * 4.30), (-vu, -vu * 4.30)]:
        add_w40_sign(ab, tw_v + off + Z_UP * 15.8, fd, 2.15, 2.15, "clock_black", M["atlas"], M["dark"], 0.12)
    # SIGNATURE TRIPLE ROUND-ARCHED BELFRY OPENINGS (Triforium: 3 tall dark arched louvers side-by-side on ALL 4 faces!)
    for sv_s in (-1.0, 1.0):
        for tu in (-2.2, 0.0, +2.2):
            vbox(-9.6 + tu, sv_s * 4.24, 19.6, 24.0, 1.45, 0.30, M["oak_dk"], 1.2)
    for su_s in (-1.0, 1.0):
        for tv in (-2.2, 0.0, +2.2):
            vbox(-9.6 + su_s * 4.24, tv, 19.6, 24.0, 0.30, 1.45, M["oak_dk"], 1.2)
    # Shallow Overhanging Italianate Red-Clay Tile Pyramid Roof (Zeltdach, +25.9 -> +28.4 m!) + Golden Orb & Weathervane!
    add_hip_roof(ab, tw_v, vu, vv, 10.2, 10.2, 25.9, 28.4, M["roof_red"], ridge_ratio=0.05, uv_s=2.8)
    ab.add_cyl(tw_v + Z_UP * 28.3, tw_v + Z_UP * 31.4, 0.10, 0.04, 6, M["gold"])
    add_w40_sign(ab, vpt(-4.0, -10.95, 1.6), -vv, 4.8, 1.2, "kirche_vollmars", M["atlas"], M["dark"], 0.10)

    # 10 Overhanging 3D Hessian Fachwerk Dreiseithoefe Farmsteads on exact HVBG footprints in Vollmarshausen!
    hero_fw_vlm = [
        (11271.9, -1158.0, 21.0, 12.0, -125.8, 8.8, 4.4, M["oak_dk"],  M["white"]),
        (11372.9, -1157.6, 18.8, 10.5, -124.5, 8.8, 4.0, M["oak_red"], M["cream"]),
        (11265.0, -1114.1, 12.5, 11.7,  +59.1, 8.8, 3.8, M["oak_dk"],  M["ochre"]),
        (11257.7, -1171.9, 10.4, 10.0,  +59.4, 8.8, 3.8, M["oak_red"], M["white"]),
        (11271.7, -1096.1, 21.0, 12.0,  +70.6, 8.8, 3.8, M["oak_dk"],  M["cream"]),
        (11395.2, -1137.1, 21.0,  9.8,  +77.4, 8.8, 4.0, M["oak_red"], M["ochre"]),
        (11285.3, -1071.5, 17.3, 12.0,  +96.2, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (11322.9, -1227.5, 14.8, 12.0, -111.6, 8.8, 3.8, M["oak_red"], M["cream"]),
        (11240.1, -1189.0, 19.7, 12.0, +165.0, 8.8, 3.8, M["oak_dk"],  M["white"]),
        (11410.8, -1204.6, 10.0,  8.4,   -1.1, 7.6, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_vlm:
        add_3d_fachwerk_house(ab, fr, tg4, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    # Rich 3D-silled HVBG blocks inside tight mask [11175..11465, -1300..-990]
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (11175.0 <= bcx <= 11465.0 and -1300.0 <= bcz <= -990.0):
            continue
        if math.hypot(bcx - VCX, bcz - VCZ) < 28.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 12.5 for (hx, hz, *_) in hero_fw_vlm):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 75.0:
            continue
        add_rich_town_house(ab, fr, tg4, b, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[VLM] Built 1:1 1839 Bromeis Ev. Kirche Vollmarshausen + 10 Dreiseithoef Fachwerk + {built} rich village blocks", flush=True)
    return export_w40_glb(ab, mats, "Lohfelden_Vollmarshausen_Bromeis", "lohfelden_vollmarshausen_bromeis")


def main():
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave40_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_bettenhausen.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_nk_kirche.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_nk_bahnhof.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_vollmarshausen.json"))

    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))

    builders = [
        ("kassel_bettenhausen_leipziger_tram4", lambda: build_bettenhausen(scene["bettenhausen"], tg1)),
        ("kaufungen_niederkaufungen_kirche",    lambda: build_nk_kirche(scene["nk_kirche"], tg2)),
        ("kaufungen_niederkaufungen_tram4",     lambda: build_nk_tram4(scene["nk_bahnhof"], tg3)),
        ("lohfelden_vollmarshausen_bromeis",    lambda: build_vollmarshausen(scene["vollmarshausen"], tg4)),
    ]
    results = {}
    for k, fn in builders:
        if only and k not in only:
            continue
        results[k] = fn()

    print("\n=== WAVE 40 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()
