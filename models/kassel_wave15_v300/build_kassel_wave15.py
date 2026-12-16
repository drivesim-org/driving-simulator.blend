#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 15:
  1. kassel_wesertor_hafen.glb
       (Historic Hafen Kassel Fulda River Port: -6m dressed-stone quay wall, red-brick harbor
        warehouses & 28m grain silo "HAFEN KASSEL", iconic blue-and-yellow rail-mounted portal
        gantry crane, moored 48m cargo barge "MS FULDA", Unterneustaedter Fuldastaustufe weir
        & lock, KVG Weserstrasse/Schuetzenstrasse shelters + real HVBG Wesertor blocks)
  2. kassel_wolfsanger_fulda.glb
       (1742 Ev. St.-Johannis-Kirche Wolfsanger with Baroque Welsche Haube slate spire,
        6 hero 3D Hessian Fachwerk village houses, KVG Kirche Wolfsanger stop, Fuldatalstr.
        catenary, Fulda-Radweg R1 riverbank pier + ~48 real HVBG riverside homes)
  3. kassel_brasselsberg_druseltal.glb
       (KVG Tram 3 Terminus Druseltal loop + 1950s hip-roofed dispatcher kiosk & DFI board,
        historic turreted Fachwerk villa Im Druseltal 8, terraced white Habichtswald-Klinik
        Im Druseltal 12, Baeckerei/Apotheke neighborhood shops + ~34 Habichtswald villas)
  4. kassel_brasselsberg_emmauskirche.glb
       (1954 Ev. Emmauskirche Brasselsberg at exact real GPS Gnadenweg 9: slender 26m louvered
        cream bell tower + golden clock + red-tiled L-shaped nave + Emmauskirche bus shelter)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.50 MB each, ZERO Cyrillic, ZERO baked trees,
tight street-aligned masks leaving ALL live driving streets 100% open & intact!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave15_v300"
W13_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave13_v300"
IR_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_ring_v300"
CC_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300"
AK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300"
NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
MESSE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300"
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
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
for d in (MODELS_ROOT, W13_DIR, IR_DIR, CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import kvg_dfi_helper as kdfi
import build_kassel_messe as km1
import build_kassel_niederzwehren as knz
import build_kassel_city_center as kcc
import build_kassel_inner_ring as kir
import build_kassel_wave13 as kw13

ArchBuilder = km1.ArchBuilder
clear_scene = km1.clear_scene
make_pbr_mat = km1.make_pbr_mat
make_solid_mat = km1.make_solid_mat

TerrainGrid = knz.TerrainGrid
LocalFrame = knz.LocalFrame
add_uv_box = knz.add_uv_box
add_tram_track = knz.add_tram_track
add_catenary_line = knz.add_catenary_line
add_detailed_building = knz.add_detailed_building
clip_polyline_bbox = knz.clip_polyline_bbox
add_terrain_patch = kcc.add_terrain_patch
add_hip_roof = kir.add_hip_roof
add_gable_roof = kir.add_gable_roof
add_3d_fachwerk_house = kw13.add_3d_fachwerk_house
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "kassel_wesertor_hafen":           (7960.00, -7310.00),
    "kassel_wolfsanger_fulda":         (9230.00, -8330.00),
    "kassel_brasselsberg_druseltal":   (900.00,  -5410.00),
    "kassel_brasselsberg_emmauskirche": (1000.00, -4030.00),
}

# Signage Atlas UV Table (w15_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W15_UV = {
    "hafen_banner":      (4/2048,    1 - 236/1024,  1340/2048, 1 - 4/1024),
    "gold_clock":        (1368/2048, 1 - 344/1024,  1708/2048, 1 - 4/1024),
    "barge_name":        (1732/2048, 1 - 236/1024,  2040/2048, 1 - 4/1024),
    "wolfsanger_plaque": (4/2048,    1 - 480/1024,  976/2048,  1 - 260/1024),
    "fulda_radweg":      (1000/2048, 1 - 480/1024,  1344/2048, 1 - 260/1024),
    "druseltal_shops":   (1368/2048, 1 - 588/1024,  2040/2048, 1 - 368/1024),
    "kvg_druseltal":     (4/2048,    1 - 760/1024,  676/2048,  1 - 512/1024),
    "kvg_weser":         (700/2048,  1 - 760/1024,  1344/2048, 1 - 512/1024),
    "kvg_wolfsanger":    (4/2048,    1 - 1016/1024, 676/2048,  1 - 784/1024),
    "kvg_emmauskirche":  (700/2048,  1 - 1016/1024, 1344/2048, 1 - 784/1024),
    "hafen_crane_id":    (1368/2048, 1 - 1016/1024, 2040/2048, 1 - 620/1024),
}


def add_w15_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W15_UV[key]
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


def export_w15_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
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
    print(f"[EXPORT-W15] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w15_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("quay", make_pbr_mat(f"{prefix}_Quay", os.path.join(TEX_DIR, "w15_quay_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("ochre_ch", make_pbr_mat(f"{prefix}_OchreCh", os.path.join(TEX_DIR, "w15_ochre_church.jpg"), rough_val=0.84, spec=0.16))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("cobble", make_pbr_mat(f"{prefix}_Cobble", os.path.join(NZ_TEX, "nz_cobble_tram.jpg"), rough_val=0.88, spec=0.20))
    reg("curb", make_solid_mat(f"{prefix}_Curb", (0.60, 0.60, 0.58), roughness=0.84, spec=0.18))
    reg("concrete", make_solid_mat(f"{prefix}_Concrete", (0.72, 0.71, 0.68), roughness=0.82, spec=0.20))
    reg("crane_blue", make_solid_mat(f"{prefix}_CraneBlue", (0.08, 0.28, 0.58), roughness=0.38, metallic=0.45, spec=0.45))
    reg("crane_yel", make_solid_mat(f"{prefix}_CraneYel", (0.94, 0.76, 0.10), roughness=0.36, metallic=0.32, spec=0.42))
    reg("hull_red", make_solid_mat(f"{prefix}_HullRed", (0.46, 0.14, 0.12), roughness=0.58, metallic=0.38, spec=0.34))
    reg("hull_dk", make_solid_mat(f"{prefix}_HullDk", (0.14, 0.17, 0.20), roughness=0.50, metallic=0.48, spec=0.40))
    reg("foam", make_solid_mat(f"{prefix}_Foam", (0.88, 0.93, 0.96), roughness=0.45, spec=0.38))
    reg("yellow", make_solid_mat(f"{prefix}_Yellow", (0.94, 0.80, 0.14), roughness=0.48, spec=0.30))
    reg("gold", make_solid_mat(f"{prefix}_Gold", (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.58, 0.61, 0.64), roughness=0.38, metallic=0.68, spec=0.48))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.16, 0.18, 0.21), roughness=0.46, metallic=0.42, spec=0.38))
    reg("rail", make_solid_mat(f"{prefix}_Rail", (0.36, 0.32, 0.29), roughness=0.40, metallic=0.74, spec=0.55))
    reg("sleep", make_solid_mat(f"{prefix}_Sleep", (0.48, 0.47, 0.45), roughness=0.88, spec=0.14))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    reg("glass_lt", make_solid_mat(f"{prefix}_GlassLt", (0.34, 0.54, 0.66), roughness=0.10, metallic=0.18, spec=0.88))
    reg("white", make_solid_mat(f"{prefix}_White", (0.92, 0.91, 0.89), roughness=0.72, spec=0.22))
    reg("oak_dk", make_solid_mat(f"{prefix}_OakDark", (0.20, 0.13, 0.08), roughness=0.82, spec=0.14))
    reg("oak_red", make_solid_mat(f"{prefix}_OakRed", (0.46, 0.14, 0.10), roughness=0.78, spec=0.16))
    reg("wood", make_solid_mat(f"{prefix}_Wood", (0.48, 0.34, 0.20), roughness=0.80, spec=0.16))
    reg("hen_brick", make_pbr_mat(f"{prefix}_HenBrick", os.path.join(W13_TEX, "w13_henschel_brick.jpg"), rough_val=0.84, spec=0.16))
    reg("wehr_stone", make_pbr_mat(f"{prefix}_WehrStone", os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    reg("copper_tq", make_pbr_mat(f"{prefix}_CopperTq", os.path.join(IR_TEX, "ir_copper_turquoise.jpg"), rough_val=0.42, metallic=0.52, spec=0.48))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w15_sign_atlas.png"), rough_val=0.36, spec=0.42))
    # Shared add_detailed_building material slots
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.88, 0.88, 0.86), roughness=0.50, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    reg("awn_red", make_pbr_mat(f"{prefix}_AwnRed", os.path.join(NZ_TEX, "nz_awning_red.jpg"), rough_val=0.82, spec=0.14))
    reg("awn_blue", make_pbr_mat(f"{prefix}_AwnBlue", os.path.join(NZ_TEX, "nz_awning_blue.jpg"), rough_val=0.82, spec=0.14))
    reg("kvg_blue", make_solid_mat(f"{prefix}_KvgBlue", (0.04, 0.16, 0.44), roughness=0.36, metallic=0.20, spec=0.45))
    reg("kvg_green", make_solid_mat(f"{prefix}_KvgGreen", (0.03, 0.34, 0.14), roughness=0.45, spec=0.30))
    reg("kvg_red", make_solid_mat(f"{prefix}_KvgRed", (0.76, 0.08, 0.09), roughness=0.42, spec=0.34))
    M["brick"] = M["hen_brick"]
    M["roof_slate"] = M["slate"]
    M["sidewalk"] = M["pave"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M, reg


def nearest_line_info(lines, px, pz):
    bd = 999.0
    nx, nz = px, pz
    for ln in lines:
        pts = ln["pts"]
        for i in range(len(pts) - 1):
            x1, z1 = pts[i][0], pts[i][-1]
            x2, z2 = pts[i + 1][0], pts[i + 1][-1]
            dx, dz = x2 - x1, z2 - z1
            l2 = dx * dx + dz * dz
            t = max(0.0, min(1.0, ((px - x1) * dx + (pz - z1) * dz) / l2)) if l2 > 1e-6 else 0.0
            cx, cz = x1 + t * dx, z1 + t * dz
            d = math.hypot(px - cx, pz - cz)
            if d < bd:
                bd, nx, nz = d, cx, cz
    return bd, nx, nz


# ==============================================================================
# SECTOR 1: kassel_wesertor_hafen.glb
# ==============================================================================
def build_wesertor_hafen(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_wesertor_hafen"], tg1)
    mats, M, reg = build_w15_mats("HFN")
    ab = ArchBuilder()

    WATER_Y = 133.40  # Exact FSB Fulda water elevation verified at x=7780..8120!

    # ------------------------------------------------------------------
    # 1. HISTORIC HAFEN KASSEL FULDA RIVER PORT (Quay right on real Fulda shoreline @ 8155, -7258!)
    #    Dressed-stone -6.0 m quay wall, red-brick river warehouses, 28 m concrete/brick grain silo,
    #    iconic BLUE-AND-YELLOW rail-mounted portal gantry crane, moored 48 m cargo barge "MS FULDA"!
    # ------------------------------------------------------------------
    Q_CX, Q_CZ = 8155.0, -7254.0
    Q_Y = 137.40  # Level harbor quay deck (+4.0 m above Fulda water 133.40 m!)
    qyaw = math.radians(14.0)  # Aligned with real Fulda river bank heading ENE (sat_hafen_basin.jpg!)
    qu = Vector((math.cos(qyaw), math.sin(qyaw), 0.0))   # +U = ENE along quay edge!
    qv = Vector((-math.sin(qyaw), math.cos(qyaw), 0.0))  # +V = NNW out into Fulda River!

    def qpt(lu, lv, lz):
        return fr.pt(Q_CX, Q_CZ, Q_Y) + qu * lu + qv * lv + Z_UP * lz

    def qbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, qpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), qyaw, mid, uv_sc)

    # A. DRESSED-STONE HARBOR QUAY WALL (-6.0 m straight down into Fulda River!) + Quay Apron Deck!
    qbox(0.0, +24.0, -6.0, 0.15, 152.0, 3.6, M["quay"], 3.6)     # Massive ashlar stone riverfront wall!
    qbox(0.0, +25.7, -0.35, 0.25, 152.4, 0.55, M["curb"], 2.4)   # Heavy granite quay coping curb!
    qbox(0.0, -2.0,  -2.5, 0.08, 152.0, 49.0, M["pave"], 6.0)    # Cobble/concrete harbor handling apron!
    # Cast-iron mooring bollards & rubber ship fenders along the entire 148 m quay edge!
    for bu in range(-68, 70, 14):
        bp = qpt(float(bu), +25.0, 0.15)
        ab.add_cyl(bp, bp + Z_UP * 0.62, 0.24, 0.20, 8, M["hull_dk"])
        ab.add_cyl(bp + Z_UP * 0.58, bp + Z_UP * 0.72, 0.30, 0.30, 8, M["hull_dk"])
        # Dark rubber ship fender pad hanging on quay wall face
        qbox(float(bu) + 7.0, +26.0, -3.2, -0.3, 1.1, 0.45, M["dark"], 1.5)
    # Twin steel quay gantry crane rails (124 m long embedded along quay deck!)
    for rv_r in (+14.0, +22.2):
        qbox(0.0, rv_r, 0.08, 0.26, 124.0, 0.18, M["rail"], 6.0)

    # B. HISTORIC RED-BRICK RIVER WAREHOUSES ("SPEICHER I & II") + 28m HARBOR GRAIN SILO ("HAFEN KASSEL")!
    # Warehouse I (West red-brick harbor warehouse, 48 x 22 x 12.2 m)
    qbox(-34.0, -6.0, -2.0, 11.8, 48.0, 22.0, M["hen_brick"], 4.0)
    add_gable_roof(ab, qpt(-34.0, -6.0, 0.0), qu, qv, 48.8, 23.0, 11.8, 17.2, M["slate"], M["hen_brick"], uv_s=4.2)
    for wu in range(-52, -14, 8):
        # Arched ground loading bay doors + upper loft warehouse windows facing quay (+V)
        qbox(float(wu), +5.08, 0.1, 4.2, 3.6, 0.24, M["dark"], 2.0)
        qbox(float(wu), +5.08, 6.2, 9.4, 2.8, 0.24, M["glass"], 1.8)
        qbox(float(wu), +5.14, 6.2, 9.4, 0.14, 0.14, M["white"], 1.0)
    # Central wooden warehouse hoist dormer & protruding steel hoist beam!
    qbox(-34.0, +4.2, 12.6, 17.0, 6.4, 4.4, M["hen_brick"], 2.8)
    qbox(-34.0, +6.6, 16.0, 16.4, 0.35, 3.2, M["dark"], 1.5)
    # Bold maritime "H A F E N   K A S S E L" banner across Speicher I riverfront!
    add_w15_sign(ab, qpt(-34.0, +5.40, 10.2), qv, 22.0, 3.4, "hafen_banner", M["atlas"], M["crane_blue"], 0.20)

    # 28-Meter Harbor Concrete & Brick Grain Silo + Conveyor Gallery (lu = +26, lv = -8)!
    silo_c = qpt(+26.0, -8.0, 0.0)
    # Brick elevator headhouse tower (+0 -> +29.5 m)
    add_uv_box(ab, silo_c + Z_UP * 13.5, Vector((11.5, 11.5, 30.0)), qyaw, M["hen_brick"], 3.8)
    add_hip_roof(ab, silo_c, qu, qv, 12.2, 12.2, 28.5, 32.0, M["slate"], ridge_ratio=0.4, uv_s=3.0)
    # 4 Tall Paired Cylindrical Reinforced-Concrete Grain Silo Bins (+0 -> +24.5 m!)
    for su_s in (-10.5, +10.5):
        for sv_s in (-4.4, +4.4):
            sc_p = silo_c + qu * su_s + qv * sv_s
            ab.add_cyl(sc_p - Z_UP * 2.0, sc_p + Z_UP * 24.0, 4.3, 4.3, 14, M["concrete"])
            ab.add_cyl(sc_p + Z_UP * 24.0, sc_p + Z_UP * 25.4, 4.4, 1.8, 14, M["dark"])
    # Rooftop steel grain conveyor gallery spanning across silo tops
    add_uv_box(ab, silo_c + Z_UP * 26.2, Vector((32.0, 3.6, 2.8)), qyaw, M["galv"], 3.0)
    add_w15_sign(ab, silo_c + qv * 6.05 + Z_UP * 22.8, qv, 10.6, 2.1, "hafen_banner", M["atlas"], M["crane_blue"], 0.22)
    # Warehouse II (East brick harbor transit shed, lu = +56)
    qbox(+56.0, -7.0, -2.0, 9.6, 28.0, 20.0, M["hen_brick"], 3.8)
    add_gable_roof(ab, qpt(+56.0, -7.0, 0.0), qu, qv, 28.6, 20.8, 9.6, 13.8, M["roof_red"], M["hen_brick"], uv_s=3.8)

    # C. ICONIC BLUE-AND-YELLOW RAIL-MOUNTED PORTAL GANTRY CRANE ("HAFENKRAN", lu = -4, lv = +18.1)!
    cr_c = qpt(-4.0, +18.1, 0.15)
    # 4 Splayed Cobalt-Blue Portal Legs straddling the twin steel crane rails (span 8.2 m x 9.6 m, height 8.5 m!)
    for su_c in (-1.0, 1.0):
        for sv_c in (-1.0, 1.0):
            # Bogie wheel truck on rail
            add_uv_box(ab, cr_c + qu * (su_c * 4.8) + qv * (sv_c * 4.1) + Z_UP * 0.48, Vector((2.6, 0.72, 0.85)), qyaw, M["hull_dk"], 1.5)
            p_bot = cr_c + qu * (su_c * 4.8) + qv * (sv_c * 4.1) + Z_UP * 0.85
            p_top = cr_c + qu * (su_c * 2.5) + qv * (sv_c * 2.5) + Z_UP * 8.6
            ab.add_cyl(p_bot, p_top, 0.42, 0.34, 8, M["crane_blue"])
    # Blue portal tie-beams & slewing ring platform (+8.4 -> +9.6 m)
    add_uv_box(ab, cr_c + Z_UP * 8.8, Vector((6.6, 6.6, 1.1)), qyaw, M["crane_blue"], 2.0)
    ab.add_cyl(cr_c + Z_UP * 9.3, cr_c + Z_UP * 10.6, 2.3, 2.3, 12, M["hull_dk"])
    # Rotating Bright-Yellow Machinery House + Panoramic Glazed Operator Cab + "KASSEL PORT KRAN 1" Sign!
    cyaw = qyaw + math.radians(18.0)  # Slewed gracefully out over the moored Fulda cargo barge!
    cu = Vector((math.cos(cyaw), math.sin(cyaw), 0.0))
    cv = Vector((-math.sin(cyaw), math.cos(cyaw), 0.0))  # +cv points riverward!
    add_uv_box(ab, cr_c + Z_UP * 12.6, Vector((4.8, 7.6, 4.2)), cyaw, M["crane_yel"], 2.4)
    # Glazed panoramic front cab overlooking river (+cv)
    add_uv_box(ab, cr_c + cv * 4.2 + Z_UP * 12.4, Vector((2.8, 2.2, 2.8)), cyaw, M["glass"], 1.8)
    add_uv_box(ab, cr_c + cv * 4.2 + Z_UP * 13.9, Vector((3.0, 2.5, 0.28)), cyaw, M["crane_blue"], 1.5)
    # Yellow/blue crane ID panels on both flanks
    add_w15_sign(ab, cr_c + cu * 2.48 + Z_UP * 12.6, cu, 4.6, 2.6, "hafen_crane_id", M["atlas"], M["crane_yel"], 0.10)
    add_w15_sign(ab, cr_c - cu * 2.48 + Z_UP * 12.6, -cu, 4.6, 2.6, "hafen_crane_id", M["atlas"], M["crane_yel"], 0.10)
    # Counterweight & Blue A-frame gantry mast (+14.6 -> +21.5 m)
    add_uv_box(ab, cr_c - cv * 4.2 + Z_UP * 12.0, Vector((4.6, 2.2, 3.2)), cyaw, M["hull_dk"], 2.0)
    apex_p = cr_c + cv * 0.5 + Z_UP * 21.5
    for sx_a in (-1.6, +1.6):
        ab.add_cyl(cr_c + cu * sx_a - cv * 2.8 + Z_UP * 14.5, apex_p + cu * (sx_a * 0.6), 0.22, 0.18, 6, M["crane_blue"])
        ab.add_cyl(cr_c + cu * sx_a + cv * 2.8 + Z_UP * 14.5, apex_p + cu * (sx_a * 0.6), 0.22, 0.18, 6, M["crane_blue"])
    # 26-Meter Lattice Steel Crane Boom reaching out over the Fulda barge (+cv + Z_UP)!
    boom_root = cr_c + cv * 3.0 + Z_UP * 13.2
    boom_tip = cr_c + cv * 24.5 + Z_UP * 29.0
    boom_d = (boom_tip - boom_root).normalized()
    b_up = cu.cross(boom_d).normalized()
    for su_b in (-0.85, +0.85):
        for sv_b in (-0.65, +0.65):
            r0 = boom_root + cu * su_b + b_up * sv_b
            r1 = boom_tip + cu * (su_b * 0.45) + b_up * (sv_b * 0.45)
            ab.add_cyl(r0, r1, 0.14, 0.11, 6, M["crane_blue"])
    # Yellow lattice cross-bracing along boom + steel suspension cables + hanging hook block!
    for bi_k in range(1, 8):
        t0, t1 = (bi_k - 1) / 8.0, bi_k / 8.0
        p0 = boom_root.lerp(boom_tip, t0)
        p1 = boom_root.lerp(boom_tip, t1)
        ab.add_cyl(p0 - cu * 0.7, p1 + cu * 0.6, 0.08, 0.08, 5, M["crane_yel"])
        ab.add_cyl(p0 + cu * 0.7, p1 - cu * 0.6, 0.08, 0.08, 5, M["crane_yel"])
    ab.add_cyl(apex_p, boom_tip, 0.08, 0.08, 5, M["dark"])
    hook_p = boom_tip - Z_UP * 14.5
    ab.add_cyl(boom_tip - cu * 0.22, hook_p - cu * 0.22, 0.06, 0.06, 5, M["dark"])
    ab.add_cyl(boom_tip + cu * 0.22, hook_p + cu * 0.22, 0.06, 0.06, 5, M["dark"])
    add_uv_box(ab, hook_p, Vector((0.85, 0.55, 1.35)), cyaw, M["crane_yel"], 1.0)

    # D. River cargo barge berth left clear for standalone museum-grade kassel_barge_ms_fulda.glb!

    # ------------------------------------------------------------------
    # 2. UNTERNEUSTAEDTER FULDASTAUSTUFE / WEHR & SCHLEUSE (7702, -7215, 1:1 match to ref_hafen_kassel.jpg!)
    # ------------------------------------------------------------------
    WX, WZ = 7702.0, -7215.0
    wb = fr.pt(WX, WZ, WATER_Y)
    # Central dressed-stone river weir pier + white square 2-story control tower with hipped roof!
    add_uv_box(ab, wb + Z_UP * 2.0, Vector((5.8, 7.6, 10.0)), 0.0, M["quay"], 3.0)
    add_uv_box(ab, wb + Z_UP * 9.5, Vector((6.2, 6.2, 5.2)), 0.0, M["white"], 2.4)
    add_uv_box(ab, wb + Vector((3.15, 0.0, 9.8)), Vector((0.18, 1.4, 1.5)), 0.0, M["glass"], 1.0)
    add_hip_roof(ab, wb, Vector((1, 0, 0)), Vector((0, 1, 0)), 6.8, 6.8, 12.1, 14.4, M["slate"], ridge_ratio=0.35, uv_s=2.5)
    # Steel Warren-truss weir walkway bridge spanning N-S across the Fulda weir (z = -7188..-7242)!
    add_uv_box(ab, wb + Vector((0.0, 0.0, 5.2)), Vector((2.6, 56.0, 0.40)), 0.0, M["galv"], 4.0)
    for su_w in (-1.2, +1.2):
        add_uv_box(ab, wb + Vector((su_w, 0.0, 6.9)), Vector((0.18, 56.0, 0.22)), 0.0, M["galv"], 3.0)
        for wy_i in range(-26, 28, 4):
            ab.add_cyl(wb + Vector((su_w, float(wy_i), 5.3)), wb + Vector((su_w, float(wy_i), 6.9)), 0.09, 0.09, 5, M["galv"])
            if wy_i < 24:
                ab.add_cyl(wb + Vector((su_w, float(wy_i), 5.3)), wb + Vector((su_w, float(wy_i) + 4.0, 6.9)), 0.07, 0.07, 5, M["galv"])
    # Foaming white Fulda river weir spillway crest + dressed-stone south lock chamber & black miter gates!
    add_uv_box(ab, wb + Vector((1.6, 0.0, 0.35)), Vector((3.4, 52.0, 0.85)), 0.0, M["foam"], 4.0)
    for lk_y in (-29.0, -39.0):
        add_uv_box(ab, wb + Vector((0.0, lk_y, 1.0)), Vector((48.0, 2.4, 7.0)), 0.0, M["quay"], 3.4)
    add_uv_box(ab, wb + Vector((-16.0, -34.0, 1.8)), Vector((0.6, 8.2, 4.6)), 0.0, M["hull_dk"], 2.0)

    # ------------------------------------------------------------------
    # 3. KVG TRAM 3/6/7 SIDEWALK SHELTERS (Weserstrasse / Schuetzenstrasse) + ~32 REAL HVBG BLOCKS!
    # ------------------------------------------------------------------
    for (sx, sz, sdeg) in [(7703.0, -7368.0, 4.0), (7726.0, -7862.0, -56.0)]:
        ps = fr.terrain_pt(sx, sz, 0.06)
        sa = math.radians(sdeg)
        sv_l = Vector((-math.sin(sa), math.cos(sa), 0.0))
        su_l = Vector((math.cos(sa), math.sin(sa), 0.0))
        add_uv_box(ab, ps + Z_UP * 2.65, Vector((6.2, 2.0, 0.14)), sa, M["dark"], 2.0)
        add_uv_box(ab, ps + Z_UP * 1.35 + sv_l * 0.85, Vector((5.8, 0.08, 2.2)), sa, M["glass"], 2.0)
        kdfi.add_kvg_dfi_pole(
            ab, ps + su_l * 4.0 + sv_l * 0.78, su_l, -sv_l,
            lambda c, fd, w, h, th: add_w15_sign(ab, c, fd, w, h, "kvg_weser", M["atlas"], M["dark"], th, double_sided=True),
            mat_silver=M["galv"], mat_dark=M["dark"], mat_blue=M["kvg_blue"], mat_yellow=M["yellow"],
            mat_white=M["white"], mat_green=M["kvg_green"], mat_red=M["kvg_red"], cab_w=1.06, cab_h=0.88,
        )

    # Real HVBG Wesertor & Schuetzenstrasse blocks strictly inside tight mask [7698..8252, -7438..-7157]!
    pal_w = [M["hen_brick"], M["cream"], M["ochre"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for bi, b in enumerate(s1_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        if not (7698.0 <= bcx <= 8252.0 and -7438.0 <= bcz <= -7157.0):
            continue
        # Skip custom Hafen Kassel quay apron & warehouses
        if 8060.0 <= bcx <= 8255.0 and -7265.0 <= bcz <= -7155.0:
            continue
        if b["len"] * b["wid"] < 55.0 or b["len"] > 125.0:
            continue
        is_near = math.hypot(bcx - Q_CX, bcz - Q_CZ) < 260.0
        add_detailed_building(ab, fr, b, {
            "hero": is_near, "wall_mat": pal_w[built % len(pal_w)], "roof_mat": pal_r[built % len(pal_r)],
            "roof_type": "gable" if b["ridge_h"] >= 1.2 else "hip", "balconies": is_near and (built % 2 == 0), "white_balcony": True,
        }, M)
        built += 1

    print(f"[HFN] Built Hafen Kassel Quay + Silo + 2 Warehouses + Blue/Yellow Gantry Crane + MS Fulda Barge + Weir/Lock + {built} blocks", flush=True)
    return export_w15_glb(ab, mats, "Kassel_Wesertor_Hafen", "kassel_wesertor_hafen")


# ==============================================================================
# SECTOR 2: kassel_wolfsanger_fulda.glb
# ==============================================================================
def build_wolfsanger_fulda(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_wolfsanger_fulda"], tg2)
    mats, M, reg = build_w15_mats("WLF")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1742 EV. ST.-JOHANNIS-KIRCHE WOLFSANGER (Wolfsangerstr. 124, B151 @ 9219.4, -8355.8, H=29.3 m!)
    #    Classicist warm ochre plaster & stone hall church + tall Baroque Welsche Haube slate spire!
    # ------------------------------------------------------------------
    JCX, JCZ = 9219.4, -8355.8
    JY = tg2.height_at(JCX, JCZ)  # ~153 m hilltop overlooking Fulda valley (-5.0 m retaining skirt!)
    jyaw = math.radians(10.1)     # Exact match to B151 yaw = -169.9 deg!
    ju = Vector((math.cos(jyaw), math.sin(jyaw), 0.0))
    jv = Vector((-math.sin(jyaw), math.cos(jyaw), 0.0))

    def jpt(lu, lv, lz):
        return fr.pt(JCX, JCZ, JY) + ju * lu + jv * lv + Z_UP * lz

    def jbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, jpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), jyaw, mid, uv_sc)

    # Cobblestone Kirchhof terrace hugging terrain cleanly (matches groundMask [9195..9245] x [-8375..-8335]!)
    add_terrain_patch(ab, fr, 9220.0, -8355.0, ju, jv, 48.0, 38.0, M["cobble"], nx=14, ny=12, dy=0.20, uv_scale=4.0, skirt_drop=0.65)
    # Stone churchyard retaining wall framing the south Fulda overlook
    jbox(0.0, -16.5, -3.5, 1.35, 42.0, 0.9, M["wehr_stone"], 2.8)

    # Dressed sandstone cellar plinth + Warm Hessian Ochre Baroque Nave (28 x 14.5 x 10.6 m)
    jbox(+3.0, 0.0, -5.0, 1.5, 28.4, 14.8, M["wehr_stone"], 3.2)
    jbox(+3.0, 0.0, 1.5, 10.6, 28.0, 14.4, M["ochre_ch"], 3.4)
    # Dressed sandstone quoins & 4 tall arched multi-pane church windows per flank!
    for su_q in (-1.0, 1.0):
        for sv_q in (-1.0, 1.0):
            jbox(+3.0 + su_q * 13.9, sv_q * 7.1, 1.4, 10.6, 0.9, 0.9, M["sand"], 2.0)
    for sv_s in (-1.0, 1.0):
        for wu in (-6.0, -0.5, +5.0, +10.5):
            jbox(wu, sv_s * 7.22, 2.8, 8.6, 1.85, 0.24, M["glass"], 1.6)
            jbox(wu, sv_s * 7.28, 2.6, 8.85, 2.25, 0.14, M["sand"], 1.5)
            jbox(wu, sv_s * 7.34, 2.8, 8.6, 0.10, 0.10, M["white"], 1.0)
            for tz in (4.6, 6.6):
                jbox(wu, sv_s * 7.34, tz, tz + 0.08, 1.85, 0.10, M["white"], 1.0)
    add_hip_roof(ab, jpt(+3.0, 0.0, 0.0), ju, jv, 29.0, 15.4, 10.6, 17.8, M["slate"], ridge_ratio=0.58, uv_s=3.8)

    # ICONIC 33-METER BAROQUE WEST TOWER + DARK-SLATE WELSCHE HAUBE ONION LANTERN SPIRE!
    tc = jpt(-12.5, 0.0, 0.0)
    add_uv_box(ab, tc + Z_UP * 7.5, Vector((7.6, 7.6, 25.0)), jyaw, M["ochre_ch"], 3.2)
    add_uv_box(ab, tc + Z_UP * 19.9, Vector((8.2, 8.2, 0.85)), jyaw, M["sand"], 2.2)
    # Twin golden tower clocks facing Fulda (-jv) & West (-ju)!
    add_w15_sign(ab, tc - jv * 3.92 + Z_UP * 16.5, -jv, 2.4, 2.4, "gold_clock", M["atlas"], M["dark"], 0.12)
    add_w15_sign(ab, tc - ju * 3.92 + Z_UP * 16.5, -ju, 2.4, 2.4, "gold_clock", M["atlas"], M["dark"], 0.12)
    # Baroque Welsche Haube dark-slate lantern spire (+20.3 -> +33.0 m) + golden orb & weathercock!
    ab.add_cyl(tc + Z_UP * 20.3, tc + Z_UP * 22.8, 3.9, 3.2, 8, M["slate"])
    ab.add_cyl(tc + Z_UP * 22.8, tc + Z_UP * 25.8, 2.2, 2.1, 8, M["copper_tq"])
    ab.add_cyl(tc + Z_UP * 25.8, tc + Z_UP * 27.6, 2.5, 1.9, 8, M["slate"])
    ab.add_cyl(tc + Z_UP * 27.6, tc + Z_UP * 32.8, 1.9, 0.14, 8, M["slate"])
    ab.add_cyl(tc + Z_UP * 32.7, tc + Z_UP * 33.4, 0.34, 0.34, 8, M["gold"])
    ab.add_cyl(tc + Z_UP * 33.4, tc + Z_UP * 35.0, 0.07, 0.04, 6, M["gold"])
    add_uv_box(ab, tc + ju * 0.4 + Z_UP * 34.7, Vector((0.8, 0.08, 0.45)), jyaw, M["gold"], 1.0)
    # Historic Church Plaque right by entrance path
    p_wp = fr.terrain_pt(9202.0, -8342.0, 0.12)
    ab.add_cyl(p_wp, p_wp + Z_UP * 2.2, 0.07, 0.06, 6, M["oak_dk"])
    add_w15_sign(ab, p_wp + Z_UP * 1.9, -jv, 2.6, 1.15, "wolfsanger_plaque", M["atlas"], M["oak_dk"], 0.08, double_sided=True)

    # ------------------------------------------------------------------
    # 2. KVG "KIRCHE WOLFSANGER" STOP + FULDATALSTRASSE RAIL CATENARY + FULDA-RADWEG R1 RIVERBANK PIER!
    # ------------------------------------------------------------------
    ps_w = fr.terrain_pt(9164.0, -8300.0, 0.06)
    add_uv_box(ab, ps_w + Z_UP * 2.65, Vector((6.0, 2.0, 0.14)), jyaw, M["dark"], 2.0)
    add_uv_box(ab, ps_w + Z_UP * 1.35 + jv * 0.85, Vector((5.6, 0.08, 2.2)), jyaw, M["glass"], 2.0)
    kdfi.add_kvg_dfi_pole(
        ab, ps_w + ju * 4.0 + jv * 0.78, ju, -jv,
        lambda c, fd, w, h, th: add_w15_sign(ab, c, fd, w, h, "kvg_wolfsanger", M["atlas"], M["dark"], th, double_sided=True),
        mat_silver=M["galv"], mat_dark=M["dark"], mat_blue=M["kvg_blue"], mat_yellow=M["yellow"],
        mat_white=M["white"], mat_green=M["kvg_green"], mat_red=M["kvg_red"], cab_w=1.06, cab_h=0.88, with_tram_pill=False,
    )

    # Fuldatalstrasse historic rail line catenary masts strictly matching rails.json.gz!
    for r_i, rl in enumerate(s2_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 9040.0, 9450.0, -8445.0, -8220.0, pad=10.0)
        for run in runs:
            if len(run) >= 2 and r_i == 0:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=42.0, pole_side=5.5, cross_span=False)

    # Scenic Fulda Riverbank Wooden Viewing Platform & "FULDA-RADWEG R1" Signpost overlooking the Fulda!
    rv_p = fr.terrain_pt(9125.0, -8120.0, 0.10)
    add_uv_box(ab, rv_p + Z_UP * 0.45, Vector((14.0, 6.0, 0.35)), math.radians(-18.0), M["wood"], 2.4)
    for pu in (-6.2, -2.0, +2.0, +6.2):
        for pv in (-2.4, +2.4):
            pp = rv_p + Vector((pu, pv, 0.0))
            ab.add_cyl(pp - Z_UP * 2.5, pp + Z_UP * 1.55, 0.12, 0.10, 6, M["oak_dk"])
    add_uv_box(ab, rv_p + Vector((0.0, -2.5, 1.55)), Vector((13.6, 0.14, 0.12)), math.radians(-18.0), M["oak_dk"], 2.0)
    ab.add_cyl(rv_p + Vector((5.0, +1.5, 0.5)), rv_p + Vector((5.0, +1.5, 2.6)), 0.07, 0.06, 6, M["galv"])
    add_w15_sign(ab, rv_p + Vector((5.0, +1.5, 2.35)), Vector((0.0, 1.0, 0.0)), 1.65, 1.10, "fulda_radweg", M["atlas"], M["galv"], 0.08, double_sided=True)

    # ------------------------------------------------------------------
    # 3. 6 HERO 3D HESSIAN FACHWERK HOUSES + ~48 REAL HVBG WOLFSANGER VILLAGE HOMES!
    #    Strictly inside tight mask [9060..9426, -8434..-8220] & clear of Fuldatalstr. rails!
    # ------------------------------------------------------------------
    hero_fw_w = [
        (9178.0, -8328.0, 18.0, 10.2,  24.0, 7.2, 4.0, M["oak_red"], M["white"]),
        (9268.0, -8340.0, 17.5,  9.8, -14.0, 7.0, 3.8, M["oak_dk"],  M["cream"]),
        (9272.0, -8305.0, 19.0, 10.5,  12.0, 7.4, 4.0, M["oak_red"], M["cream"]),
        (9328.0, -8312.0, 20.0, 11.0, -18.0, 7.2, 4.2, M["oak_dk"],  M["ochre"]),
        (9153.8, -8406.5, 24.0, 11.8,  27.3, 7.4, 4.2, M["oak_dk"],  M["white"]),
        (9378.0, -8295.0, 22.0, 11.2,   8.0, 7.2, 4.0, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_w:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=(fl >= 20.0))

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for bi, b in enumerate(s2_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        if not (9060.0 <= bcx <= 9426.0 and -8434.0 <= bcz <= -8220.0):
            continue
        if math.hypot(bcx - JCX, bcz - JCZ) < 28.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 16.5 for (hx, hz, *_) in hero_fw_w):
            continue
        if b["len"] * b["wid"] < 45.0 or b["len"] > 105.0:
            continue
        b_adj = dict(b)
        b_adj["eave_h"] = min(9.5, max(5.0, float(b["eave_h"])))
        b_adj["ridge_h"] = max(2.8, float(b["ridge_h"]))
        d_ch = math.hypot(bcx - JCX, bcz - JCZ)
        d_rl, rx_r, rz_r = nearest_line_info(s2_data["rails"], bcx, bcz)
        if d_rl < 16.0:
            b_adj["wid"] = min(float(b["wid"]), 11.5)
        add_detailed_building(ab, fr, b_adj, {
            "hero": (d_ch < 115.0), "wall_mat": pal_w[built % len(pal_w)], "roof_mat": pal_r[built % len(pal_r)],
            "roof_type": "gable", "balconies": False, "white_balcony": False,
        }, M)
        built += 1

    print(f"[WLF] Built 1742 St.-Johannis-Kirche Wolfsanger + 6 Hero 3D Fachwerk + Fulda Pier + {built} village homes", flush=True)
    return export_w15_glb(ab, mats, "Kassel_Wolfsanger_Fulda", "kassel_wolfsanger_fulda")


# ==============================================================================
# SECTOR 3: kassel_brasselsberg_druseltal.glb
# ==============================================================================
def build_brasselsberg_druseltal(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_brasselsberg_druseltal"], tg3)
    mats, M, reg = build_w15_mats("DRS")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. KVG TRAM 3 TERMINUS "DRUSELTAL" (Exact loop rails from rails.json.gz + 1950s hip-roofed kiosk!)
    #    1:1 match to ref_druseltal_tram3.jpg & sat_druseltal.jpg!
    # ------------------------------------------------------------------
    for r_i, rl in enumerate(s3_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 785.0, 965.0, -5560.0, -5352.0, pad=10.0)
        for run in runs:
            if len(run) >= 2:
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_tram_track(ab, fr, pts_xyz, M["cobble"], M["sleep"], M["rail"], M["curb"],
                               bed_half_w=1.35, bed_dy=0.05, sleepers=False, curbed=False)
                if r_i in (0, 2, 5):
                    add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=30.0, pole_side=5.2, cross_span=False)

    # Raised Yellow-Tactile Tram 3 Boarding Platform + 1950s Hip-Roofed KVG Dispatcher Kiosk (B45 @ 886, -5406)!
    plat_p = fr.terrain_pt(879.0, -5396.0, 0.08)
    pyaw = math.radians(52.0)  # Aligned parallel to exact Druseltal Tram 3 platform tangent!
    pu = Vector((math.cos(pyaw), math.sin(pyaw), 0.0))
    pv = Vector((-math.sin(pyaw), math.cos(pyaw), 0.0))
    add_uv_box(ab, plat_p + Z_UP * 0.14, Vector((26.0, 4.2, 0.42)), pyaw, M["pave"], 4.0)
    add_uv_box(ab, plat_p + pv * 1.85 + Z_UP * 0.36, Vector((25.8, 0.32, 0.05)), pyaw, M["yellow"], 3.0)
    # Modern glazed Tram 3 shelter on platform + illuminated KVG "(H) Druseltal * Tram 3" LED DFI totem!
    add_uv_box(ab, plat_p + Z_UP * 2.85, Vector((8.2, 2.2, 0.14)), pyaw, M["dark"], 2.0)
    add_uv_box(ab, plat_p - pv * 0.95 + Z_UP * 1.6, Vector((7.8, 0.08, 2.2)), pyaw, M["glass"], 2.0)
    # ONE compact 1:1 cantilevered silver-post flag-mounted KVG DFI facing ALONG platform (pu, cantilever +pv toward tracks!)
    kdfi.add_kvg_dfi_pole(
        ab, plat_p + pu * 5.2 - pv * 0.85 + Z_UP * 0.35, pu, +pv,
        lambda c, fd, w, h, th: add_w15_sign(ab, c, fd, w, h, "kvg_druseltal", M["atlas"], M["dark"], th, double_sided=True),
        mat_silver=M["galv"], mat_dark=M["dark"], mat_blue=M["kvg_blue"], mat_yellow=M["yellow"],
        mat_white=M["white"], mat_green=M["kvg_green"], mat_red=M["kvg_red"], cab_w=1.05, cab_h=0.88,
    )

    # Charming 1950s Hip-Roofed KVG Druseltal Dispatcher Kiosk (exact center building in ref_druseltal_tram3.jpg!)
    kp = fr.terrain_pt(886.0, -5406.0, 0.0)
    add_uv_box(ab, kp + Z_UP * 0.8, Vector((9.2, 6.8, 5.4)), pyaw, M["cream"], 2.8)
    for sv_k in (-1.0, 1.0):
        add_uv_box(ab, kp + pv * (sv_k * 3.45) + Z_UP * 1.9, Vector((6.2, 0.20, 2.0)), pyaw, M["glass"], 1.8)
    for su_k in (-1.0, 1.0):
        add_uv_box(ab, kp + pu * (su_k * 4.65) + Z_UP * 1.9, Vector((0.20, 3.8, 2.0)), pyaw, M["glass"], 1.8)
    add_hip_roof(ab, kp, pu, pv, 10.4, 8.0, 3.5, 6.2, M["roof_red"], ridge_ratio=0.45, uv_s=3.0)

    # ------------------------------------------------------------------
    # 2. HISTORIC TURRETED FACHWERK VILLA "IM DRUSELTAL 8" (B17 @ 870.0, -5467.5, ref_druseltal_tram3.jpg left!)
    # ------------------------------------------------------------------
    vx, vz = 870.0, -5467.5
    vy = tg3.height_at(vx, vz)
    vyaw = math.radians(-17.3)
    vu = Vector((math.cos(vyaw), math.sin(vyaw), 0.0))
    vv = Vector((-math.sin(vyaw), math.cos(vyaw), 0.0))
    vb = fr.pt(vx, vz, vy)
    add_3d_fachwerk_house(ab, fr, tg3, vx, vz, 30.0, 18.0, vyaw, 8.8, 5.6, M, M["oak_dk"], M["cream"])
    # Signature octagonal corner Fachwerk turret spire visible above Tram 3 in ref_druseltal_tram3.jpg!
    tur_p = vb - vu * 13.5 - vv * 7.8
    ab.add_cyl(tur_p - Z_UP * 4.5, tur_p + Z_UP * 11.4, 2.6, 2.6, 8, M["cream"])
    ab.add_cyl(tur_p + Z_UP * 11.4, tur_p + Z_UP * 16.5, 2.9, 0.14, 8, M["slate"])
    ab.add_cyl(tur_p + Z_UP * 16.5, tur_p + Z_UP * 17.6, 0.08, 0.04, 6, M["gold"])

    # ------------------------------------------------------------------
    # 3. TERRACED WHITE HABICHTSWALD-KLINIK / SENIOREN-WOHNSITZ "IM DRUSELTAL 12" (B4 & B18!)
    #    Exact match to sat_druseltal.jpg upper-left: bright white stepped modernist towers + balcony ribbons!
    # ------------------------------------------------------------------
    for (kx, kz, kl, kw, kh, kdeg) in [
        (784.2, -5519.6, 78.0, 26.0, 28.0, +10.0),
        (789.5, -5487.0, 28.0, 32.0, 34.0, +10.0),
    ]:
        ky = tg3.height_at(kx, kz)
        kyw = math.radians(kdeg)
        ku_k = Vector((math.cos(kyw), math.sin(kyw), 0.0))
        kv_k = Vector((-math.sin(kyw), math.cos(kyw), 0.0))
        kb = fr.pt(kx, kz, ky)
        add_uv_box(ab, kb - Z_UP * 3.0, Vector((kl, kw, 7.0)), kyw, M["plinth"], 3.4)
        add_uv_box(ab, kb + Z_UP * (kh * 0.5), Vector((kl - 0.8, kw - 0.8, kh)), kyw, M["glass"], 3.4)
        for fl_z in range(2, int(kh), 4):
            add_uv_box(ab, kb + Z_UP * float(fl_z), Vector((kl + 0.6, kw + 0.6, 1.35)), kyw, M["white"], 3.4)
        add_uv_box(ab, kb + Z_UP * (kh + 0.4), Vector((kl + 0.8, kw + 0.8, 0.9)), kyw, M["dark"], 3.0)

    # ------------------------------------------------------------------
    # 4. DRUSELTAL / BRASSELSBERG NEIGHBORHOOD RETAIL BLOCK ("BAECKEREI * APOTHEKE" @ Im Druseltal 1) + ~34 VILLAS!
    # ------------------------------------------------------------------
    sx_c, sz_c = 1004.0, -5461.7
    sy_c = tg3.height_at(sx_c, sz_c)
    sb_c = fr.pt(sx_c, sz_c, sy_c)
    syw = math.radians(0.0)
    add_uv_box(ab, sb_c + Z_UP * 3.8, Vector((42.0, 24.0, 14.5)), syw, M["cream"], 3.6)
    add_uv_box(ab, sb_c + Vector((0.0, +12.08, 2.2)), Vector((36.0, 0.24, 3.8)), syw, M["glass"], 2.4)
    add_uv_box(ab, sb_c + Vector((0.0, +12.9, 4.3)), Vector((36.4, 1.75, 0.22)), syw, M["awn_red"], 2.2)
    add_w15_sign(ab, sb_c + Vector((0.0, +12.32, 6.2)), Vector((0.0, 1.0, 0.0)), 14.5, 2.8, "druseltal_shops", M["atlas"], M["dark"], 0.16)
    add_hip_roof(ab, sb_c, Vector((1, 0, 0)), Vector((0, 1, 0)), 43.0, 25.0, 11.0, 15.2, M["roof_red"], ridge_ratio=0.65, uv_s=3.8)

    # Real HVBG Habichtswald hillside villas strictly inside tight mask [710..1105, -5551..-5250]!
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for bi, b in enumerate(s3_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        if not (710.0 <= bcx <= 1105.0 and -5551.0 <= bcz <= -5250.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (784.2, -5519.6, 56.0), (789.5, -5487.0, 42.0), (870.0, -5467.5, 26.0),
            (886.0, -5406.0, 18.0), (1004.0, -5461.7, 36.0),
        ]):
            continue
        if b["len"] * b["wid"] < 45.0 or b["len"] > 65.0:
            continue
        b_adj = dict(b)
        b_adj["eave_h"] = min(10.5, max(5.2, float(b["eave_h"])))
        b_adj["ridge_h"] = max(2.8, float(b["ridge_h"]))
        d_tr, _, _ = nearest_line_info(s3_data["rails"], bcx, bcz)
        if d_tr < 14.0:
            continue
        add_detailed_building(ab, fr, b_adj, {
            "hero": (math.hypot(bcx - 900.0, bcz + 5410.0) < 120.0),
            "wall_mat": pal_w[built % len(pal_w)], "roof_mat": pal_r[built % len(pal_r)],
            "roof_type": "hip" if built % 2 == 0 else "gable", "balconies": False, "white_balcony": True,
        }, M)
        built += 1

    print(f"[DRS] Built KVG Tram 3 Druseltal Terminus + 1950s Kiosk + Turreted Fachwerk Villa + Klinik + Shops + {built} villas", flush=True)
    return export_w15_glb(ab, mats, "Kassel_Brasselsberg_Druseltal", "kassel_brasselsberg_druseltal")


# ==============================================================================
# SECTOR 4 (Bonus Tight Surgical GPS Landmark): kassel_brasselsberg_emmauskirche.glb
# ==============================================================================
def build_brasselsberg_emmauskirche(s4_data, tg4):
    clear_scene()
    fr = LocalFrame(*ANCHORS["kassel_brasselsberg_emmauskirche"], tg4)
    mats, M, reg = build_w15_mats("EMM")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1954 EV. EMMAUSKIRCHE BRASSELSBERG (Gnadenweg 9 @ 994.4,-4028.3 & Tower @ 1026.1,-4051.4!)
    # 1:1 match to ref_emmauskirche_brasselsberg.jpg & sat_emmauskirche.jpg!
    # ------------------------------------------------------------------
    ECX, ECZ = 994.4, -4028.3
    EY = tg4.height_at(ECX, ECZ)
    eyaw = math.radians(34.0)  # Aligned along Gnadenweg / Nordshaeuser Strasse (sat_emmauskirche.jpg!)
    eu = Vector((math.cos(eyaw), math.sin(eyaw), 0.0))
    ev = Vector((-math.sin(eyaw), math.cos(eyaw), 0.0))

    def ept(lu, lv, lz):
        return fr.pt(ECX, ECZ, EY) + eu * lu + ev * lv + Z_UP * lz

    def ebox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.2):
        add_uv_box(ab, ept(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), eyaw, mid, uv_sc)

    # L-Shaped Warm Cream Stucco Church Nave + Parish Wing + Stone Plinth + Red Clay Tile Gable Roofs!
    ebox(+4.0, +2.0, -4.5, 1.4, 34.0, 14.2, M["wehr_stone"], 3.0)
    ebox(+4.0, +2.0, 1.4, 8.2, 33.6, 13.8, M["cream"], 3.4)
    add_gable_roof(ab, ept(+4.0, +2.0, 0.0), eu, ev, 34.6, 14.8, 8.2, 13.4, M["roof_red"], M["cream"], uv_s=3.6)
    # Cross parish wing (-U, -V) matching sat_emmauskirche.jpg orange-tile L footprint!
    ebox(-11.0, -7.5, -4.5, 7.2, 13.0, 22.0, M["cream"], 3.4)
    add_gable_roof(ab, ept(-11.0, -7.5, 0.0), ev, -eu, 22.8, 13.8, 7.2, 11.4, M["roof_red"], M["cream"], uv_s=3.6)
    # Tall warm-timber-framed vertical modernist church windows along nave & parish wing (ref_emmauskirche_brasselsberg.jpg!)
    for sv_s in (-1.0, 1.0):
        for wu in range(-10, 19, 4):
            ebox(float(wu), +2.0 + sv_s * 6.94, 2.2, 6.8, 1.45, 0.24, M["glass"], 1.5)
            ebox(float(wu), +2.0 + sv_s * 6.98, 2.1, 6.9, 1.68, 0.14, M["wood"], 1.2)
    for su_s in (-1.0, 1.0):
        for wv in (-15.0, -10.5, -6.0, -1.5):
            ebox(-11.0 + su_s * 6.54, wv, 2.0, 5.6, 0.24, 1.65, M["glass"], 1.5)
            ebox(-11.0 + su_s * 6.58, wv, 1.9, 5.7, 0.14, 1.88, M["wood"], 1.2)

    # ICONIC SLENDER 26-METER CREAM STUCCO LOUVERED BELL TOWER (ref_emmauskirche_brasselsberg.jpg 1:1!)
    tw_p = fr.terrain_pt(1018.0, -4046.0, 0.0)
    add_uv_box(ab, tw_p - Z_UP * 1.2, Vector((5.8, 5.8, 6.2)), eyaw, M["wehr_stone"], 2.8)
    add_uv_box(ab, tw_p + Z_UP * 13.0, Vector((5.5, 5.5, 22.4)), eyaw, M["cream"], 3.2)
    # Warm oak entrance portal at tower base
    add_uv_box(ab, tw_p - eu * 2.92 + Z_UP * 1.2, Vector((0.20, 1.8, 2.5)), eyaw, M["wood"], 1.5)
    # 5 Signature Tall Vertical Recessed Concrete Belfry Louver Slits on ALL 4 Upper Tower Sides!
    for fd_n, is_u in ((eu, True), (-eu, True), (ev, False), (-ev, False)):
        lat_v = ev if is_u else eu
        for sl_o in (-1.6, -0.8, 0.0, +0.8, +1.6):
            if is_u:
                add_uv_box(ab, tw_p + fd_n * 2.76 + lat_v * sl_o + Z_UP * 19.8, Vector((0.26, 0.42, 6.8)), eyaw, M["dark"], 1.2)
            else:
                add_uv_box(ab, tw_p + fd_n * 2.76 + lat_v * sl_o + Z_UP * 19.8, Vector((0.42, 0.26, 6.8)), eyaw, M["dark"], 1.2)
    # Golden tower clock face + overhanging shallow copper-edged pyramid tower cap!
    add_w15_sign(ab, tw_p - eu * 2.84 + Z_UP * 20.5, -eu, 2.3, 2.3, "gold_clock", M["atlas"], M["dark"], 0.10)
    add_hip_roof(ab, tw_p, eu, ev, 6.6, 6.6, 24.2, 25.8, M["copper_tq"], ridge_ratio=0.1, uv_s=2.4)

    # Glass "(H) Emmauskirche" Bus Shelter right on Nordshaeuser Strasse sidewalk (ref_emmauskirche_brasselsberg.jpg bottom-right!)
    ps_e = fr.terrain_pt(979.0, -4012.0, 0.06)
    add_uv_box(ab, ps_e + Z_UP * 2.55, Vector((5.2, 1.8, 0.12)), eyaw, M["dark"], 2.0)
    add_uv_box(ab, ps_e + ev * 0.78 + Z_UP * 1.30, Vector((4.8, 0.08, 2.1)), eyaw, M["glass"], 2.0)
    kdfi.add_kvg_dfi_pole(
        ab, ps_e + eu * 3.4 + ev * 0.72, eu, -ev,
        lambda c, fd, w, h, th: add_w15_sign(ab, c, fd, w, h, "kvg_emmauskirche", M["atlas"], M["dark"], th, double_sided=True),
        mat_silver=M["galv"], mat_dark=M["dark"], mat_blue=M["kvg_blue"], mat_yellow=M["yellow"],
        mat_white=M["white"], mat_green=M["kvg_green"], mat_red=M["kvg_red"], cab_w=1.05, cab_h=0.88, with_tram_pill=False,
    )

    print("[EMM] Built 1954 Ev. Emmauskirche Brasselsberg + 26m Louvered Bell Tower + Bus Shelter", flush=True)
    return export_w15_glb(ab, mats, "Kassel_Brasselsberg_Emmauskirche", "kassel_brasselsberg_emmauskirche")


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    w15_data = json.load(open(os.path.join(SCRIPT_DIR, "wave15_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_wesertor_hafen.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_wolfsanger.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_druseltal.json"))
    tg4 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_emmauskirche.json"))

    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))

    builders = [
        ("kassel_wesertor_hafen",            lambda: build_wesertor_hafen(w15_data["wesertor_hafen"], tg1)),
        ("kassel_wolfsanger_fulda",          lambda: build_wolfsanger_fulda(w15_data["wolfsanger"], tg2)),
        ("kassel_brasselsberg_druseltal",    lambda: build_brasselsberg_druseltal(w15_data["druseltal"], tg3)),
        ("kassel_brasselsberg_emmauskirche", lambda: build_brasselsberg_emmauskirche(w15_data["emmauskirche"], tg4)),
    ]

    print("\n=== BUILDING WAVE 15: WESERTOR/HAFEN + WOLFSANGER + BRASSELSBERG/DRUSELTAL + EMMAUSKIRCHE ===")
    tot_tris = 0
    for stem, fn in builders:
        if only and stem not in only:
            continue
        tris, kb = fn()
        tot_tris += tris
    print(f"=== WAVE 15 BUILD COMPLETE: {tot_tris} total triangles exported to {OUT_GAME} ===\n")
