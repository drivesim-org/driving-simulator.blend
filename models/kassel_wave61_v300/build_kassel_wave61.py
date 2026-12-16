#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 61 --
Habichtswald Basalt Summits, Upper Weser & Upper Eder:
  1. zierenberg_burghasungen_kloster_1074.glb (radius: 3000 -- 2-AABB masks + clearStruct on 480m mesa!)
       (1:1 1074 Kloster Hasungen Benedictine Abbey Ruins crowning the 480m basalt mesa matching
        ref_kloster_hasungen.jpg: tall surviving medieval Gothic Kirchturmruine stone bell tower w/
        pierced top lancets, abbey basilica ruin walls & apse, Klostermuseum + Burghasungen village!)
  2. wesertal_gieselwerder_weser.glb (radius: 2200 -- clear of live Weser bridge!)
       (1:1 Ev. Christuskirche Gieselwerder, historic 3-story Fachwerk Rathaus & Muehlenplatz +
        Upper Weser half-timbered town core on exact HVBG footprints!)
  3. allendorf_eder_altstadt_viessmann.glb (radius: 2200 -- surgical 2-AABB masks!)
       (1:1 Ev. Kirche Allendorf (Eder) + Upper Eder Fachwerk/slate Altstadt; PLUS 1:1 sleek
        Viessmann Werk 1 Headquarters Campus matching ref_viessmann.jpg: 4-story white/cool-slate
        horizontal ribbon facade, 3 projecting grey stair bays, bold red-orange VIESSMANN roof signs,
        3 tall corporate flags, orange parking bollards & sawtooth manufacturing halls!)
  4. habichtswald_doernberg_579m.glb (radius: 2600 -- tight village mask!)
       (1:1 Ev. Kirche Doernberg fortified stone tower w/ curved 2-tier dark-slate cupola spire +
        Habichtswald Fachwerk village!)
  5. habichtswald_naturparkzentrum_579m.glb (radius: 2800 -- surgical standalone hilltop complex!)
       (1:1 Naturparkzentrum Habichtswald & Bergcafe Alpenpfad on the 579m Hoher Doernberg plateau!)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
ZERO static vehicles/trains, NO groundMask over live roads!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave61_v300"
W56_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave56_v300"
W46_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave46_v300"
W36_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave36_v300"
W22_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave22_v300"
W13_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave13_v300"
IR_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_ring_v300"
CC_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300"
AK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300"
NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
MESSE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300"

TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
W56_TEX = os.path.join(W56_DIR, "textures")
W22_TEX = os.path.join(W22_DIR, "textures")
W13_TEX = os.path.join(W13_DIR, "textures")
CC_TEX = os.path.join(CC_DIR, "textures")
AK_TEX = os.path.join(AK_DIR, "textures")
NZ_TEX = os.path.join(NZ_DIR, "textures")
OUT_BLEND = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

for d in (W46_DIR, W36_DIR, W22_DIR, W13_DIR, IR_DIR, CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import build_kassel_messe as km1
import build_kassel_niederzwehren as knz
import build_kassel_inner_ring as kir
import build_kassel_wave13 as kw13
import build_kassel_wave36 as kw36
import build_kassel_wave46 as kw46

ArchBuilder = km1.ArchBuilder
clear_scene = km1.clear_scene
make_pbr_mat = km1.make_pbr_mat
make_solid_mat = km1.make_solid_mat

TerrainGrid = knz.TerrainGrid
LocalFrame = knz.LocalFrame
add_uv_box = knz.add_uv_box
add_hip_roof = kir.add_hip_roof
add_gable_roof = kir.add_gable_roof
add_3d_fachwerk_house = kw13.add_3d_fachwerk_house
add_rich_town_house = kw36.add_rich_town_house
add_uv_cyl = kw46.add_uv_cyl
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "zierenberg_burghasungen_kloster_1074": (-8760.00,  -7870.00),
    "wesertal_gieselwerder_weser":          (10090.00, -38640.00),
    "allendorf_eder_altstadt_viessmann":    (-50700.00, 24830.00),
    "habichtswald_doernberg_579m":          (-4120.00,  -9920.00),
    "habichtswald_naturparkzentrum_579m":   (-4085.00, -12430.00),
}

# Signage Atlas UV Table (w61_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W61_UV = {
    "kloster_hasungen":  (4/2048,    1 - 240/1024,  1016/2048, 1 - 4/1024),
    "gieselwerder_kir":  (1040/2048, 1 - 240/1024,  1680/2048, 1 - 4/1024),
    "clock_black":       (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "gieselwerder_rat":  (4/2048,    1 - 500/1024,  1016/2048, 1 - 264/1024),
    "allendorf_kirche":  (1040/2048, 1 - 500/1024,  1680/2048, 1 - 264/1024),
    "clock_white":       (1704/2048, 1 - 700/1024,  2040/2048, 1 - 364/1024),
    "viessmann_logo":    (4/2048,    1 - 760/1024,  1016/2048, 1 - 524/1024),
    "doernberg_kirche":  (1040/2048, 1 - 760/1024,  1680/2048, 1 - 524/1024),
    "naturpark_habicht": (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
    "burghasungen_mus":  (1040/2048, 1 - 1016/1024, 1680/2048, 1 - 784/1024),
    "viessmann_flag":    (1704/2048, 1 - 1016/1024, 2040/2048, 1 - 724/1024),
}


def add_w61_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W61_UV[key]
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


def export_w61_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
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
    print(f"[EXPORT-W61] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w61_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("waldeck_slate", make_pbr_mat(f"{prefix}_WaldeckSlate", os.path.join(W56_TEX, "w56_waldeck_slate_wall.jpg"), rough_val=0.72, spec=0.28))
    reg("bunt_sand", make_pbr_mat(f"{prefix}_BuntSand", os.path.join(W22_TEX, "w22_buntsandstein.jpg"), rough_val=0.88, spec=0.16))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("wehr_stone", make_pbr_mat(f"{prefix}_WehrStone", os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w61_sign_atlas.png"), rough_val=0.36, spec=0.42))
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("white", make_solid_mat(f"{prefix}_White", (0.95, 0.96, 0.97), roughness=0.52, spec=0.30))
    reg("viess_grey", make_solid_mat(f"{prefix}_ViessGrey", (0.38, 0.44, 0.49), roughness=0.48, spec=0.34))
    reg("viess_orange", make_solid_mat(f"{prefix}_ViessOrange", (0.93, 0.24, 0.11), roughness=0.40, spec=0.40))
    reg("timber_lt", make_solid_mat(f"{prefix}_TimberLt", (0.58, 0.39, 0.22), roughness=0.76, spec=0.18))
    reg("oak_dk", make_solid_mat(f"{prefix}_OakDark", (0.16, 0.11, 0.08), roughness=0.82, spec=0.14))
    reg("oak_red", make_solid_mat(f"{prefix}_OakRed", (0.48, 0.14, 0.10), roughness=0.78, spec=0.16))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.91, 0.91, 0.89), roughness=0.48, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    reg("gold", make_solid_mat(f"{prefix}_Gold", (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.62, 0.65, 0.68), roughness=0.36, metallic=0.72, spec=0.50))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.14, 0.16, 0.19), roughness=0.46, metallic=0.42, spec=0.38))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    reg("glass_lt", make_solid_mat(f"{prefix}_GlassLt", (0.34, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    M["roof_slate"] = M["slate"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M


# ==============================================================================
# SECTOR 1: zierenberg_burghasungen_kloster_1074.glb (radius: 3000!)
# ==============================================================================
def build_burghasungen(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["zierenberg_burghasungen_kloster_1074"], tg1)
    mats, M = build_w61_mats("BHS")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # MASK A -- 1:1 1074 KLOSTER HASUNGEN BENEDICTINE ABBEY RUIN ON 480m BASALT MESA!
    #   Matched to ref_kloster_hasungen.jpg relief & sat_burghasungen.jpg plateau outline (-8844.4, -7749.0):
    #   - Towering 31m Gothic Kirchturmruine stone bell tower w/ see-through top Gothic lancet belfry openings!
    #   - Excavated Romanesque/Gothic basilica stone ruin walls + semicircular east choir apse + monument plaque!
    #   - Red-clay-roofed Klostermuseum Burghasungen pavilion on exact HVBG (-8793.8, -7774.2)!
    # ------------------------------------------------------------------
    KCX, KCZ = -8844.4, -7749.0
    KY = tg1.height_at(KCX, KCZ)
    kyw = math.radians(+12.0)
    ku, kv = Vector((math.cos(kyw), math.sin(kyw), 0.0)), Vector((-math.sin(kyw), math.cos(kyw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyw, mid, uv_sc)

    # Tall surviving medieval Gothic Kirchturmruine stone bell tower (-14.0m west, 8.6x8.6m, H=31m, -6.5m cliff skirt!)
    kbox(-14.0, 0.0, -6.5, 9.5, 9.2, 9.2, M["wehr_stone"], 3.2)   # Broad fortified basalt-and-sandstone base!
    kbox(-14.0, 0.0, 9.5, 10.1, 9.7, 9.7, M["sand"], 2.6)
    kbox(-14.0, 0.0, 10.1, 22.8, 7.6, 7.6, M["wehr_stone"], 3.2)  # Slender rising tower shaft (ref_kloster_hasungen.jpg!)
    kbox(-14.0, 0.0, 22.8, 23.3, 8.1, 8.1, M["sand"], 2.4)
    # Top Pierced Gothic Belfry Ruin Stage (23.3..29.6m -- 4 sturdy corner piers + center mullions -> paired lancet sky voids!)
    for pu_s in (-3.0, +3.0):
        for pv_s in (-3.0, +3.0):
            kbox(-14.0 + pu_s, pv_s, 23.3, 29.4, 1.55, 1.55, M["wehr_stone"], 2.4)
    for end_s in (-3.1, +3.1):
        kbox(-14.0, end_s, 23.3, 28.8, 0.55, 0.72, M["sand"], 1.8)
        kbox(-14.0 + end_s, 0.0, 23.3, 28.8, 0.72, 0.55, M["sand"], 1.8)
    # Ruined parapet crown ring w/ authentic weathered stepped notches (29.0..31.4m)!
    for pu_s in (-3.0, +3.0):
        kbox(-14.0 + pu_s, 0.0, 28.8, 30.8, 1.15, 7.4, M["wehr_stone"], 2.4)
    for pv_s in (-3.0, +3.0):
        kbox(-14.0, pv_s, 28.8, 30.4, 7.4, 1.15, M["wehr_stone"], 2.4)
    # Recessed arched tower entrance portal + lancet slits
    kbox(-14.0, -4.65, 0.0, 4.2, 2.2, 0.35, M["dark"], 1.4)
    kbox(-14.0, -4.58, 0.0, 4.5, 2.7, 0.25, M["sand"], 1.6)
    for sz in (13.0, 17.5):
        for fv in (-3.86, +3.86):
            kbox(-14.0, fv, sz, sz + 2.4, 0.85, 0.22, M["dark"], 1.2)

    # Excavated 1074 Benedictine Abbey Basilica Ruin Walls (36 x 18m open roofless stone walls!)
    kbox(+8.0, -8.6, -5.5, 4.4, 34.0, 1.25, M["wehr_stone"], 3.2)
    kbox(+8.0, +8.6, -5.5, 3.6, 34.0, 1.25, M["wehr_stone"], 3.2)
    # Ruined buttress piers & broken east sanctuary gable wall (+24.8m)!
    for bu in (-6.0, +2.0, +10.0, +18.0):
        kbox(bu, -9.6, -5.0, 5.2, 1.35, 1.25, M["sand"], 2.4)
        kbox(bu, +9.6, -5.0, 4.2, 1.35, 1.25, M["sand"], 2.4)
    kbox(+25.0, -5.2, -5.5, 8.8, 1.45, 7.2, M["wehr_stone"], 3.0)
    kbox(+25.0, +5.2, -5.5, 7.4, 1.45, 7.2, M["wehr_stone"], 3.0)
    # Semicircular ruined east choir apse (+28.5m)
    add_uv_cyl(ab, kpt(+27.8, 0.0, -5.5), kpt(+27.8, 0.0, 4.6), 5.4, 5.4, 10, M["wehr_stone"], 3.0)
    # Stone Commemorative Monument Wall w/ "KLOSTER HASUNGEN * 1074" bronze plaque!
    kbox(-4.0, -14.5, -3.5, 3.4, 7.8, 1.35, M["wehr_stone"], 2.4)
    add_w61_sign(ab, kpt(-4.0, -15.25, 2.0), -kv, 6.4, 1.60, "kloster_hasungen", M["atlas"], M["oak_dk"], 0.12)

    # Klostermuseum Burghasungen Pavilion @ exact HVBG (-8793.8, -7774.2)!
    mp = fr.terrain_pt(-8793.8, -7774.2, 0.0)
    myw = math.radians(+173.9)
    mu, mv = Vector((math.cos(myw), math.sin(myw), 0.0)), Vector((-math.sin(myw), math.cos(myw), 0.0))
    add_uv_box(ab, mp + Z_UP * 1.2, Vector((12.0, 8.5, 9.0)), myw, M["cream"], 3.2)
    add_hip_roof(ab, mp, mu, mv, 13.0, 9.5, 5.7, 9.2, M["roof_red"], ridge_ratio=0.55, uv_s=3.0)
    add_w61_sign(ab, mp - mv * 4.35 + Z_UP * 4.2, -mv, 4.8, 1.25, "burghasungen_mus", M["atlas"], M["oak_dk"], 0.10)

    # ------------------------------------------------------------------
    # MASK B -- BURGHASUNGEN HISTORIC VILLAGE CORE ([-8815..-8565, -8075..-7820])
    # ------------------------------------------------------------------
    hero_fw_bh = [
        (-8695.2, -7944.6, 19.5, 11.8, +145.4, 9.4, 4.6, M["oak_dk"],  M["white"]),
        (-8678.3, -7869.8, 19.5, 11.8, +110.2, 9.4, 3.8, M["oak_red"], M["cream"]),
        (-8675.8, -8060.0, 19.0, 11.6,  +45.9, 9.4, 3.8, M["oak_dk"],  M["ochre"]),
        (-8788.8, -7989.9, 19.5, 11.6,  +21.9, 9.2, 3.8, M["oak_red"], M["white"]),
        (-8705.8, -7995.2, 19.0, 11.5, +121.6, 9.0, 4.4, M["oak_dk"],  M["cream"]),
        (-8636.2, -8062.4, 19.0, 11.6,  +16.3, 9.2, 3.8, M["oak_red"], M["ochre"]),
        (-8634.0, -7838.5, 18.5, 11.5,  -90.5, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (-8699.6, -7838.5, 18.5, 11.5,  +99.1, 9.2, 3.8, M["oak_red"], M["cream"]),
        (-8709.4, -8037.7, 19.0, 11.5, -146.6, 9.2, 3.8, M["oak_dk"],  M["white"]),
        (-8747.7, -7926.5, 19.5, 11.0,  -39.9, 9.2, 3.8, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_bh:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s1_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-8815.0 <= bcx <= -8565.0 and -8075.0 <= bcz <= -7820.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_bh):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg1, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[BHS] Built 1:1 1074 Kloster Hasungen (31m Kirchturmruine + abbey walls + Klostermuseum) + 10 Fachwerk + {built} homes", flush=True)
    return export_w61_glb(ab, mats, "Zierenberg_Burghasungen_Kloster_1074", "zierenberg_burghasungen_kloster_1074")


# ==============================================================================
# SECTOR 2: wesertal_gieselwerder_weser.glb (radius: 2200 -- clear of Weser bridge!)
# ==============================================================================
def build_gieselwerder(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["wesertal_gieselwerder_weser"], tg2)
    mats, M = build_w61_mats("GSW")
    ab = ArchBuilder()

    # 1. 1:1 EV. CHRISTUSKIRCHE GIESELWERDER (exact HVBG: 10090.3, -38677.8, yaw_b=-115.4deg!)
    CCX, CCZ = 10090.3, -38677.8
    CY = tg2.height_at(CCX, CCZ)
    cyw = math.radians(-115.4)
    cu, cv = Vector((math.cos(cyw), math.sin(cyw), 0.0)), Vector((-math.sin(cyw), math.cos(cyw), 0.0))

    def cpt(lu, lv, lz):
        return fr.pt(CCX, CCZ, CY) + cu * lu + cv * lv + Z_UP * lz

    def cbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, cpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), cyw, mid, uv_sc)

    cbox(0.0, 0.0, -4.5, 0.9, 34.0, 20.0, M["pave"], 4.4)
    # Weser sandstone Gothic nave (21.0 x 13.4m, bright red-clay steep gable roof!)
    cbox(-2.5, 0.0, -4.5, 10.6, 21.0, 13.4, M["wehr_stone"], 3.2)
    add_gable_roof(ab, cpt(-2.5, 0.0, 0.0), cu, cv, 22.0, 14.4, 10.6, 17.6, M["roof_red"], M["wehr_stone"], uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for bu in (-11.5, -5.5, +0.5, +6.5):
            cbox(bu, sv_s * 7.15, -4.0, 9.6, 0.95, 1.0, M["sand"], 2.4)
        for wu in (-8.5, -2.5, +3.5):
            cbox(wu, sv_s * 6.76, 2.4, 8.8, 1.75, 0.26, M["sand"], 1.6)
            cbox(wu, sv_s * 6.84, 2.7, 8.5, 1.30, 0.18, M["glass_lt"], 1.4)
    # Square sandstone west tower (+10.5m, 8.4x8.4m, H=34.5m w/ steep 8-sided dark-slate spire!)
    ct = cpt(+10.5, 0.0, 0.0)
    cbox(+10.5, 0.0, -4.5, 19.2, 8.4, 8.4, M["wehr_stone"], 3.2)
    cbox(+10.5, 0.0, 19.0, 19.55, 9.0, 9.0, M["sand"], 2.6)
    for fd, off in [(cu, cu * 4.28), (-cu, -cu * 4.28), (cv, cv * 4.28), (-cv, -cv * 4.28)]:
        add_w61_sign(ab, ct + off + Z_UP * 16.4, fd, 2.0, 2.0, "clock_black", M["atlas"], M["dark"], 0.12)
    add_uv_cyl(ab, ct + Z_UP * 19.4, ct + Z_UP * 23.4, 4.15, 3.85, 8, M["slate"], 2.6)
    add_uv_cyl(ab, ct + Z_UP * 23.3, ct + Z_UP * 34.4, 4.05, 0.16, 8, M["slate"], 2.6)
    ab.add_cyl(ct + Z_UP * 34.1, ct + Z_UP * 37.2, 0.08, 0.04, 6, M["gold"])
    add_w61_sign(ab, cpt(-2.5, -7.05, 1.85), -cv, 4.2, 1.20, "gieselwerder_kir", M["atlas"], M["oak_dk"], 0.12)
    add_w61_sign(ab, cpt(-2.5, +7.05, 1.85), +cv, 4.2, 1.20, "gieselwerder_kir", M["atlas"], M["oak_dk"], 0.12)

    # 2. Historic Upper Weser 3-Story Fachwerk RATHAUS GIESELWERDER & Muehlenplatz (10111.1, -38649.8)!
    add_3d_fachwerk_house(ab, fr, tg2, 10111.1, -38649.8, 22.0, 12.6, math.radians(-105.0), 11.4, 5.2, M, M["oak_dk"], M["cream"], barn_door=False)
    rp = fr.terrain_pt(10111.1, -38649.8, 0.0)
    ryw = math.radians(-105.0)
    rv = Vector((-math.sin(ryw), math.cos(ryw), 0.0))
    # Rathaus roof clock cupola & prominent "RATHAUS GIESELWERDER * MUEHLENPLATZ" sign!
    add_uv_cyl(ab, rp + Z_UP * 15.8, rp + Z_UP * 19.0, 1.55, 1.48, 8, M["slate"], 2.2)
    add_uv_cyl(ab, rp + Z_UP * 18.9, rp + Z_UP * 22.2, 1.72, 0.12, 8, M["slate"], 2.2)
    ab.add_cyl(rp + Z_UP * 22.0, rp + Z_UP * 24.0, 0.06, 0.03, 6, M["gold"])
    add_w61_sign(ab, rp + rv * 6.65 + Z_UP * 4.2, rv, 5.8, 1.40, "gieselwerder_rat", M["atlas"], M["oak_dk"], 0.12)
    add_w61_sign(ab, rp - rv * 6.65 + Z_UP * 4.2, -rv, 5.8, 1.40, "gieselwerder_rat", M["atlas"], M["oak_dk"], 0.12)

    # 3. 10 Overhanging 3D Upper Weser Fachwerk Houses + rich HVBG riverside core!
    hero_fw_gw = [
        (10050.6, -38678.4, 19.5, 11.8, +159.5, 9.6, 4.6, M["oak_dk"],  M["white"]),
        (10057.7, -38696.5, 19.5, 11.8, +160.5, 9.4, 3.8, M["oak_red"], M["cream"]),
        (10081.2, -38716.8, 19.0, 11.6, +143.9, 8.6, 4.5, M["oak_dk"],  M["ochre"]),
        (10039.2, -38619.2, 19.5, 11.8,  -21.7, 9.6, 3.8, M["oak_red"], M["white"]),
        (10118.4, -38600.6, 19.5, 11.8, -103.6, 9.0, 4.6, M["oak_dk"],  M["cream"]),
        (10091.7, -38528.9, 19.0, 11.6, +158.6, 9.2, 3.9, M["oak_red"], M["ochre"]),
        ( 9991.1, -38590.3, 19.5, 11.8,  -88.5, 9.6, 4.0, M["oak_dk"],  M["white"]),
        ( 9958.3, -38594.6, 19.0, 11.6, -105.8, 8.6, 4.6, M["oak_red"], M["cream"]),
        (10199.4, -38645.8, 19.0, 11.6,   -9.6, 9.4, 3.8, M["oak_dk"],  M["white"]),
        (10213.2, -38569.9, 18.5, 11.5,  +67.2, 8.2, 4.6, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_gw:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s2_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (9955.0 <= bcx <= 10220.0 and -38755.0 <= bcz <= -38520.0):
            continue
        if math.hypot(bcx - CCX, bcz - CCZ) < 25.0 or math.hypot(bcx - 10111.1, bcz - (-38649.8)) < 19.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_gw):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg2, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[GSW] Built 1:1 Ev. Christuskirche Gieselwerder + Fachwerk Rathaus + 10 Fachwerk + {built} Weser homes", flush=True)
    return export_w61_glb(ab, mats, "Wesertal_Gieselwerder_Weser", "wesertal_gieselwerder_weser")


# ==============================================================================
# SECTOR 3: allendorf_eder_altstadt_viessmann.glb (radius: 2200 -- 2-AABB masks!)
# ==============================================================================
def build_allendorf_eder(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["allendorf_eder_altstadt_viessmann"], tg3)
    mats, M = build_w61_mats("AED")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # MASK A -- 1:1 EV. KIRCHE ALLENDORF (EDER) & UPPER EDER FACHWERK ALTSTADT!
    #   Exact HVBG (-51028.9, 24711.4, yaw_b=-44.6deg)!
    # ------------------------------------------------------------------
    ECX, ECZ = -51028.9, 24711.4
    EY = tg3.height_at(ECX, ECZ)
    eyw = math.radians(-44.6)
    eu, ev = Vector((math.cos(eyw), math.sin(eyw), 0.0)), Vector((-math.sin(eyw), math.cos(eyw), 0.0))

    def ept(lu, lv, lz):
        return fr.pt(ECX, ECZ, EY) + eu * lu + ev * lv + Z_UP * lz

    def ebox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, ept(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), eyw, mid, uv_sc)

    ebox(0.0, 0.0, -4.5, 1.0, 36.0, 22.0, M["pave"], 4.4)
    ebox(-2.5, 0.0, -4.5, 10.6, 22.0, 13.6, M["wehr_stone"], 3.2)
    add_hip_roof(ab, ept(-2.5, 0.0, 0.0), eu, ev, 23.2, 14.8, 10.6, 18.0, M["slate"], ridge_ratio=0.66, uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for bu in (-11.5, -5.5, +0.5, +6.5):
            ebox(bu, sv_s * 7.25, -4.0, 9.6, 0.95, 1.0, M["sand"], 2.4)
        for wu in (-8.5, -2.5, +3.5):
            ebox(wu, sv_s * 6.86, 2.4, 8.8, 1.75, 0.26, M["sand"], 1.6)
            ebox(wu, sv_s * 6.94, 2.7, 8.5, 1.30, 0.18, M["glass_lt"], 1.4)
    et = ept(+10.5, 0.0, 0.0)
    ebox(+10.5, 0.0, -4.5, 19.2, 8.6, 8.6, M["wehr_stone"], 3.2)
    ebox(+10.5, 0.0, 19.0, 19.55, 9.2, 9.2, M["sand"], 2.6)
    for fd, off in [(eu, eu * 4.38), (-eu, -eu * 4.38), (ev, ev * 4.38), (-ev, -ev * 4.38)]:
        add_w61_sign(ab, et + off + Z_UP * 16.4, fd, 2.1, 2.1, "clock_white", M["atlas"], M["dark"], 0.12)
    add_uv_cyl(ab, et + Z_UP * 19.4, et + Z_UP * 23.4, 4.25, 3.95, 8, M["waldeck_slate"], 2.6)
    add_uv_cyl(ab, et + Z_UP * 23.3, et + Z_UP * 34.6, 4.15, 0.16, 8, M["slate"], 2.6)
    ab.add_cyl(et + Z_UP * 34.3, et + Z_UP * 37.4, 0.08, 0.04, 6, M["gold"])
    add_w61_sign(ab, ept(-2.5, -7.12, 1.85), -ev, 4.4, 1.20, "allendorf_kirche", M["atlas"], M["oak_dk"], 0.12)
    add_w61_sign(ab, ept(-2.5, +7.12, 1.85), +ev, 4.4, 1.20, "allendorf_kirche", M["atlas"], M["oak_dk"], 0.12)

    hero_fw_ae = [
        (-51070.2, 24699.1, 19.0, 11.6,  -43.6, 8.6, 3.8, M["oak_dk"],  M["white"]),
        (-51024.8, 24663.3, 18.5, 11.5, +128.0, 7.6, 4.2, M["oak_red"], M["cream"]),
        (-51071.2, 24651.5, 19.0, 11.6,  -35.2, 7.8, 3.8, M["oak_dk"],  M["waldeck_slate"]),
        (-51075.1, 24797.8, 19.5, 11.8,  -34.1, 9.4, 3.8, M["oak_red"], M["white"]),
        (-50949.9, 24758.1, 19.0, 11.6, +166.1, 8.6, 3.8, M["oak_dk"],  M["ochre"]),
        (-51125.6, 24761.8, 19.0, 11.6, +149.0, 7.8, 3.8, M["oak_red"], M["cream"]),
        (-51095.9, 24777.1, 18.5, 11.4, -122.1, 7.6, 3.8, M["oak_dk"],  M["waldeck_slate"]),
        (-51102.7, 24622.2, 19.5, 11.6,  -35.9, 9.2, 3.8, M["oak_red"], M["white"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_ae:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["white"], M["waldeck_slate"], M["ochre"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s3_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-51185.0 <= bcx <= -50930.0 and 24610.0 <= bcz <= 24850.0):
            continue
        if math.hypot(bcx - ECX, bcz - ECZ) < 26.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_ae):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg3, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    # ------------------------------------------------------------------
    # MASK B -- 1:1 SLEEK VIESSMANN WERK 1 CORPORATE HEADQUARTERS CAMPUS!
    #   EXACT MATCH TO ref_viessmann.jpg & sat_allendorf_eder.jpg:
    #   - Main 168m white & cool-slate-grey 4-story HQ facade (-50580, 25035, yaw_b=+6.9deg!)
    #   - Continuous horizontal recessed glass window ribbons across all 4 stories!
    #   - 3 projecting cool-slate-grey stair/elevator bays (left, center, right)!
    #   - Twin iconic orange-red "VIESSMANN" roof fascia logos + 3 tall fluttering orange-red VIESSMANN flags!
    #   - Row of signature bright orange-red concrete parking bollards + massive sawtooth Werk 1 halls behind!
    # ------------------------------------------------------------------
    VCX, VCZ = -50580.0, 25035.0
    VY = tg3.height_at(VCX, VCZ)
    vyw = math.radians(+6.9)
    vu, vv = Vector((math.cos(vyw), math.sin(vyw), 0.0)), Vector((-math.sin(vyw), math.cos(vyw), 0.0))

    def vpt(lu, lv, lz):
        return fr.pt(VCX, VCZ, VY) + vu * lu + vv * lv + Z_UP * lz

    def vbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=4.0):
        add_uv_box(ab, vpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), vyw, mid, uv_sc)

    # Sleek 4-story white architectural headquarters wing (168 x 24m, H=17.5m, -4.5m foundation skirt!)
    vbox(0.0, 0.0, -4.5, 17.5, 168.0, 24.0, M["white"], 6.0)
    # 4 Continuous recessed horizontal glass window bands along south (-vv) & north (+vv) facades!
    for sv_s in (-1.0, 1.0):
        for wz0, wz1 in ((1.4, 3.6), (5.0, 7.2), (8.6, 10.8), (12.2, 14.4)):
            vbox(0.0, sv_s * 12.12, wz0, wz1, 164.0, 0.30, M["glass_lt"], 4.0)
            vbox(0.0, sv_s * 12.22, wz0 - 0.16, wz0, 164.4, 0.36, M["viess_grey"], 4.0)
    # 3 Iconic Projecting Cool-Slate-Grey Staircase/Elevator Bays (left -80m, center 0m, right +80m, ref_viessmann.jpg!)
    for su_b, bw in ((-78.0, 12.0), (0.0, 18.0), (+78.0, 12.0)):
        vbox(su_b, 0.0, -4.5, 18.2, bw, 25.8, M["viess_grey"], 4.0)
        for sv_s in (-1.0, 1.0):
            for wz0, wz1 in ((1.8, 3.8), (5.4, 7.4), (9.0, 11.0), (12.6, 14.6)):
                vbox(su_b, sv_s * 13.02, wz0, wz1, bw - 2.6, 0.24, M["glass_lt"], 2.4)
    # Twin Bold Orange-Red "VIESSMANN" Corporate Fascia Signs on the white roofline (-40m & +40m, BOTH faces!)
    for sv_s in (-1.0, 1.0):
        for su_s in (-40.0, +40.0):
            add_w61_sign(ab, vpt(su_s, sv_s * 12.26, 16.0), vv * sv_s, 18.0, 2.8, "viessmann_logo", M["atlas"], M["white"], 0.14)
    # 3 Tall Fluttering Bright Orange-Red VIESSMANN Corporate Flagpoles in forecourt (-vv = south approach!)
    for fi, su_f in enumerate((-26.0, -18.0, -10.0)):
        fp = vpt(su_f, -26.0, 0.0)
        ab.add_cyl(fp - Z_UP * 2.0, fp + Z_UP * 13.5, 0.12, 0.08, 6, M["galv"])
        add_w61_sign(ab, fp + vu * 1.15 + Z_UP * 10.6, -vv, 2.2, 4.6, "viessmann_flag", M["atlas"], M["viess_orange"], 0.06, double_sided=True)
    # Signature Row of Bright Orange-Red Concrete Parking Bollards (ref_viessmann.jpg foreground!)
    for su_p in range(-54, 58, 12):
        vbox(su_p, -20.5, -1.5, 1.15, 1.15, 1.15, M["viess_orange"], 1.4)
    # Massive Sawtooth Viessmann Werk 1 Production Halls behind HQ (+vv = north, matching sat_allendorf_eder.jpg!)
    vbox(-28.0, +78.0, -4.5, 14.8, 220.0, 96.0, M["white"], 10.0)
    vbox(-28.0, +78.0, 14.8, 16.0, 221.0, 97.0, M["viess_grey"], 8.0)
    for su_r in range(-110, 110, 28):
        vbox(-28.0 + su_r, +78.0, 16.0, 18.6, 10.0, 90.0, M["glass_lt"], 6.0)  # Sawtooth roof skylight monitors!
    vbox(+185.0, +68.0, -4.5, 13.8, 140.0, 74.0, M["white"], 10.0)
    vbox(+185.0, +68.0, 13.8, 14.9, 141.0, 75.0, M["viess_grey"], 8.0)

    print(f"[AED] Built 1:1 Ev. Kirche Allendorf (Eder) + 8 Fachwerk + {built} homes + 1:1 Viessmann HQ Campus!", flush=True)
    return export_w61_glb(ab, mats, "Allendorf_Eder_Altstadt_Viessmann", "allendorf_eder_altstadt_viessmann")


# ==============================================================================
# SECTOR 4A: habichtswald_doernberg_579m.glb (radius: 2600)
# ==============================================================================
def build_doernberg(s4a_data, tg4a):
    clear_scene()
    fr = LocalFrame(*ANCHORS["habichtswald_doernberg_579m"], tg4a)
    mats, M = build_w61_mats("DRN")
    ab = ArchBuilder()

    # 1:1 EV. KIRCHE DOERNBERG (exact HVBG: -4115.8, -9907.8, tot=35.4m, yaw_b=+7.5deg!)
    # Fortified Habichtswald quarry-stone tower w/ curved 2-tier dark-slate cupola & spire!
    DCX, DCZ = -4115.8, -9907.8
    DY = tg4a.height_at(DCX, DCZ)
    dyw = math.radians(+7.5)
    du, dv = Vector((math.cos(dyw), math.sin(dyw), 0.0)), Vector((-math.sin(dyw), math.cos(dyw), 0.0))

    def dpt(lu, lv, lz):
        return fr.pt(DCX, DCZ, DY) + du * lu + dv * lv + Z_UP * lz

    def dbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, dpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), dyw, mid, uv_sc)

    dbox(0.0, 0.0, -4.5, 1.0, 38.0, 22.0, M["pave"], 4.4)
    dbox(-2.5, 0.0, -4.5, 11.2, 22.5, 13.6, M["wehr_stone"], 3.2)
    add_hip_roof(ab, dpt(-2.5, 0.0, 0.0), du, dv, 23.6, 14.8, 11.2, 18.4, M["roof_red"], ridge_ratio=0.64, uv_s=3.2)
    for sv_s in (-1.0, 1.0):
        for bu in (-12.0, -5.8, +0.4, +6.6):
            dbox(bu, sv_s * 7.25, -4.0, 10.2, 0.95, 1.0, M["sand"], 2.4)
        for wu in (-8.9, -2.7, +3.5):
            dbox(wu, sv_s * 6.86, 2.6, 9.2, 1.75, 0.26, M["sand"], 1.6)
            dbox(wu, sv_s * 6.94, 2.9, 8.9, 1.30, 0.18, M["glass_lt"], 1.4)
    # Fortified Quarry-Stone Tower (+11.0m, 9.2x9.2m) -> Curved 2-Tier Dark-Slate Baroque Welsche Haube Cupola (36.2m)!
    dt = dpt(+11.0, 0.0, 0.0)
    dbox(+11.0, 0.0, -4.5, 18.8, 9.2, 9.2, M["wehr_stone"], 3.2)
    dbox(+11.0, 0.0, 18.6, 19.2, 9.8, 9.8, M["sand"], 2.6)
    for fd, off in [(du, du * 4.68), (-du, -du * 4.68), (dv, dv * 4.68), (-dv, -dv * 4.68)]:
        add_w61_sign(ab, dt + off + Z_UP * 15.8, fd, 2.2, 2.2, "clock_black", M["atlas"], M["dark"], 0.12)
    add_uv_cyl(ab, dt + Z_UP * 19.0, dt + Z_UP * 23.8, 4.9, 3.2, 8, M["slate"], 2.6)  # Curved lower bell hood!
    add_uv_cyl(ab, dt + Z_UP * 23.7, dt + Z_UP * 27.8, 2.8, 2.6, 8, M["slate"], 2.4)  # Octagonal lantern!
    add_uv_cyl(ab, dt + Z_UP * 27.6, dt + Z_UP * 35.8, 3.1, 0.16, 8, M["slate"], 2.4) # Curved upper cupola spire!
    ab.add_cyl(dt + Z_UP * 35.5, dt + Z_UP * 38.6, 0.08, 0.04, 6, M["gold"])
    add_w61_sign(ab, dpt(-2.7, -7.12, 1.85), -dv, 4.4, 1.20, "doernberg_kirche", M["atlas"], M["oak_dk"], 0.12)
    add_w61_sign(ab, dpt(-2.7, +7.12, 1.85), +dv, 4.4, 1.20, "doernberg_kirche", M["atlas"], M["oak_dk"], 0.12)

    hero_fw_dr = [
        (-4059.2,  -9920.5, 19.5, 11.8,  -75.1, 9.6, 3.8, M["oak_dk"],  M["white"]),
        (-4121.7,  -9952.4, 19.5, 11.8, +171.7, 9.6, 3.8, M["oak_red"], M["cream"]),
        (-4102.6,  -9833.5, 19.0, 11.6, +111.5, 8.8, 4.0, M["oak_dk"],  M["ochre"]),
        (-4184.5,  -9880.3, 19.5, 11.8,  -93.2, 9.6, 3.8, M["oak_red"], M["white"]),
        (-4178.7,  -9908.8, 19.5, 11.8,   -1.3, 9.4, 3.8, M["oak_dk"],  M["cream"]),
        (-4234.7,  -9938.3, 19.0, 11.6,  -84.9, 9.0, 3.8, M["oak_red"], M["ochre"]),
        (-4241.9,  -9976.2, 19.5, 11.6,  +26.6, 9.4, 3.8, M["oak_dk"],  M["white"]),
        (-4159.9, -10035.7, 19.5, 11.8,   -0.7, 9.6, 4.6, M["oak_red"], M["cream"]),
        (-4273.1,  -9908.6, 19.0, 11.5, -159.4, 9.2, 4.0, M["oak_dk"],  M["white"]),
        (-3977.2, -10019.3, 19.0, 11.6, +172.8, 7.8, 4.6, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_dr:
        add_3d_fachwerk_house(ab, fr, tg4a, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=True)

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for b in s4a_data["buildings"]:
        bcx, bcz = b["cx"], b["cz"]
        if not (-4275.0 <= bcx <= -3970.0 and -10045.0 <= bcz <= -9810.0):
            continue
        if math.hypot(bcx - DCX, bcz - DCZ) < 25.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 13.0 for (hx, hz, *_) in hero_fw_dr):
            continue
        if b["len"] * b["wid"] < 50.0 or b["len"] > 62.0:
            continue
        b_use = dict(b, yaw=-b["yaw"])
        if b_use["wid"] > 16.0:
            b_use["wid"] = 12.5
            b_use["len"] = min(b_use["len"], 24.0)
        add_rich_town_house(ab, fr, tg4a, b_use, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[DRN] Built 1:1 Ev. Kirche Doernberg (curved 2-tier slate cupola!) + 10 Fachwerk + {built} Habichtswald homes", flush=True)
    return export_w61_glb(ab, mats, "Habichtswald_Doernberg_579m", "habichtswald_doernberg_579m")


# ==============================================================================
# SECTOR 4B (Surgical Standalone Split): habichtswald_naturparkzentrum_579m.glb (radius: 2800!)
# ==============================================================================
def build_naturparkzentrum(s4b_data, tg4b):
    clear_scene()
    fr = LocalFrame(*ANCHORS["habichtswald_naturparkzentrum_579m"], tg4b)
    mats, M = build_w61_mats("NPZ")
    ab = ArchBuilder()

    # Iconic terraced warm-timber & basalt-stone Naturparkzentrum Habichtswald & Bergcafe Alpenpfad
    # perched on the 579m Hoher Doernberg plateau (sat_naturpark.jpg)!
    wings = [
        (-4128.9, -12443.5, 42.0, 14.5, 7.2, 4.6, +128.2),
        (-4040.2, -12408.1, 24.0, 18.0, 7.6, 4.8,  +10.9),
        (-4019.2, -12505.3, 32.0, 14.0, 8.2, 4.4, -169.8),
        (-4048.3, -12494.2, 22.0, 12.5, 7.4, 4.2, +100.2),
    ]
    for (wx, wz, wl, ww, we, wr, wdeg) in wings:
        wp = fr.terrain_pt(wx, wz, 0.0)
        wy = math.radians(wdeg)
        wu, wv = Vector((math.cos(wy), math.sin(wy), 0.0)), Vector((-math.sin(wy), math.cos(wy), 0.0))
        add_uv_box(ab, wp + Z_UP * (-1.5), Vector((wl + 0.6, ww + 0.6, 7.0)), wy, M["wehr_stone"], 3.2)  # Basalt plinth (-5m!)
        add_uv_box(ab, wp + Z_UP * (2.0 + we * 0.5), Vector((wl, ww, we)), wy, M["timber_lt"], 3.4)
        # Exposed alpine timber beams, corner posts, window mullions & recessed panoramic windows!
        for su_c in (-wl * 0.5, +wl * 0.5):
            for sv_c in (-ww * 0.5, +ww * 0.5):
                add_uv_box(ab, wp + wu * su_c + wv * sv_c + Z_UP * (2.0 + we * 0.5), Vector((0.36, 0.36, we + 0.2)), wy, M["oak_dk"], 1.4)
        add_uv_box(ab, wp + Z_UP * (2.0 + we - 0.18), Vector((wl + 0.3, ww + 0.3, 0.32)), wy, M["oak_dk"], 2.0)
        for sv_s in (-1.0, 1.0):
            fy = sv_s * (ww * 0.5 + 0.08)
            add_uv_box(ab, wp + wv * fy + Z_UP * (2.0 + we * 0.50), Vector((wl * 0.78, 0.22, 2.5)), wy, M["frame_w"], 2.0)
            add_uv_box(ab, wp + wv * (fy + sv_s * 0.04) + Z_UP * (2.0 + we * 0.50), Vector((wl * 0.76, 0.18, 2.2)), wy, M["glass_lt"], 2.4)
            n_mul = max(3, int(wl / 4.2))
            for k in range(n_mul + 1):
                mu_x = -wl * 0.38 + (wl * 0.76) * (k / n_mul)
                add_uv_box(ab, wp + wu * mu_x + wv * (fy + sv_s * 0.08) + Z_UP * (2.0 + we * 0.50), Vector((0.18, 0.20, 2.6)), wy, M["oak_dk"], 1.2)
        for su_s in (-1.0, 1.0):
            add_uv_box(ab, wp + wu * (su_s * (wl * 0.5 + 0.08)) + Z_UP * (2.0 + we * 0.50), Vector((0.22, ww * 0.55, 2.4)), wy, M["glass_lt"], 2.0)
            add_uv_box(ab, wp + wu * (su_s * (wl * 0.5 + 0.12)) + Z_UP * (2.0 + we * 0.50), Vector((0.20, 0.20, 2.5)), wy, M["oak_dk"], 1.2)
        add_hip_roof(ab, wp, wu, wv, wl + 2.2, ww + 2.2, 2.0 + we, 2.0 + we + wr, M["roof_red"], ridge_ratio=0.68, uv_s=3.4)

    # Prominent Forest-Green "NATURPARKZENTRUM HABICHTSWALD | HOHER DOERNBERG 579 m" Gateway Monument (posts clear of text!)
    gp = fr.terrain_pt(-4096.0, -12406.0, 0.0)
    for su_s in (-5.05, +5.05):
        add_uv_box(ab, gp + Vector((su_s, 0.0, 1.8)), Vector((0.36, 0.36, 6.4)), 0.0, M["oak_dk"], 1.8)
    add_w61_sign(ab, gp + Z_UP * 3.8, Vector((0.0, -1.0, 0.0)), 9.6, 2.3, "naturpark_habicht", M["atlas"], M["oak_dk"], 0.16, double_sided=True)

    print("[NPZ] Built 1:1 Naturparkzentrum Habichtswald & Bergcafe Alpenpfad on 579m Hoher Doernberg!", flush=True)
    return export_w61_glb(ab, mats, "Habichtswald_Naturparkzentrum_579m", "habichtswald_naturparkzentrum_579m")


def main():
    scene = json.load(open(os.path.join(SCRIPT_DIR, "wave61_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_burghasungen.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_gieselwerder.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_allendorf_eder.json"))
    tg4a = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_doernberg.json"))
    tg4b = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_naturpark.json"))

    results = {}
    results["zierenberg_burghasungen_kloster_1074"] = build_burghasungen(scene["burghasungen"], tg1)
    results["wesertal_gieselwerder_weser"]          = build_gieselwerder(scene["gieselwerder"], tg2)
    results["allendorf_eder_altstadt_viessmann"]    = build_allendorf_eder(scene["allendorf_eder"], tg3)
    results["habichtswald_doernberg_579m"]          = build_doernberg(scene["doernberg"], tg4a)
    results["habichtswald_naturparkzentrum_579m"]   = build_naturparkzentrum(scene["naturpark"], tg4b)

    print("\n=== WAVE 61 EXPORT SUMMARY ===", flush=True)
    for k, (tr, kb) in results.items():
        print(f"  {k:42s}: {tr:6d} tris | {kb/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()
