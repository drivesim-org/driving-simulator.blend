#!/usr/bin/env python3
"""
Blender 5.3+ Photorealistic 1:1 Modular Builder for Wave 19 -- Historic Fulda Valley & A 7 / A 49 South Gateway:
  1. guxhagen_kloster_breitenau.glb (radius: 1400)
       (1113 Romanesque Benedictine Abbey Kloster Breitenau with square Westwerk tower &
        stepped-gable sandstone Zehntscheune, historic Fuldabruecke Guxhagen stone piers,
        Bahnhof Guxhagen RT5 on rails.json.gz + ~52 real HVBG Guxhagen 3D Fachwerk & village homes)
  2. fuldabrueck_doernhagen_dennhausen.glb (radius: 1100)
       (Historic 18th-c. Ev. Kirche Doernhagen with Baroque Welsche Haube slate spire & clocks,
        Rathaus Fuldabrueck, 6 hero 3D Hessian Fachwerk farmsteads + ~50 real HVBG Doernhagen homes)
  3. gudensberg_obernburg_edermuende.glb (radius: 1800)
       (12th-century Obernburg volcanic basalt castle ruin crowning 302.6m Schlossberg peak,
        Gothic Ev. Stadtkirche St. Margarethen with stone arch retaining wall & Welsche Haube dome,
        medieval 3D Fachwerk Rathaus Gudensberg & Alter Markt + ~50 terraced old-town houses)

Strictly baseline JPEG/PNG, 0 WebP, 0 Draco, <= 3.45 MB each, ZERO Cyrillic, ZERO baked trees,
tight street-aligned masks leaving ALL live driving streets 100% open & intact!
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave19_v300"
W15_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave15_v300"
W13_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave13_v300"
IR_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_ring_v300"
CC_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300"
AK_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300"
NZ_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300"
MESSE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_messe_v300"
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
W15_TEX = os.path.join(W15_DIR, "textures")
W13_TEX = os.path.join(W13_DIR, "textures")
IR_TEX = os.path.join(IR_DIR, "textures")
CC_TEX = os.path.join(CC_DIR, "textures")
AK_TEX = os.path.join(AK_DIR, "textures")
NZ_TEX = os.path.join(NZ_DIR, "textures")
OUT_BLEND = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_BLEND, exist_ok=True)
os.makedirs(OUT_GAME, exist_ok=True)

for d in (W15_DIR, W13_DIR, IR_DIR, CC_DIR, AK_DIR, NZ_DIR, MESSE_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import build_kassel_messe as km1
import build_kassel_niederzwehren as knz
import build_kassel_city_center as kcc
import build_kassel_inner_ring as kir
import build_kassel_wave13 as kw13
import build_kassel_wave15 as kw15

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
nearest_line_info = kw15.nearest_line_info
Z_UP = Vector((0.0, 0.0, 1.0))

# ==============================================================================
# EXACT SECTOR ANCHORS (matched 1:1 with landmarks.json!)
# ==============================================================================
ANCHORS = {
    "guxhagen_kloster_breitenau":         (5480.00, 5500.00),
    "fuldabrueck_doernhagen_dennhausen":  (6460.00, 2700.00),
    "gudensberg_obernburg_edermuende":    (-2340.00, 8440.00),
}

# Signage Atlas UV Table (w19_sign_atlas.png, 2048x1024; v0=1-y1/H, v1=1-y0/H)
W19_UV = {
    "breitenau_plaque":    (4/2048,    1 - 236/1024,  1016/2048, 1 - 4/1024),
    "db_guxhagen":         (1040/2048, 1 - 236/1024,  1680/2048, 1 - 4/1024),
    "gold_clock":          (1704/2048, 1 - 340/1024,  2040/2048, 1 - 4/1024),
    "rathaus_fuldabrueck": (4/2048,    1 - 492/1024,  1016/2048, 1 - 260/1024),
    "kirche_doernhagen":   (1040/2048, 1 - 492/1024,  1680/2048, 1 - 260/1024),
    "rathaus_gudensberg":  (4/2048,    1 - 760/1024,  1016/2048, 1 - 520/1024),
    "obernburg_plaque":    (1040/2048, 1 - 760/1024,  2040/2048, 1 - 520/1024),
    "margarethen_plaque":  (4/2048,    1 - 1016/1024, 1016/2048, 1 - 784/1024),
    "bus_nvv":             (1040/2048, 1 - 1016/1024, 2040/2048, 1 - 784/1024),
}


def add_w19_sign(ab, center: Vector, face_dir: Vector, w: float, h: float,
                 key: str, mat_atlas: int, mat_back: int, depth: float = 0.08,
                 double_sided: bool = False):
    fn = face_dir.normalized()
    rv = Z_UP.cross(fn)
    if rv.length < 1e-4:
        rv = Vector((1.0, 0.0, 0.0))
    rv.normalize()
    u0, v0, u1, v1 = W19_UV[key]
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


def export_w19_glb(ab: ArchBuilder, mats, obj_name: str, file_stem: str):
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
    print(f"[EXPORT-W19] {file_stem:42s}: {tris:6d} tris | {len(mats):2d} mats | {kb:7.1f} KB ({kb/1024:.2f} MB) -> {glb_path}", flush=True)
    return tris, kb


def build_w19_mats(prefix: str):
    mats = []
    M = {}

    def reg(k, m):
        M[k] = len(mats)
        mats.append(m)

    reg("rom_sand", make_pbr_mat(f"{prefix}_RomSand", os.path.join(TEX_DIR, "w19_romanesque_sand.jpg"), rough_val=0.86, spec=0.16))
    reg("basalt", make_pbr_mat(f"{prefix}_Basalt", os.path.join(TEX_DIR, "w19_basalt_castle.jpg"), rough_val=0.90, spec=0.14))
    reg("ochre_ch", make_pbr_mat(f"{prefix}_OchreCh", os.path.join(W15_TEX, "w15_ochre_church.jpg"), rough_val=0.84, spec=0.16))
    reg("quay", make_pbr_mat(f"{prefix}_Quay", os.path.join(W15_TEX, "w15_quay_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("pave", make_pbr_mat(f"{prefix}_Pave", os.path.join(CC_TEX, "cc_plaza_pave.jpg"), rough_val=0.84, spec=0.22))
    reg("cobble", make_pbr_mat(f"{prefix}_Cobble", os.path.join(NZ_TEX, "nz_cobble_tram.jpg"), rough_val=0.88, spec=0.20))
    reg("curb", make_solid_mat(f"{prefix}_Curb", (0.60, 0.60, 0.58), roughness=0.84, spec=0.18))
    reg("foam", make_solid_mat(f"{prefix}_Foam", (0.88, 0.93, 0.96), roughness=0.45, spec=0.38))
    reg("yellow", make_solid_mat(f"{prefix}_Yellow", (0.94, 0.80, 0.14), roughness=0.48, spec=0.30))
    reg("gold", make_solid_mat(f"{prefix}_Gold", (0.86, 0.68, 0.22), roughness=0.26, metallic=0.88, spec=0.72))
    reg("galv", make_solid_mat(f"{prefix}_Galv", (0.58, 0.61, 0.64), roughness=0.38, metallic=0.68, spec=0.48))
    reg("dark", make_solid_mat(f"{prefix}_Dark", (0.16, 0.18, 0.21), roughness=0.46, metallic=0.42, spec=0.38))
    reg("rail", make_solid_mat(f"{prefix}_Rail", (0.36, 0.32, 0.29), roughness=0.40, metallic=0.74, spec=0.55))
    reg("sleep", make_solid_mat(f"{prefix}_Sleep", (0.48, 0.47, 0.45), roughness=0.88, spec=0.14))
    reg("glass", make_solid_mat(f"{prefix}_Glass", (0.06, 0.12, 0.18), roughness=0.12, metallic=0.18, spec=0.84))
    reg("white", make_solid_mat(f"{prefix}_White", (0.92, 0.91, 0.89), roughness=0.72, spec=0.22))
    reg("oak_dk", make_solid_mat(f"{prefix}_OakDark", (0.20, 0.13, 0.08), roughness=0.82, spec=0.14))
    reg("oak_red", make_solid_mat(f"{prefix}_OakRed", (0.46, 0.14, 0.10), roughness=0.78, spec=0.16))
    reg("hen_brick", make_pbr_mat(f"{prefix}_HenBrick", os.path.join(W13_TEX, "w13_henschel_brick.jpg"), rough_val=0.84, spec=0.16))
    reg("wehr_stone", make_pbr_mat(f"{prefix}_WehrStone", os.path.join(W13_TEX, "w13_wehrkirche_stone.jpg"), rough_val=0.88, spec=0.14))
    reg("copper_tq", make_pbr_mat(f"{prefix}_CopperTq", os.path.join(IR_TEX, "ir_copper_turquoise.jpg"), rough_val=0.42, metallic=0.52, spec=0.48))
    reg("sand", make_pbr_mat(f"{prefix}_Sand", os.path.join(AK_TEX, "ak_sandstone_baroque.jpg"), rough_val=0.84, spec=0.18))
    reg("roof_red", make_pbr_mat(f"{prefix}_RoofRed", os.path.join(NZ_TEX, "nz_roof_clay_red.jpg"), rough_val=0.78, spec=0.22))
    reg("slate", make_pbr_mat(f"{prefix}_Slate", os.path.join(CC_TEX, "cc_slate_shingle.jpg"), rough_val=0.72, spec=0.26))
    reg("atlas", make_pbr_mat(f"{prefix}_Atlas", os.path.join(TEX_DIR, "w19_sign_atlas.png"), rough_val=0.36, spec=0.42))
    # Shared add_detailed_building slots
    reg("cream", make_pbr_mat(f"{prefix}_Cream", os.path.join(NZ_TEX, "nz_stucco_cream.jpg"), rough_val=0.86, spec=0.16))
    reg("ochre", make_pbr_mat(f"{prefix}_Ochre", os.path.join(NZ_TEX, "nz_stucco_ochre.jpg"), rough_val=0.86, spec=0.16))
    reg("terra", make_pbr_mat(f"{prefix}_Terra", os.path.join(NZ_TEX, "nz_stucco_terracotta.jpg"), rough_val=0.86, spec=0.16))
    reg("plinth", make_pbr_mat(f"{prefix}_Plinth", os.path.join(NZ_TEX, "nz_plinth_stone.jpg"), rough_val=0.88, spec=0.16))
    reg("frame_w", make_solid_mat(f"{prefix}_FrameW", (0.88, 0.88, 0.86), roughness=0.50, spec=0.30))
    reg("sill", make_solid_mat(f"{prefix}_Sill", (0.72, 0.70, 0.66), roughness=0.72, spec=0.22))
    reg("awn_red", make_pbr_mat(f"{prefix}_AwnRed", os.path.join(NZ_TEX, "nz_awning_red.jpg"), rough_val=0.82, spec=0.14))
    reg("awn_blue", make_pbr_mat(f"{prefix}_AwnBlue", os.path.join(NZ_TEX, "nz_awning_blue.jpg"), rough_val=0.82, spec=0.14))
    M["brick"] = M["hen_brick"]
    M["roof_slate"] = M["slate"]
    M["sidewalk"] = M["pave"]
    M["fw_red"] = M["oak_red"]
    M["fw_dark"] = M["oak_dk"]
    return mats, M, reg


def add_compact_village_house(ab, fr: LocalFrame, tg, b, wall_mat, roof_mat, M):
    """Crisp ~160-tri 3D Hessian village house (stone plinth + recessed 3D windows + pitched gable roof) for outer blocks."""
    cx, cz = b["cx"], b["cz"]
    L, W = float(b["len"]), float(b["wid"])
    eh = min(9.2, max(4.8, float(b["eave_h"])))
    rh = max(2.8, float(b["ridge_h"]))
    yaw = -float(b["yaw"])
    y0 = tg.height_at(cx, cz)
    u = Vector((math.cos(yaw), math.sin(yaw), 0.0))
    v = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
    base = fr.pt(cx, cz, y0)
    add_uv_box(ab, base - Z_UP * 1.4, Vector((L + 0.3, W + 0.3, 4.8)), yaw, M["plinth"], 3.2)
    add_uv_box(ab, base + Z_UP * (eh * 0.5 + 0.5), Vector((L, W, eh - 1.0)), yaw, wall_mat, 3.6)
    n_u = max(2, min(5, int(L / 4.2)))
    for i in range(n_u):
        lu = -L * 0.42 + (i + 0.5) * (L * 0.84 / n_u)
        for sv_s in (-1.0, 1.0):
            for wz in (2.2, 5.4):
                if wz + 1.5 < eh:
                    add_uv_box(ab, base + u * lu + v * (sv_s * (W * 0.5 + 0.04)) + Z_UP * (wz + 0.7),
                               Vector((1.35, 0.14, 1.45)), yaw, M["glass"], 1.0)
    add_gable_roof(ab, base, u, v, L + 0.7, W + 0.8, eh, eh + rh, roof_mat, wall_mat, uv_s=3.6)


# ==============================================================================
# SECTOR 1: guxhagen_kloster_breitenau.glb (radius: 1400m A 7 & Fulda landmark!)
# ==============================================================================
def build_guxhagen_breitenau(s1_data, tg1):
    clear_scene()
    fr = LocalFrame(*ANCHORS["guxhagen_kloster_breitenau"], tg1)
    mats, M, reg = build_w19_mats("BRT")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 1113 BENEDICTINE ABBEY "KLOSTER BREITENAU" (B32 @ 5290.8, 5561.3, yaw=+15.7 deg, H=37.9m!)
    #    1:1 match to ref_kloster_breitenau.jpg & sat_guxhagen_breitenau.jpg:
    #    Warm ochre-reddish Hessian Romanesque sandstone cruciform basilica, square Westwerk tower
    #    with paired round-arched belfry openings & steep red-clay pyramid spire, projecting stone
    #    Westwerk gable porch, cloister wings & stepped-gable medieval Zehntscheune!
    # ------------------------------------------------------------------
    ACX, ACZ = 5290.8, 5561.3
    AY = tg1.height_at(ACX, ACZ)  # ~157.0 m (-5.0 m hill skirt!)
    ayaw = math.radians(15.7)     # Exact match to sat_guxhagen_breitenau.jpg cruciform nave!
    au = Vector((math.cos(ayaw), math.sin(ayaw), 0.0))   # +U = East along abbey basilica nave
    av = Vector((-math.sin(ayaw), math.cos(ayaw), 0.0))  # +V = North across transept

    def apt(lu, lv, lz):
        return fr.pt(ACX, ACZ, AY) + au * lu + av * lv + Z_UP * lz

    def abox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.6):
        add_uv_box(ab, apt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), ayaw, mid, uv_sc)

    # A. MONUMENTAL ROMANESQUE BASILICA NAVE (50 x 14 m) + SIDE AISLES (42 x 23 m) + TRANSEPT (15 x 34 m)!
    abox(0.0, 0.0, -5.0, 16.5, 50.0, 14.0, M["rom_sand"], 4.0)
    add_gable_roof(ab, apt(0.0, 0.0, 0.0), au, av, 50.8, 15.0, 16.5, 24.5, M["roof_red"], M["rom_sand"], uv_s=4.2)
    # Lower Romanesque side aisles flanking nave
    abox(-2.0, 0.0, -5.0, 8.8, 42.0, 23.0, M["rom_sand"], 3.8)
    for sv_a in (-1.0, 1.0):
        # Lean-to red-clay aisle roofs + paired recessed Romanesque clerestory & aisle windows!
        p0, p1 = apt(-23.0, sv_a * 11.7, 8.6), apt(+19.0, sv_a * 11.7, 8.6)
        p2, p3 = apt(+19.0, sv_a * 7.0, 11.4), apt(-23.0, sv_a * 7.0, 11.4)
        if sv_a > 0:
            ab.add_quad(p1, p0, p3, p2, [(0, 0), (10, 0), (10, 1.5), (0, 1.5)], M["roof_red"])
        else:
            ab.add_quad(p0, p1, p2, p3, [(0, 0), (10, 0), (10, 1.5), (0, 1.5)], M["roof_red"])
        for wu in range(-18, 19, 6):
            abox(float(wu), sv_a * 7.08, 12.2, 15.2, 1.6, 0.24, M["glass"], 1.4)
            abox(float(wu), sv_a * 11.58, 3.4, 6.8, 1.5, 0.24, M["glass"], 1.4)
    # Crossing Transept (+12 m East) & Semicircular Romanesque Choir Apse (+26 m East) with 3 Romanesque windows!
    abox(+12.0, 0.0, -5.0, 16.2, 14.5, 34.0, M["rom_sand"], 4.0)
    add_gable_roof(ab, apt(+12.0, 0.0, 0.0), av, -au, 34.8, 15.4, 16.2, 24.0, M["roof_red"], M["rom_sand"], uv_s=4.2)
    apse_p = apt(+25.5, 0.0, 0.0)
    ab.add_cyl(apse_p - Z_UP * 5.0, apse_p + Z_UP * 14.0, 6.8, 6.8, 12, M["rom_sand"])
    for a_deg in (-42.0, 0.0, +42.0):
        ar = ayaw + math.radians(a_deg)
        ad = Vector((math.cos(ar), math.sin(ar), 0.0))
        add_uv_box(ab, apse_p + ad * 6.82 + Z_UP * 7.8, Vector((0.26, 1.45, 3.8)), ar, M["glass"], 1.4)
    ab.add_cyl(apse_p + Z_UP * 14.0, apse_p + Z_UP * 19.2, 7.1, 0.2, 12, M["roof_red"])

    # B. ICONIC 1113 ROMANESQUE WESTWERK TOWER + TRIANGULAR ENTRANCE PORCH (ref_kloster_breitenau.jpg 1:1!)
    tw_c = apt(-25.5, 0.0, 0.0)
    # Projecting Westwerk triangular-gable entrance porch (-31 m)
    abox(-31.0, 0.0, -5.0, 13.5, 9.0, 15.2, M["rom_sand"], 3.4)
    add_gable_roof(ab, apt(-31.0, 0.0, 0.0), au, av, 9.6, 15.8, 13.5, 19.6, M["roof_red"], M["rom_sand"], uv_s=3.6)
    abox(-35.6, 0.0, 0.2, 4.4, 0.35, 3.2, M["oak_dk"], 1.5)  # Deep Romanesque round-arched portal door!
    # Massive Square Romanesque Sandstone Westwerk Belfry Tower (-5 -> +27.5 m) + steep red-clay pyramid spire!
    add_uv_box(ab, tw_c + Z_UP * 11.2, Vector((10.4, 10.4, 32.5)), ayaw, M["rom_sand"], 3.6)
    add_uv_box(ab, tw_c + Z_UP * 27.2, Vector((11.0, 11.0, 0.9)), ayaw, M["sand"], 2.4)
    # Paired dark Romanesque twin sound-arcades (Schallarkaden) on all 4 sides!
    for fd_n, is_u in ((au, True), (-au, True), (av, False), (-av, False)):
        lat_v = av if is_u else au
        for sl_o in (-1.6, +1.6):
            if is_u:
                add_uv_box(ab, tw_c + fd_n * 5.26 + lat_v * sl_o + Z_UP * 24.4, Vector((0.30, 1.45, 3.4)), ayaw, M["dark"], 1.2)
            else:
                add_uv_box(ab, tw_c + fd_n * 5.26 + lat_v * sl_o + Z_UP * 24.4, Vector((1.45, 0.30, 3.4)), ayaw, M["dark"], 1.2)
    add_hip_roof(ab, tw_c, au, av, 11.2, 11.2, 27.6, 37.8, M["roof_red"], ridge_ratio=0.06, uv_s=3.4)
    ab.add_cyl(tw_c + Z_UP * 37.6, tw_c + Z_UP * 39.8, 0.14, 0.05, 6, M["gold"])

    # C. MEDIEVAL STEPPED-GABLE SANDSTONE "ZEHNTSCHEUNE" & CLOISTER WINGS (ref_kloster_breitenau.jpg left!)
    def add_stepped_gable_barn(cx, cz, bl, bw, byaw_deg, bh):
        by = tg1.height_at(cx, cz)
        byw = math.radians(byaw_deg)
        bu, bv = Vector((math.cos(byw), math.sin(byw), 0.0)), Vector((-math.sin(byw), math.cos(byw), 0.0))
        bb = fr.pt(cx, cz, by)
        add_uv_box(ab, bb + Z_UP * (bh * 0.5 - 2.0), Vector((bl, bw, bh + 4.0)), byw, M["rom_sand"], 3.6)
        add_gable_roof(ab, bb, bu, bv, bl + 0.4, bw + 0.8, bh, bh + bw * 0.46, M["roof_red"], M["rom_sand"], uv_s=3.8)
        # Signature 5-tier medieval stepped sandstone gables (Treppengiebel) on BOTH +-U ends!
        rh = bw * 0.46
        for su_e in (-1.0, 1.0):
            for st in range(5):
                frac = st / 5.0
                sw = bw * (1.0 - frac * 0.82)
                sz0 = bh + frac * rh
                sz1 = bh + ((st + 1) / 5.0) * rh + 0.65
                add_uv_box(ab, bb + bu * (su_e * (bl * 0.5 - 0.35)) + Z_UP * (0.5 * (sz0 + sz1)),
                           Vector((0.85, sw, sz1 - sz0)), byw, M["rom_sand"], 2.4)

    add_stepped_gable_barn(5238.0, 5556.0, 32.0, 13.5, 102.0, 8.8)   # West monastery cloister barn (ref left!)
    add_stepped_gable_barn(5406.5, 5541.6, 78.0, 18.0, 95.8,  9.6)   # Iconic riverside Zehntscheune (B26!)
    # Historic Abbey Courtyard Plaque facing North approach
    p_bp = fr.terrain_pt(5315.0, 5518.0, 0.08)
    ab.add_cyl(p_bp, p_bp + Z_UP * 2.35, 0.07, 0.06, 6, M["oak_dk"])
    add_w19_sign(ab, p_bp + Z_UP * 1.95, Vector((0.0, 1.0, 0.0)), 2.8, 1.15, "breitenau_plaque", M["atlas"], M["oak_dk"], 0.08, double_sided=True)

    # ------------------------------------------------------------------
    # 2. HISTORIC FULDABRUECKE GUXHAGEN (Brueckenstrasse z=5442, x=5388..5496, water=145.8m!)
    #    Stone cutwater piers seated -6.0 m into Fulda + flanking stone parapets OUTSIDE live road lanes!
    # ------------------------------------------------------------------
    BR_Y = 150.6
    for px_p in (5416.0, 5444.0, 5472.0):
        pp = fr.pt(px_p, 5442.0, BR_Y)
        add_uv_box(ab, pp - Z_UP * 5.0, Vector((3.4, 13.5, 10.0)), 0.0, M["quay"], 3.0)
        for sv_cut in (-6.8, +6.8):
            ab.add_cyl(pp + Vector((0.0, sv_cut, -9.8)), pp + Vector((0.0, sv_cut, -0.4)), 1.7, 1.7, 6, M["quay"])
    # Dressed-stone bridge parapets cleanly flanking Brueckenstrasse (+6.4 m & -6.4 m off road centerline!)
    for sv_par in (-6.4, +6.4):
        add_uv_box(ab, fr.pt(5444.0, 5442.0, BR_Y) + Vector((0.0, sv_par, 0.55)), Vector((106.0, 0.55, 1.15)), 0.0, M["quay"], 3.0)
    # Scenic Fulda river weir spillway south of the bridge (sat_guxhagen_breitenau.jpg!)
    add_uv_box(ab, fr.pt(5456.0, 5556.0, 145.9), Vector((62.0, 2.8, 1.2)), math.radians(-32.0), M["foam"], 4.0)

    # ------------------------------------------------------------------
    # 3. BAHNHOF GUXHAGEN (RT5 / Main-Weser-Bahn @ 5676.5, 5342.7 along rails.json.gz!)
    # ------------------------------------------------------------------
    for r_i, rl in enumerate(s1_data["rails"]):
        runs = clip_polyline_bbox(rl["pts"], 5540.0, 5740.0, 5240.0, 5440.0, pad=10.0)
        for run in runs:
            if len(run) >= 2 and r_i in (0, 2):
                pts_xyz = [[p[0], 0.0, p[1]] for p in run]
                add_catenary_line(ab, fr, pts_xyz, M["galv"], M["dark"], spacing=42.0, pole_side=5.5, cross_span=False)
    bhf_p = fr.terrain_pt(5672.0, 5346.0, 0.10)
    byw_s = math.radians(-40.0)
    bu_s, bv_s = Vector((math.cos(byw_s), math.sin(byw_s), 0.0)), Vector((-math.sin(byw_s), math.cos(byw_s), 0.0))
    add_uv_box(ab, bhf_p + Z_UP * 0.35, Vector((54.0, 4.4, 0.95)), byw_s, M["pave"], 5.0)
    add_uv_box(ab, bhf_p + bv_s * 1.9 + Z_UP * 0.84, Vector((53.8, 0.32, 0.05)), byw_s, M["yellow"], 4.0)
    add_uv_box(ab, bhf_p + Z_UP * 3.1, Vector((10.0, 2.4, 0.16)), byw_s, M["dark"], 2.0)
    add_uv_box(ab, bhf_p - bv_s * 1.0 + Z_UP * 1.95, Vector((9.6, 0.10, 2.2)), byw_s, M["glass"], 2.0)
    add_w19_sign(ab, bhf_p + bu_s * 8.0 + Z_UP * 2.8, bv_s, 3.2, 1.25, "db_guxhagen", M["atlas"], M["dark"], 0.10, double_sided=True)

    # ------------------------------------------------------------------
    # 4. GUXHAGEN OLD TOWN 3D FACHWERK & PITCHED-ROOF VILLAGE HOMES (mask [5226..5712, 5318..5672])!
    # ------------------------------------------------------------------
    hero_fw_g = [
        (5560.5, 5598.8, 24.0, 12.0,  46.8, 7.6, 4.4, M["oak_red"], M["white"]),
        (5617.7, 5630.0, 24.0, 12.2, -82.9, 7.4, 4.2, M["oak_dk"],  M["cream"]),
        (5639.9, 5490.9, 25.0, 12.0,  12.6, 7.6, 4.4, M["oak_red"], M["cream"]),
        (5580.0, 5542.0, 20.0, 10.8,  10.0, 7.2, 4.0, M["oak_dk"],  M["ochre"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_g:
        add_3d_fachwerk_house(ab, fr, tg1, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=(fl >= 24.0))

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for bi, b in enumerate(s1_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        if not (5226.0 <= bcx <= 5712.0 and 5318.0 <= bcz <= 5672.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (5290.8, 5561.3, 46.0), (5238.0, 5556.0, 24.0), (5406.5, 5541.6, 48.0), (5672.0, 5346.0, 22.0),
        ]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 18.0 for (hx, hz, *_) in hero_fw_g):
            continue
        if b["len"] * b["wid"] < 55.0 or b["len"] > 65.0:
            continue
        b_adj = dict(b)
        b_adj["eave_h"] = min(9.2, max(5.0, float(b["eave_h"])))
        b_adj["ridge_h"] = max(2.8, float(b["ridge_h"]))
        d_core = math.hypot(bcx - 5540.0, bcz - 5520.0)
        if d_core < 90.0:
            add_detailed_building(ab, fr, b_adj, {
                "hero": False, "wall_mat": pal_w[built % len(pal_w)], "roof_mat": pal_r[built % len(pal_r)],
                "roof_type": "gable", "balconies": False, "white_balcony": False,
            }, M)
        else:
            add_compact_village_house(ab, fr, tg1, b_adj, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[BRT] Built 1113 Kloster Breitenau + 2 Stepped-Gable Abbey Barns + Fuldabruecke + Bahnhof Guxhagen + {built} village homes", flush=True)
    return export_w19_glb(ab, mats, "Guxhagen_Kloster_Breitenau", "guxhagen_kloster_breitenau")


# ==============================================================================
# SECTOR 2: fuldabrueck_doernhagen_dennhausen.glb (radius: 1100m!)
# ==============================================================================
def build_fuldabrueck_doernhagen(s2_data, tg2):
    clear_scene()
    fr = LocalFrame(*ANCHORS["fuldabrueck_doernhagen_dennhausen"], tg2)
    mats, M, reg = build_w19_mats("DRN")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. HISTORIC 18th-C. EV. KIRCHE DOERNHAGEN (An der Kirche 13, B79 @ 6473.5, 2756.8, H=25.4 m!)
    #    Rough-hewn stone & warm ochre hall church + Baroque Welsche Haube slate turret + golden clocks!
    # ------------------------------------------------------------------
    KCX, KCZ = 6473.5, 2756.8
    KY = tg2.height_at(KCX, KCZ)  # ~214.1 m
    kyaw = math.radians(7.7)
    ku = Vector((math.cos(kyaw), math.sin(kyaw), 0.0))
    kv = Vector((-math.sin(kyaw), math.cos(kyaw), 0.0))

    def kpt(lu, lv, lz):
        return fr.pt(KCX, KCZ, KY) + ku * lu + kv * lv + Z_UP * lz

    def kbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.4):
        add_uv_box(ab, kpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), kyaw, mid, uv_sc)

    # Dressed-stone churchyard perimeter wall framing An der Kirche
    kbox(0.0, -9.8, -3.0, 1.35, 32.0, 0.75, M["wehr_stone"], 2.8)
    kbox(0.0, +9.8, -3.0, 1.35, 32.0, 0.75, M["wehr_stone"], 2.8)
    # Stone plinth + warm Hessian ochre hall nave (21 x 10.2 x 9.2 m)
    kbox(+2.2, 0.0, -4.5, 1.6, 21.4, 10.6, M["wehr_stone"], 3.2)
    kbox(+2.2, 0.0, 1.6, 9.2, 21.0, 10.2, M["ochre_ch"], 3.4)
    for sv_s in (-1.0, 1.0):
        for wu in (-4.8, +0.2, +5.2, +9.8):
            kbox(wu, sv_s * 5.10, 2.6, 7.8, 1.95, 0.14, M["sand"], 1.5)
            kbox(wu, sv_s * 5.18, 2.8, 7.6, 1.55, 0.20, M["glass"], 1.5)
            kbox(wu, sv_s * 5.28, 2.8, 7.6, 0.10, 0.10, M["white"], 1.0)
            for tz in (4.4, 6.0):
                kbox(wu, sv_s * 5.28, tz, tz + 0.08, 1.55, 0.10, M["white"], 1.0)
    add_hip_roof(ab, kpt(+2.2, 0.0, 0.0), ku, kv, 22.0, 11.2, 9.2, 15.2, M["roof_red"], ridge_ratio=0.58, uv_s=3.6)

    # 27-Meter 18th-C. Stone Church Tower + Dark-Slate Baroque Welsche Haube Turret + Twin Golden Clocks!
    tc = kpt(-9.8, 0.0, 0.0)
    add_uv_box(ab, tc + Z_UP * 6.8, Vector((6.8, 6.8, 22.6)), kyaw, M["wehr_stone"], 3.2)
    add_uv_box(ab, tc + Z_UP * 18.0, Vector((7.4, 7.4, 0.75)), kyaw, M["sand"], 2.2)
    add_w19_sign(ab, tc + kv * 3.52 + Z_UP * 14.8, kv, 2.2, 2.2, "gold_clock", M["atlas"], M["dark"], 0.12)
    add_w19_sign(ab, tc - kv * 3.52 + Z_UP * 14.8, -kv, 2.2, 2.2, "gold_clock", M["atlas"], M["dark"], 0.12)
    ab.add_cyl(tc + Z_UP * 18.3, tc + Z_UP * 20.6, 3.4, 2.8, 8, M["slate"])
    ab.add_cyl(tc + Z_UP * 20.6, tc + Z_UP * 23.2, 1.9, 1.8, 8, M["copper_tq"])
    ab.add_cyl(tc + Z_UP * 23.2, tc + Z_UP * 27.4, 2.1, 0.14, 8, M["slate"])
    ab.add_cyl(tc + Z_UP * 27.3, tc + Z_UP * 27.9, 0.30, 0.30, 8, M["gold"])
    ab.add_cyl(tc + Z_UP * 27.9, tc + Z_UP * 29.4, 0.06, 0.04, 6, M["gold"])
    # Historic Plaque
    p_dp = fr.terrain_pt(6488.0, 2746.0, 0.08)
    ab.add_cyl(p_dp, p_dp + Z_UP * 2.2, 0.07, 0.06, 6, M["oak_dk"])
    add_w19_sign(ab, p_dp + Z_UP * 1.85, kv, 2.4, 1.15, "kirche_doernhagen", M["atlas"], M["oak_dk"], 0.08, double_sided=True)

    # ------------------------------------------------------------------
    # 2. RATHAUS FULDABRUECK (Municipal Town Hall @ Dennhaeuser Str. 26 / Am Rathaus, B36 @ 6401.2, 2582.0!)
    # ------------------------------------------------------------------
    RX, RZ = 6401.2, 2582.0
    RY = tg2.height_at(RX, RZ)
    ryaw = math.radians(1.5)
    ru, rv = Vector((math.cos(ryaw), math.sin(ryaw), 0.0)), Vector((-math.sin(ryaw), math.cos(ryaw), 0.0))
    rb = fr.pt(RX, RZ, RY)
    # Modern civic L-shaped warm brick & cream sandstone municipal town hall + glazed foyer & civic banner!
    add_uv_box(ab, rb + Z_UP * 3.8, Vector((32.0, 44.0, 14.5)), ryaw, M["cream"], 3.8)
    add_uv_box(ab, rb - ru * 16.1 + Z_UP * 3.2, Vector((0.28, 32.0, 6.0)), ryaw, M["glass"], 2.4)
    add_uv_box(ab, rb - ru * 16.2 + Z_UP * 8.2, Vector((0.35, 36.0, 2.2)), ryaw, M["hen_brick"], 2.8)
    add_hip_roof(ab, rb, ru, rv, 33.0, 45.0, 11.0, 15.8, M["roof_red"], ridge_ratio=0.65, uv_s=4.0)
    add_w19_sign(ab, rb - ru * 16.35 + Z_UP * 8.2, -ru, 14.5, 2.6, "rathaus_fuldabrueck", M["atlas"], M["dark"], 0.16)
    # NVV Regional Bus Shelter on Dennhaeuser Strasse sidewalk right outside Rathaus!
    ps_r = fr.terrain_pt(6368.0, 2585.0, 0.06)
    add_uv_box(ab, ps_r + Z_UP * 2.55, Vector((2.0, 5.8, 0.14)), ryaw, M["dark"], 2.0)
    add_uv_box(ab, ps_r + ru * 0.85 + Z_UP * 1.30, Vector((0.08, 5.4, 2.1)), ryaw, M["glass"], 2.0)
    ab.add_cyl(ps_r - rv * 3.8, ps_r - rv * 3.8 + Z_UP * 2.05, 0.07, 0.06, 6, M["galv"])
    add_w19_sign(ab, ps_r - rv * 3.8 + Z_UP * 2.55, -ru, 2.2, 1.05, "bus_nvv", M["atlas"], M["dark"], 0.10, double_sided=True)

    # ------------------------------------------------------------------
    # 3. 6 HERO 3D HESSIAN FACHWERK FARMSTEADS + ~50 REAL HVBG DOERNHAGEN VILLAGE HOMES!
    #    Strictly inside tight mask [6328..6645, 2460..2855]!
    # ------------------------------------------------------------------
    hero_fw_d = [
        (6431.8, 2721.3, 24.0, 12.2,  31.5, 7.6, 4.4, M["oak_red"], M["white"]),
        (6518.0, 2678.0, 22.0, 11.5,  -8.0, 7.4, 4.2, M["oak_dk"],  M["cream"]),
        (6570.1, 2679.9, 26.0, 12.4,  88.8, 7.6, 4.4, M["oak_red"], M["cream"]),
        (6532.0, 2742.0, 22.0, 11.2,   4.0, 7.2, 4.0, M["oak_dk"],  M["ochre"]),
        (6383.1, 2823.0, 24.0, 12.0, -54.2, 7.4, 4.2, M["oak_dk"],  M["white"]),
        (6579.9, 2850.6, 26.0, 12.2,   0.2, 7.6, 4.4, M["oak_red"], M["cream"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_d:
        add_3d_fachwerk_house(ab, fr, tg2, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=(fl >= 24.0))

    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for bi, b in enumerate(s2_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        if not (6328.0 <= bcx <= 6645.0 and 2460.0 <= bcz <= 2855.0):
            continue
        if math.hypot(bcx - KCX, bcz - KCZ) < 22.0 or math.hypot(bcx - RX, bcz - RZ) < 34.0:
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 18.0 for (hx, hz, *_) in hero_fw_d):
            continue
        if b["len"] * b["wid"] < 55.0 or b["len"] > 75.0:
            continue
        b_adj = dict(b)
        b_adj["eave_h"] = min(9.0, max(5.0, float(b["eave_h"])))
        b_adj["ridge_h"] = max(2.8, float(b["ridge_h"]))
        d_core = math.hypot(bcx - KCX, bcz - KCZ)
        if d_core < 80.0:
            add_detailed_building(ab, fr, b_adj, {
                "hero": False, "wall_mat": pal_w[built % len(pal_w)], "roof_mat": pal_r[built % len(pal_r)],
                "roof_type": "gable", "balconies": False, "white_balcony": False,
            }, M)
        else:
            add_compact_village_house(ab, fr, tg2, b_adj, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[DRN] Built Ev. Kirche Doernhagen + Rathaus Fuldabrueck + 6 Hero 3D Fachwerk + {built} village homes", flush=True)
    return export_w19_glb(ab, mats, "Fuldabrueck_Doernhagen_Dennhausen", "fuldabrueck_doernhagen_dennhausen")


# ==============================================================================
# SECTOR 3: gudensberg_obernburg_edermuende.glb (radius: 1800m A 49 skyline cone!)
# ==============================================================================
def build_gudensberg_obernburg(s3_data, tg3):
    clear_scene()
    fr = LocalFrame(*ANCHORS["gudensberg_obernburg_edermuende"], tg3)
    mats, M, reg = build_w19_mats("GDB")
    ab = ArchBuilder()

    # ------------------------------------------------------------------
    # 1. 12th-CENTURY "OBERNBURG" BASALT CASTLE RUIN (Schlossberg Peak @ -2320, 8604, y=302.6 m!)
    #    1:1 match to ref_obernburg_gudensberg.jpg & sat_gudensberg.jpg:
    #    Dramatic polygonal volcanic basalt curtain ring wall (76 x 34 m) clinging to peak with
    #    deep -8.5 m rock skirt, crenellated battlements, ruined square central Bergfried keep & gatehouse!
    # ------------------------------------------------------------------
    OCX, OCZ = -2320.0, 8604.0
    OY = tg3.height_at(OCX, OCZ)  # 302.6 m volcanic basalt summit!
    N_RING = 18
    RX_C, RZ_C = 36.0, 17.5
    ring_pts = []
    for i in range(N_RING):
        a = 2.0 * math.pi * i / N_RING
        wx = OCX + RX_C * math.cos(a)
        wz = OCZ + RZ_C * math.sin(a)
        ring_pts.append((wx, wz))
    for i in range(N_RING):
        x0, z0 = ring_pts[i]
        x1, z1 = ring_pts[(i + 1) % N_RING]
        mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        seg_l = math.hypot(x1 - x0, z1 - z0) + 0.8
        syaw = math.atan2(-(z1 - z0), x1 - x0)
        wall_top = OY + 6.2 + (1.4 if i % 4 == 0 else 0.0)
        # Massive basalt curtain wall descending down to y = OY - 9.0 m (zero floating gaps on steep cone!)
        wb_y = OY - 9.0
        add_uv_box(ab, fr.pt(mx, mz, 0.5 * (wb_y + wall_top)), Vector((seg_l, 2.6, wall_top - wb_y)), syaw, M["basalt"], 3.6)
        # Ruined stone merlons / crenellations along top of curtain wall
        if i % 2 == 0:
            add_uv_box(ab, fr.pt(mx, mz, wall_top + 0.7), Vector((seg_l * 0.42, 2.2, 1.4)), syaw, M["basalt"], 2.4)

    # Central Ruined Medieval Square Keep (Bergfried, 10.5 x 10.5 x 14.5 m) & Arched Ruin Palas Wall!
    kp_c = fr.pt(OCX - 2.0, OCZ - 1.0, OY)
    add_uv_box(ab, kp_c + Z_UP * 3.5, Vector((10.5, 10.5, 19.0)), math.radians(8.0), M["basalt"], 3.4)
    # Jagged ruined keep parapet crown & recessed arrow-slit windows
    for su_k in (-4.4, +4.4):
        add_uv_box(ab, kp_c + Vector((su_k, 0.0, 14.0)), Vector((1.6, 9.6, 2.2)), math.radians(8.0), M["basalt"], 2.4)
    add_uv_box(ab, fr.pt(OCX + 16.0, OCZ - 4.0, OY + 4.0), Vector((14.0, 2.2, 12.0)), math.radians(-12.0), M["basalt"], 3.2)
    # Historic Obernburg Peak Plaque by north trail gate
    p_ob = fr.terrain_pt(OCX, OCZ - 19.0, 0.10)
    ab.add_cyl(p_ob, p_ob + Z_UP * 2.3, 0.07, 0.06, 6, M["oak_dk"])
    add_w19_sign(ab, p_ob + Z_UP * 1.9, Vector((0.0, 1.0, 0.0)), 2.8, 1.2, "obernburg_plaque", M["atlas"], M["oak_dk"], 0.08, double_sided=True)

    # ------------------------------------------------------------------
    # 2. GOTHIC EV. STADTKIRCHE ST. MARGARETHEN (Alter Markt 1, B97 @ -2321.0, 8481.0, H=62.4 m!)
    #    1:1 match to ref_margarethen_gudensberg.jpg:
    #    Massive rough-hewn stone retaining terrace wall with recessed blind Gothic arches,
    #    stone hall basilica with red-clay roof, polygonal east choir apse with conical slate cap,
    #    square Gothic stone tower crowned with bulging dark-slate Baroque Welsche Haube belfry dome!
    # ------------------------------------------------------------------
    MCX, MCZ = -2321.0, 8481.0
    MY = tg3.height_at(MCX, MCZ)  # ~248.8 m (-8.0 m hillside retaining terrace!)
    myaw = math.radians(9.1)      # Exact match to HVBG B97 yaw = -9.1 deg!
    mu = Vector((math.cos(myaw), math.sin(myaw), 0.0))
    mv = Vector((-math.sin(myaw), math.cos(myaw), 0.0))

    def mpt(lu, lv, lz):
        return fr.pt(MCX, MCZ, MY) + mu * lu + mv * lv + Z_UP * lz

    def mbox(lu, lv, z0, z1, dl, dw, mid, uv_sc=3.6):
        add_uv_box(ab, mpt(lu, lv, 0.5 * (z0 + z1)), Vector((dl, dw, z1 - z0)), myaw, mid, uv_sc)

    # Massive Rough-Hewn Stone Retaining Terrace Wall with Blind Arches facing Alter Markt (+V, ref_margarethen_gudensberg.jpg!)
    mbox(0.0, 0.0, -8.5, 0.4, 48.0, 22.0, M["basalt"], 4.0)
    for au_i in range(-18, 19, 9):
        mbox(float(au_i), +11.08, -6.5, -1.2, 5.4, 0.35, M["dark"], 2.0)
    # Gothic Quarry-Stone Hall Basilica Nave (34 x 14.5 x 13.5 m) + Red-Clay Tile Roof!
    mbox(+2.0, 0.0, 0.0, 13.5, 34.0, 14.5, M["wehr_stone"], 3.8)
    for sv_s in (-1.0, 1.0):
        for wu in (-10.0, -3.5, +3.0, +9.5, +15.0):
            mbox(wu, sv_s * 7.30, 3.2, 11.4, 2.2, 0.28, M["glass"], 1.8)
            mbox(wu, sv_s * 7.36, 3.2, 11.4, 0.14, 0.14, M["sand"], 1.0)
    add_gable_roof(ab, mpt(+2.0, 0.0, 0.0), mu, mv, 34.8, 15.4, 13.5, 22.2, M["roof_red"], M["wehr_stone"], uv_s=4.0)
    # Polygonal East Gothic Choir Apse with Dark-Slate Conical Cap (ref_margarethen_gudensberg.jpg left!)
    ch_p = mpt(+19.5, 0.0, 0.0)
    ab.add_cyl(ch_p - Z_UP * 6.0, ch_p + Z_UP * 12.2, 6.4, 6.4, 8, M["wehr_stone"])
    ab.add_cyl(ch_p + Z_UP * 12.2, ch_p + Z_UP * 19.6, 6.8, 0.18, 8, M["slate"])
    # Square Gothic Stone West Tower + Iconic Bulging Dark-Slate Baroque Welsche Haube Belfry Dome (+24 -> +43 m)!
    mt_c = mpt(-16.5, 0.0, 0.0)
    add_uv_box(ab, mt_c + Z_UP * 10.0, Vector((10.2, 10.2, 28.5)), myaw, M["wehr_stone"], 3.8)
    add_w19_sign(ab, mt_c + mv * 5.22 + Z_UP * 20.5, mv, 2.8, 2.8, "gold_clock", M["atlas"], M["dark"], 0.14)
    add_w19_sign(ab, mt_c - mu * 5.22 + Z_UP * 20.5, -mu, 2.8, 2.8, "gold_clock", M["atlas"], M["dark"], 0.14)
    # Bulging Dark-Slate Octagonal Baroque Belfry Dome + Lantern Cupola (exact match to ref_margarethen_gudensberg.jpg right!)
    ab.add_cyl(mt_c + Z_UP * 24.2, mt_c + Z_UP * 31.8, 5.1, 4.9, 8, M["slate"])
    ab.add_cyl(mt_c + Z_UP * 31.8, mt_c + Z_UP * 34.8, 5.2, 2.6, 8, M["slate"])
    ab.add_cyl(mt_c + Z_UP * 34.8, mt_c + Z_UP * 38.6, 2.1, 2.0, 8, M["copper_tq"])
    ab.add_cyl(mt_c + Z_UP * 38.6, mt_c + Z_UP * 42.6, 2.3, 0.14, 8, M["slate"])
    ab.add_cyl(mt_c + Z_UP * 42.5, mt_c + Z_UP * 44.8, 0.12, 0.05, 6, M["gold"])
    # Church Plaque
    p_mp = fr.terrain_pt(-2320.0, 8466.0, 0.10)
    ab.add_cyl(p_mp, p_mp + Z_UP * 2.2, 0.07, 0.06, 6, M["oak_dk"])
    add_w19_sign(ab, p_mp + Z_UP * 1.9, mv, 2.8, 1.15, "margarethen_plaque", M["atlas"], M["oak_dk"], 0.08, double_sided=True)

    # ------------------------------------------------------------------
    # 3. MEDIEVAL 3D FACHWERK "RATHAUS GUDENSBERG" (Kasseler Str. 2 / Rathausgasse @ -2310.4, 8310.0)
    #    + HISTORIC "ALTER MARKT" 3D FACHWERK OLD TOWN & TERRACED HOUSES (mask [-2445..-2260, 8278..8635])!
    # ------------------------------------------------------------------
    RHX, RHZ = -2310.4, 8310.0
    add_3d_fachwerk_house(ab, fr, tg3, RHX, RHZ, 30.0, 16.0, math.radians(0.5), 10.2, 5.8, M, M["oak_red"], M["cream"], barn_door=True)
    rh_top = fr.pt(RHX, RHZ, tg3.height_at(RHX, RHZ))
    # Civic roof clock cupola turret + bold "RATHAUS GUDENSBERG" facade banner!
    ab.add_cyl(rh_top + Z_UP * 14.5, rh_top + Z_UP * 19.5, 1.9, 1.7, 8, M["slate"])
    ab.add_cyl(rh_top + Z_UP * 19.5, rh_top + Z_UP * 23.2, 1.9, 0.12, 8, M["copper_tq"])
    add_w19_sign(ab, rh_top + Vector((0.0, +8.35, 8.8)), Vector((0.0, 1.0, 0.0)), 11.5, 2.4, "rathaus_gudensberg", M["atlas"], M["oak_red"], 0.14)

    # 7 Hero 3D Hessian Fachwerk Houses around Alter Markt, Marktstrasse, Schlossstrasse & Marktplatz!
    hero_fw_gdb = [
        (-2356.8, 8405.0, 26.0, 13.5,   4.9, 8.2, 4.8, M["oak_red"], M["white"]),
        (-2319.7, 8400.6, 28.0, 13.0,  85.0, 8.0, 4.6, M["oak_dk"],  M["cream"]),
        (-2361.6, 8452.2, 26.0, 13.0,  20.4, 8.0, 4.6, M["oak_red"], M["cream"]),
        (-2435.5, 8324.8, 24.0, 12.2, -13.4, 7.8, 4.4, M["oak_dk"],  M["ochre"]),
        (-2392.0, 8292.0, 26.0, 12.5,   6.0, 7.8, 4.4, M["oak_red"], M["white"]),
        (-2378.0, 8360.0, 24.0, 12.5,  -4.0, 7.8, 4.4, M["oak_dk"],  M["cream"]),
        (-2282.0, 8374.0, 24.0, 12.5, -18.0, 7.6, 4.2, M["oak_red"], M["ochre"]),
    ]
    for (fx, fz, fl, fw, fdeg, feh, frh, bm, wm) in hero_fw_gdb:
        add_3d_fachwerk_house(ab, fr, tg3, fx, fz, fl, fw, math.radians(fdeg), feh, frh, M, bm, wm, barn_door=(fl >= 26.0))

    # Terraced Old-Town Gudensberg Houses strictly inside tight mask [-2445..-2260, 8278..8635]!
    pal_w = [M["cream"], M["ochre"], M["white"], M["terra"]]
    pal_r = [M["roof_red"], M["slate"]]
    built = 0
    for bi, b in enumerate(s3_data["buildings"]):
        bcx, bcz = b["cx"], b["cz"]
        if not (-2445.0 <= bcx <= -2260.0 and 8278.0 <= bcz <= 8635.0):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < rad for (hx, hz, rad) in [
            (OCX, OCZ, 44.0), (MCX, MCZ, 30.0), (RHX, RHZ, 24.0),
        ]):
            continue
        if any(math.hypot(bcx - hx, bcz - hz) < 17.5 for (hx, hz, *_) in hero_fw_gdb):
            continue
        if b["len"] * b["wid"] < 48.0 or b["len"] > 65.0:
            continue
        b_adj = dict(b)
        b_adj["eave_h"] = min(9.8, max(5.2, float(b["eave_h"])))
        b_adj["ridge_h"] = max(2.8, float(b["ridge_h"]))
        d_core = math.hypot(bcx - MCX, bcz - MCZ)
        if d_core < 75.0:
            add_detailed_building(ab, fr, b_adj, {
                "hero": False, "wall_mat": pal_w[built % len(pal_w)], "roof_mat": pal_r[built % len(pal_r)],
                "roof_type": "gable", "balconies": False, "white_balcony": False,
            }, M)
        else:
            add_compact_village_house(ab, fr, tg3, b_adj, pal_w[built % len(pal_w)], pal_r[built % len(pal_r)], M)
        built += 1

    print(f"[GDB] Built 12th-c. Obernburg Castle Peak + 62m Gothic St. Margarethen + Rathaus Gudensberg + 7 Hero Fachwerk + {built} old-town houses", flush=True)
    return export_w19_glb(ab, mats, "Gudensberg_Obernburg_Edermuende", "gudensberg_obernburg_edermuende")


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    w19_data = json.load(open(os.path.join(SCRIPT_DIR, "wave19_scene_data.json"), "r", encoding="utf-8"))
    tg1 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_guxhagen.json"))
    tg2 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_doernhagen.json"))
    tg3 = TerrainGrid(os.path.join(SCRIPT_DIR, "grid_gudensberg.json"))

    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))

    builders = [
        ("guxhagen_kloster_breitenau",        lambda: build_guxhagen_breitenau(w19_data["guxhagen"], tg1)),
        ("fuldabrueck_doernhagen_dennhausen", lambda: build_fuldabrueck_doernhagen(w19_data["doernhagen"], tg2)),
        ("gudensberg_obernburg_edermuende",   lambda: build_gudensberg_obernburg(w19_data["gudensberg"], tg3)),
    ]

    print("\n=== BUILDING WAVE 19: GUXHAGEN KLOSTER BREITENAU + FULDABRUECK-DOERNHAGEN + GUDENSBERG OBERNBURG ===")
    tot_tris = 0
    for stem, fn in builders:
        if only and stem not in only:
            continue
        tris, kb = fn()
        tot_tris += tris
    print(f"=== WAVE 19 BUILD COMPLETE: {tot_tris} total triangles exported to {OUT_GAME} ===\n")
